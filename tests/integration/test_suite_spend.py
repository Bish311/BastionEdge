import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import BenchmarkSuite
from app.events.handlers import apply_event
from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.schemas.events import EventType, NewEvent, SuiteCompleted
from tests.builders import SUITE_ID
from tests.integration.projections import play_scripted_run, snapshot_projections
from tests.integration.test_orphan_recovery import run_completed, run_started

RUN_TOTAL = 240


async def suite_total(
    session_factory: async_sessionmaker[AsyncSession],
) -> int:
    async with session_factory() as session:
        return int(
            await session.scalar(select(BenchmarkSuite.total_cost_micro_usd)) or 0
        )


@pytest.mark.integration
async def test_finished_run_adds_its_spend_to_the_suite(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    assert await suite_total(session_factory) == RUN_TOTAL


@pytest.mark.integration
async def test_suite_completed_sets_the_total_without_double_counting(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    done = NewEvent(
        event_type=EventType.suite_completed,
        suite_id=SUITE_ID,
        payload=SuiteCompleted(total_cost_micro_usd=RUN_TOTAL, status="completed"),
    )
    stored = await store.append(done)
    async with session_factory() as session:
        await apply_event(session, stored)
        await session.commit()
    live = await snapshot_projections(session_factory)
    assert await suite_total(session_factory) == RUN_TOTAL
    await rebuild_projections(session_factory)
    assert await snapshot_projections(session_factory) == live


@pytest.mark.integration
async def test_run_finishing_after_its_suite_closed_adds_nothing(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    late_run = uuid.UUID(int=77)
    await play_scripted_run(store, session_factory)
    closing = [
        run_started(SUITE_ID, late_run),
        NewEvent(
            event_type=EventType.suite_completed,
            suite_id=SUITE_ID,
            payload=SuiteCompleted(total_cost_micro_usd=RUN_TOTAL, status="completed"),
        ),
        run_completed(SUITE_ID, late_run),
    ]
    for event in closing:
        stored = await store.append(event)
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()
    live = await snapshot_projections(session_factory)
    assert await suite_total(session_factory) == RUN_TOTAL
    await rebuild_projections(session_factory)
    assert await snapshot_projections(session_factory) == live
