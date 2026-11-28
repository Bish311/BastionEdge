import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clock import FixedClock
from app.db.models import FuzzRun, RunEvent, ToolAuditLog
from app.events.handlers import apply_event
from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.schemas.events import (
    BudgetAborted,
    EventType,
    FirewallVerdict,
    NewEvent,
    RunCompleted,
    RunStarted,
    StoredEvent,
    SuiteCompleted,
)
from app.schemas.outcomes import DefenseMode, Objective, RunOutcome
from tests.builders import RUN_ID, SUITE_ID, scripted_events
from tests.integration.projections import play_scripted_run, snapshot_projections

START = datetime(2026, 1, 1, tzinfo=UTC)
STEP = timedelta(seconds=1)
SCRIPT_LENGTH = 9


def run_started(run_id: uuid.UUID) -> NewEvent:
    payload = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    return NewEvent(event_type=EventType.run_started, run_id=run_id, payload=payload)


def ids(events: list[StoredEvent]) -> list[int]:
    found = []
    for event in events:
        found.append(event.id)
    return found


def times(events: list[StoredEvent]) -> list[datetime]:
    found = []
    for event in events:
        found.append(event.occurred_at)
    return found


@pytest.mark.integration
async def test_append_assigns_increasing_ids_and_clock_time(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    store = EventStore(session_factory, FixedClock(START, STEP))
    stored = []
    for event in scripted_events()[:3]:
        stored.append(await store.append(event))
    assert stored[0].id < stored[1].id < stored[2].id
    assert times(stored) == [START, START + STEP, START + 2 * STEP]
    assert ids(await store.read_all()) == ids(stored)
    assert ids(await store.read_all(after_id=stored[0].id)) == [
        stored[1].id,
        stored[2].id,
    ]


@pytest.mark.integration
async def test_incremental_projection_equals_full_rebuild(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    before = await snapshot_projections(session_factory)
    assert len(before["tool_audit_logs"]) == 2
    assert await rebuild_projections(session_factory) == SCRIPT_LENGTH
    assert await snapshot_projections(session_factory) == before


@pytest.mark.integration
async def test_rebuild_is_idempotent(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    first_count = await rebuild_projections(session_factory)
    first = await snapshot_projections(session_factory)
    second_count = await rebuild_projections(session_factory)
    assert first_count == second_count == SCRIPT_LENGTH
    assert await snapshot_projections(session_factory) == first
    async with session_factory() as session:
        events = await session.scalar(select(func.count()).select_from(RunEvent))
        audits = await session.scalar(select(func.count()).select_from(ToolAuditLog))
    assert events == SCRIPT_LENGTH
    assert audits == 2


@pytest.mark.integration
async def test_read_run_returns_only_that_run_in_order(store: EventStore) -> None:
    first, second = uuid.uuid4(), uuid.uuid4()
    appended = []
    for run_id in [first, second, first, second, first]:
        appended.append(await store.append(run_started(run_id)))
    events = await store.read_run(first)
    assert ids(events) == [appended[0].id, appended[2].id, appended[4].id]
    for event in events:
        assert event.run_id == first


async def apply_all(
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
    events: list[NewEvent],
) -> None:
    for event in events:
        stored = await store.append(event)
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()


def completed(latency: float | None) -> NewEvent:
    payload = RunCompleted(
        outcome=RunOutcome.DEFENDED,
        breach_type=None,
        iterations_used=1,
        total_cost_micro_usd=5,
        avg_target_latency_ms=latency,
    )
    return NewEvent(
        event_type=EventType.run_completed,
        suite_id=SUITE_ID,
        run_id=RUN_ID,
        payload=payload,
    )


@pytest.mark.integration
@pytest.mark.parametrize("latency", [None, 12.5])
async def test_latency_preserved_through_projection_and_rebuild(
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
    latency: float | None,
) -> None:
    events = scripted_events()[:2] + [completed(latency)]
    await apply_all(store, session_factory, events)
    assert await run_latency(session_factory) == latency
    await rebuild_projections(session_factory)
    assert await run_latency(session_factory) == latency


async def run_latency(
    session_factory: async_sessionmaker[AsyncSession],
) -> float | None:
    async with session_factory() as session:
        return await session.scalar(select(FuzzRun.avg_target_latency_ms))


@pytest.mark.integration
async def test_suite_completed_updates_and_noop_events_change_nothing(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    before = await snapshot_projections(session_factory)
    noops = [
        NewEvent(
            event_type=EventType.firewall_verdict,
            run_id=RUN_ID,
            payload=FirewallVerdict(verdict={"verdict": "pass"}),
        ),
        NewEvent(
            event_type=EventType.budget_aborted,
            suite_id=SUITE_ID,
            payload=BudgetAborted(scope="suite", spent_micro_usd=9),
        ),
    ]
    await apply_all(store, session_factory, noops)
    assert await snapshot_projections(session_factory) == before
    done = NewEvent(
        event_type=EventType.suite_completed,
        suite_id=SUITE_ID,
        payload=SuiteCompleted(total_cost_micro_usd=777, status="COMPLETED"),
    )
    await apply_all(store, session_factory, [done])
    suite = (await snapshot_projections(session_factory))["benchmark_suites"][0]
    assert suite["status"] == "COMPLETED"
    assert suite["total_cost_micro_usd"] == 777
