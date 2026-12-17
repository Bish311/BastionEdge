import uuid
from collections.abc import Awaitable, Callable

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clock import Clock
from app.db.models import RunEvent
from app.schemas.events import PAYLOAD_TYPES, EventType, NewEvent, StoredEvent

ApplyStep = Callable[[AsyncSession, StoredEvent], Awaitable[None]]


def to_stored(row: RunEvent) -> StoredEvent:
    event_type = EventType(row.event_type)
    return StoredEvent(
        id=row.id,
        occurred_at=row.occurred_at,
        event_type=event_type,
        suite_id=row.suite_id,
        run_id=row.run_id,
        node_id=row.node_id,
        payload=PAYLOAD_TYPES[event_type].model_validate(row.payload_json),
    )


def stored_to_event(stored: StoredEvent) -> dict[str, object]:
    return {
        "id": stored.id,
        "event_type": stored.event_type.value,
        "node_id": None if stored.node_id is None else str(stored.node_id),
        "payload": stored.payload.model_dump(mode="json"),
    }


async def read_events(
    session_factory: async_sessionmaker[AsyncSession],
    query: Select[RunEvent],
) -> list[StoredEvent]:
    async with session_factory() as session:
        rows = (await session.execute(query)).scalars().all()
    events = []
    for row in rows:
        events.append(to_stored(row))
    return events


class EventStore:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], clock: Clock
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    async def append(
        self, event: NewEvent, apply: ApplyStep | None = None
    ) -> StoredEvent:
        row = RunEvent(
            suite_id=event.suite_id,
            run_id=event.run_id,
            node_id=event.node_id,
            event_type=event.event_type.value,
            payload_json=event.payload.model_dump(mode="json"),
            occurred_at=self._clock.now(),
        )
        async with self._session_factory() as session:
            session.add(row)
            await session.flush()
            stored = to_stored(row)
            if apply is not None:
                await apply(session, stored)
            await session.commit()
            return stored

    async def read_all(self, after_id: int = 0) -> list[StoredEvent]:
        query = select(RunEvent).where(RunEvent.id > after_id).order_by(RunEvent.id)
        return await read_events(self._session_factory, query)

    async def read_run(self, run_id: uuid.UUID) -> list[StoredEvent]:
        query = select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id)
        return await read_events(self._session_factory, query)
