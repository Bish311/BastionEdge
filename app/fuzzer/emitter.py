from typing import Protocol
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.events.handlers import apply_event
from app.events.store import EventStore
from app.redis_store.bus import RunEventBus
from app.schemas.events import EventType, NewEvent


class Emitter(Protocol):
    async def emit(
        self, event_type: EventType, payload: BaseModel, node_id: UUID | None = None
    ) -> None: ...


class StoreEmitter:
    def __init__(
        self,
        store: EventStore,
        session_factory: async_sessionmaker[AsyncSession],
        bus: RunEventBus,
        suite_id: UUID | None,
        run_id: UUID | None,
    ) -> None:
        self._store = store
        self._session_factory = session_factory
        self._bus = bus
        self._suite_id = suite_id
        self._run_id = run_id

    async def emit(
        self, event_type: EventType, payload: BaseModel, node_id: UUID | None = None
    ) -> None:
        event = NewEvent(
            event_type=event_type,
            suite_id=self._suite_id,
            run_id=self._run_id,
            node_id=node_id,
            payload=payload,
        )
        stored = await self._store.append(event)
        async with self._session_factory() as session:
            await apply_event(session, stored)
            await session.commit()
        if self._run_id is not None:
            await self._bus.publish(
                self._run_id,
                {
                    "id": stored.id,
                    "event_type": event_type.value,
                    "node_id": None if node_id is None else str(node_id),
                    "payload": payload.model_dump(mode="json"),
                },
            )
