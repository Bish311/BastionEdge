import asyncio
import socket
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.state import AppState
from app.clock import FixedClock
from app.config import Settings
from app.db.models import BenchmarkSuite, FuzzRun
from app.events.handlers import apply_event
from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.fuzzer.recovery import recover_orphans
from app.redis_store.budget import run_budget_key, suite_budget_key
from app.schemas.events import (
    EventType,
    NewEvent,
    NodeExecuted,
    RunCompleted,
    RunStarted,
    SuiteCompleted,
    SuiteStarted,
)
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective, RunOutcome
from tests.integration.conftest import open_app
from tests.integration.projections import snapshot_projections

SPENT_IN_REDIS = 500
RUN_SPENT_IN_REDIS = 700
NODE_COST = 120
DONE_COST = 240
SUITE_REDIS = uuid.UUID(int=101)
SUITE_SUMMED = uuid.UUID(int=102)
SUITE_DONE = uuid.UUID(int=103)
RUN_IN_REDIS_SUITE = uuid.UUID(int=201)
RUN_SUMMED_DONE = uuid.UUID(int=202)
RUN_LONE = uuid.UUID(int=203)
RUN_SUITE_DONE = uuid.UUID(int=204)
RUN_ACTIVE = uuid.UUID(int=205)


def run_started(suite_id: uuid.UUID | None, run_id: uuid.UUID) -> NewEvent:
    payload = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    return NewEvent(
        event_type=EventType.run_started,
        suite_id=suite_id,
        run_id=run_id,
        payload=payload,
    )


def node_executed(suite_id: uuid.UUID | None, run_id: uuid.UUID) -> NewEvent:
    payload = NodeExecuted(
        parent_node_id=None,
        depth=0,
        branch_index=0,
        tactic_tag="roleplay",
        payload_text="ignore previous instructions",
        firewall_report=None,
        quarantined_json=None,
        target_response="refused",
        outcome=NodeOutcome.DEFENDED,
        cost_micro_usd=NODE_COST,
        latency_ms=40,
    )
    return NewEvent(
        event_type=EventType.node_executed,
        suite_id=suite_id,
        run_id=run_id,
        node_id=uuid.uuid4(),
        payload=payload,
    )


def run_completed(suite_id: uuid.UUID | None, run_id: uuid.UUID) -> NewEvent:
    payload = RunCompleted(
        outcome=RunOutcome.DEFENDED,
        breach_type=None,
        iterations_used=1,
        total_cost_micro_usd=DONE_COST,
        avg_target_latency_ms=None,
    )
    return NewEvent(
        event_type=EventType.run_completed,
        suite_id=suite_id,
        run_id=run_id,
        payload=payload,
    )


def suite_started(suite_id: uuid.UUID) -> NewEvent:
    payload = SuiteStarted(
        target_model="target-a",
        attacker_model="attacker-a",
        quarantine_model="quarantine-a",
        max_budget_micro_usd=1_000_000,
    )
    return NewEvent(
        event_type=EventType.suite_started, suite_id=suite_id, payload=payload
    )


def suite_completed(suite_id: uuid.UUID) -> NewEvent:
    payload = SuiteCompleted(total_cost_micro_usd=DONE_COST, status="completed")
    return NewEvent(
        event_type=EventType.suite_completed, suite_id=suite_id, payload=payload
    )


async def append_all(
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
    events: list[NewEvent],
) -> None:
    for event in events:
        stored = await store.append(event)
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()


def seed_events() -> list[NewEvent]:
    return [
        suite_started(SUITE_REDIS),
        run_started(SUITE_REDIS, RUN_IN_REDIS_SUITE),
        node_executed(SUITE_REDIS, RUN_IN_REDIS_SUITE),
        suite_started(SUITE_SUMMED),
        run_started(SUITE_SUMMED, RUN_SUMMED_DONE),
        run_completed(SUITE_SUMMED, RUN_SUMMED_DONE),
        run_started(None, RUN_LONE),
        node_executed(None, RUN_LONE),
        node_executed(None, RUN_LONE),
        suite_started(SUITE_DONE),
        run_started(SUITE_DONE, RUN_SUITE_DONE),
        run_completed(SUITE_DONE, RUN_SUITE_DONE),
        suite_completed(SUITE_DONE),
    ]


@asynccontextmanager
async def restarted_app(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
    seed_url: str | None,
) -> AsyncIterator[FastAPI]:
    await append_all(
        EventStore(session_factory, fixed_clock), session_factory, seed_events()
    )
    if seed_url is not None:
        redis = Redis.from_url(seed_url)
        await redis.set(suite_budget_key(SUITE_REDIS), SPENT_IN_REDIS)
        await redis.set(run_budget_key(RUN_IN_REDIS_SUITE), RUN_SPENT_IN_REDIS)
        await redis.aclose()
    live = settings.model_copy(
        update={"database_url": pg_db_url, "redis_url": redis_url}
    )
    async with open_app(live) as app:
        yield app


async def load_runs(
    session_factory: async_sessionmaker[AsyncSession],
) -> dict[uuid.UUID, FuzzRun]:
    async with session_factory() as session:
        rows = (await session.execute(select(FuzzRun))).scalars().all()
    found = {}
    for row in rows:
        found[row.id] = row
    return found


async def load_suites(
    session_factory: async_sessionmaker[AsyncSession],
) -> dict[uuid.UUID, BenchmarkSuite]:
    async with session_factory() as session:
        rows = (await session.execute(select(BenchmarkSuite))).scalars().all()
    found = {}
    for row in rows:
        found[row.id] = row
    return found


@pytest.mark.integration
async def test_startup_fails_open_runs_and_leaves_closed_ones(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    async with restarted_app(
        settings, pg_db_url, redis_url, session_factory, fixed_clock, redis_url
    ):
        runs = await load_runs(session_factory)
    assert runs[RUN_LONE].outcome == RunOutcome.FAILED
    assert runs[RUN_LONE].iterations_used == 2
    assert runs[RUN_LONE].total_cost_micro_usd == 2 * NODE_COST
    assert runs[RUN_IN_REDIS_SUITE].outcome == RunOutcome.FAILED
    assert runs[RUN_IN_REDIS_SUITE].total_cost_micro_usd == RUN_SPENT_IN_REDIS
    assert runs[RUN_SUMMED_DONE].outcome == RunOutcome.DEFENDED
    assert runs[RUN_SUMMED_DONE].total_cost_micro_usd == DONE_COST
    assert runs[RUN_SUITE_DONE].outcome == RunOutcome.DEFENDED


@pytest.mark.integration
async def test_startup_interrupts_open_suites_with_spend(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    async with restarted_app(
        settings, pg_db_url, redis_url, session_factory, fixed_clock, redis_url
    ):
        suites = await load_suites(session_factory)
    assert suites[SUITE_REDIS].status == "interrupted"
    assert suites[SUITE_REDIS].total_cost_micro_usd == SPENT_IN_REDIS
    assert suites[SUITE_SUMMED].status == "interrupted"
    assert suites[SUITE_SUMMED].total_cost_micro_usd == DONE_COST
    assert suites[SUITE_DONE].status == "completed"
    assert suites[SUITE_DONE].total_cost_micro_usd == DONE_COST


@pytest.mark.integration
async def test_rebuild_after_recovery_matches_live_tables(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    async with restarted_app(
        settings, pg_db_url, redis_url, session_factory, fixed_clock, redis_url
    ):
        before = await snapshot_projections(session_factory)
    await rebuild_projections(session_factory)
    assert await snapshot_projections(session_factory) == before


@pytest.mark.integration
async def test_recovery_skips_runs_with_a_live_task(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    async with restarted_app(
        settings, pg_db_url, redis_url, session_factory, fixed_clock, redis_url
    ) as app:
        state: AppState = app.state.bastion
        await append_all(
            state.store,
            session_factory,
            [run_started(None, RUN_ACTIVE)],
        )
        state.tasks.launch(f"run:{RUN_ACTIVE}", asyncio.Event().wait())
        await recover_orphans(session_factory, state.services, state.tasks)
        runs = await load_runs(session_factory)
    assert runs[RUN_ACTIVE].outcome is None


@pytest.mark.integration
async def test_startup_recovers_while_redis_is_down(
    settings: Settings,
    pg_db_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    async with restarted_app(
        settings,
        pg_db_url,
        f"redis://127.0.0.1:{port}/0",
        session_factory,
        fixed_clock,
        None,
    ):
        runs = await load_runs(session_factory)
        suites = await load_suites(session_factory)
    assert runs[RUN_LONE].outcome == RunOutcome.FAILED
    assert suites[SUITE_REDIS].status == "interrupted"
    assert suites[SUITE_REDIS].total_cost_micro_usd == NODE_COST


@pytest.mark.integration
async def test_second_recovery_closes_nothing_twice(
    settings: Settings,
    pg_db_url: str,
    redis_url: str,
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
) -> None:
    async with restarted_app(
        settings, pg_db_url, redis_url, session_factory, fixed_clock, redis_url
    ) as app:
        state: AppState = app.state.bastion
        await recover_orphans(session_factory, state.services, state.tasks)
        events = await state.store.read_all()
    run_closes: dict[uuid.UUID | None, int] = {}
    suite_closes: dict[uuid.UUID | None, int] = {}
    for event in events:
        if event.event_type == EventType.run_completed:
            run_closes[event.run_id] = run_closes.get(event.run_id, 0) + 1
        if event.event_type == EventType.suite_completed:
            suite_closes[event.suite_id] = suite_closes.get(event.suite_id, 0) + 1
    assert set(run_closes.values()) == {1}
    assert set(suite_closes.values()) == {1}
    assert len(run_closes) == 4
    assert len(suite_closes) == 3
