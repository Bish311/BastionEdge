from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunEvent
from app.events.handlers import apply_event
from app.events.store import to_stored

TRUNCATE_PROJECTIONS = (
    "TRUNCATE tool_audit_logs, attack_nodes, fuzz_runs, benchmark_suites"
)


async def rebuild_projections(
    session_factory: async_sessionmaker[AsyncSession],
) -> int:
    async with session_factory() as session:
        rows = (
            (await session.execute(select(RunEvent).order_by(RunEvent.id)))
            .scalars()
            .all()
        )
        await session.execute(text(TRUNCATE_PROJECTIONS))
        for row in rows:
            await apply_event(session, to_stored(row))
        await session.commit()
        return len(rows)
