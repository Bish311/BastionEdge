from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.recovery_queries import (
    OpenRun,
    open_runs,
    open_suites,
    sum_run_costs,
    tally_nodes,
)
from app.api.recovery_redis import guarded, redis_is_up, redis_spend
from app.api.tasks import RUN_PREFIX, SUITE_PREFIX, TaskRegistry
from app.fuzzer.run_types import FuzzServices
from app.redis_store.budget import run_budget_key, suite_budget_key
from app.schemas.events import EventType, RunCompleted, SuiteCompleted
from app.schemas.outcomes import RunOutcome, SuiteStatus


async def _fail_run(
    session_factory: async_sessionmaker[AsyncSession],
    services: FuzzServices,
    run: OpenRun,
    redis_up: bool,
) -> None:
    async with session_factory() as session:
        tally = await tally_nodes(session, run.run_id)
    spent = await redis_spend(services, run_budget_key(run.run_id), redis_up)
    failed = RunCompleted(
        outcome=RunOutcome.FAILED,
        breach_type=None,
        iterations_used=tally.nodes,
        total_cost_micro_usd=tally.cost_micro_usd if spent is None else spent,
        avg_target_latency_ms=None,
    )
    emitter = services.emitter_factory(run.suite_id, run.run_id)
    await emitter.emit(EventType.run_completed, failed)


async def _interrupt_suite(
    session_factory: async_sessionmaker[AsyncSession],
    services: FuzzServices,
    suite_id: UUID,
    redis_up: bool,
) -> None:
    spent = await redis_spend(services, suite_budget_key(suite_id), redis_up)
    if spent is None:
        async with session_factory() as session:
            spent = await sum_run_costs(session, suite_id)
    interrupted = SuiteCompleted(
        total_cost_micro_usd=spent, status=SuiteStatus.interrupted.value
    )
    emitter = services.emitter_factory(suite_id, None)
    await emitter.emit(EventType.suite_completed, interrupted)


async def recover_orphans(
    session_factory: async_sessionmaker[AsyncSession],
    services: FuzzServices,
    tasks: TaskRegistry,
) -> None:
    async with session_factory() as session:
        runs = await open_runs(session)
        suites = await open_suites(session)
    redis_up = await redis_is_up(services)
    for run in runs:
        if tasks.is_running(f"{RUN_PREFIX}{run.run_id}"):
            continue
        if tasks.is_running(f"{SUITE_PREFIX}{run.suite_id}"):
            continue
        await guarded(_fail_run(session_factory, services, run, redis_up))
    for suite_id in suites:
        if tasks.is_running(f"{SUITE_PREFIX}{suite_id}"):
            continue
        await guarded(_interrupt_suite(session_factory, services, suite_id, redis_up))
