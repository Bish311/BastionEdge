import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import (
    AttackNode,
    Base,
    BenchmarkSuite,
    FuzzRun,
    RunEvent,
    ToolAuditLog,
)
from app.events.handlers import apply_event
from app.events.store import EventStore
from app.schemas.events import EventType, NewEvent, RunStarted
from app.schemas.outcomes import DefenseMode, Objective
from tests.builders import scripted_events

TABLES: list[type[Base]] = [BenchmarkSuite, FuzzRun, AttackNode, ToolAuditLog]
SCRIPT_LENGTH = 9
LATE_RUN_ID = uuid.UUID(int=77)


def late_event() -> NewEvent:
    payload = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    return NewEvent(
        event_type=EventType.run_started, run_id=LATE_RUN_ID, payload=payload
    )


async def count_events(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        found = await session.scalar(select(func.count()).select_from(RunEvent))
    assert found is not None
    return found


async def play_scripted_run(store: EventStore) -> None:
    for event in scripted_events():
        await store.append(event, apply_event)


async def snapshot_projections(
    session_factory: async_sessionmaker[AsyncSession],
) -> dict[str, list[dict[str, Any]]]:
    snapshot: dict[str, list[dict[str, Any]]] = {}
    async with session_factory() as session:
        for table in TABLES:
            rows = (
                (await session.execute(select(table).order_by(table.__table__.c.id)))
                .scalars()
                .all()
            )
            dumped = []
            for row in rows:
                record = {}
                for column in table.__table__.columns:
                    record[column.key] = getattr(row, column.key)
                dumped.append(record)
            snapshot[table.__tablename__] = dumped
    return snapshot
