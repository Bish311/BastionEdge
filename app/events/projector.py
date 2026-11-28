from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunEvent
from app.events.handlers import apply_event
from app.events.store import read_events

TRUNCATE_PROJECTIONS = (
    "TRUNCATE tool_audit_logs, attack_nodes, fuzz_runs, benchmark_suites"
)


async def rebuild_projections(
    session_factory: async_sessionmaker[AsyncSession],
) -> int:
    events = await read_events(session_factory, select(RunEvent).order_by(RunEvent.id))
    async with session_factory() as session:
        await session.execute(text(TRUNCATE_PROJECTIONS))
        for event in events:
            await apply_event(session, event)
        await session.commit()
    return len(events)
