import uuid
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunEvent
from app.events.handlers import apply_event
from app.events.store import EventStore
from app.schemas.events import EventType, NewEvent, RunStarted, StoredEvent
from app.schemas.outcomes import DefenseMode, Objective
from tests.builders import scripted_events
from tests.integration.projections import play_scripted_run, snapshot_projections

SCRIPT_LENGTH = 9
LATE_RUN_ID = uuid.UUID(int=77)


class ApplyFailed(Exception):
    pass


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


async def failing_apply(session: AsyncSession, event: StoredEvent) -> None:
    raise ApplyFailed


async def count_events(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        found = await session.scalar(select(func.count()).select_from(RunEvent))
    assert found is not None
    return found


@pytest.mark.integration
async def test_apply_failure_rolls_back_the_event(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    before: dict[str, list[dict[str, Any]]] = await snapshot_projections(
        session_factory
    )
    with pytest.raises(ApplyFailed):
        await store.append(scripted_events()[0], failing_apply)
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
