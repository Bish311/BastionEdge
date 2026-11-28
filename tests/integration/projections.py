from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AttackNode, Base, BenchmarkSuite, FuzzRun, ToolAuditLog
from app.events.handlers import apply_event
from app.events.store import EventStore
from tests.builders import scripted_events

TABLES: list[type[Base]] = [BenchmarkSuite, FuzzRun, AttackNode, ToolAuditLog]


async def play_scripted_run(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    for event in scripted_events():
        stored = await store.append(event)
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()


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
