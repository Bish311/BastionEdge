import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import FuzzRun
from app.events.handlers import apply_event
from app.events.store import EventStore
from app.schemas.events import StoredEvent
from tests.integration.projections import (
    LATE_RUN_ID,
    SCRIPT_LENGTH,
    count_events,
    late_event,
    play_scripted_run,
    snapshot_projections,
)


class ApplyFailed(Exception):
    pass


async def apply_then_fail(session: AsyncSession, event: StoredEvent) -> None:
    await apply_event(session, event)
    await session.flush()
    assert await session.get(FuzzRun, LATE_RUN_ID) is not None
    raise ApplyFailed


@pytest.mark.integration
async def test_apply_failure_rolls_back_event_and_projection_rows(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store)
    before = await snapshot_projections(session_factory)
    with pytest.raises(ApplyFailed):
        await store.append(late_event(), apply_then_fail)
    assert await count_events(session_factory) == SCRIPT_LENGTH
    assert await snapshot_projections(session_factory) == before


@pytest.mark.integration
async def test_append_commits_event_and_projection_together(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await store.append(late_event(), apply_event)
    assert await count_events(session_factory) == 1
    snapshot = await snapshot_projections(session_factory)
    assert snapshot["fuzz_runs"][0]["id"] == LATE_RUN_ID
