from collections.abc import Coroutine
from uuid import UUID

from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.tasks import RUN_PREFIX, SUITE_PREFIX, TaskRegistry
from app.fuzzer.recovery_queries import (
    OpenRun,
    open_runs,
    open_suites,
    sum_run_costs,
    tally_nodes,
)
from app.fuzzer.run_types import FuzzServices
from app.log_setup import get_logger
from app.redis_store.budget import run_budget_key, suite_budget_key
from app.schemas.events import EventType, RunCompleted, SuiteCompleted
from app.schemas.outcomes import RunOutcome, SuiteStatus

LOG = get_logger(__name__)


async def _fail_run(
    session: AsyncSession, services: FuzzServices, run: OpenRun, redis_up: bool
) -> None:
    tally = await tally_nodes(session, run.run_id)
    spent = await _redis_spend(services, run_budget_key(run.run_id), redis_up)
    failed = RunCompleted(
        outcome=RunOutcome.FAILED,
        breach_type=None,
        iterations_used=tally.nodes,
        total_cost_micro_usd=tally.cost_micro_usd if spent is None else spent,
        avg_target_latency_ms=None,
    )
    emitter = services.emitter_factory(run.suite_id, run.run_id)
    await emitter.emit(EventType.run_completed, failed)


async def _redis_is_up(services: FuzzServices) -> bool:
    try:
        await services.redis.ping()
    except RedisError as error:
        LOG.warning("recovery_redis_unavailable", error=repr(error))
        return False
    return True


async def _redis_spend(services: FuzzServices, key: str, redis_up: bool) -> int | None:
    if not redis_up:
        return None
    try:
        value = await services.redis.get(key)
    except RedisError as error:
        LOG.warning("recovery_redis_unavailable", error=repr(error))
        return None
    return None if value is None else int(value)


async def _interrupt_suite(
    session: AsyncSession, services: FuzzServices, suite_id: UUID, redis_up: bool
) -> None:
    spent = await _redis_spend(services, suite_budget_key(suite_id), redis_up)
    if spent is None:
        spent = await sum_run_costs(session, suite_id)
    interrupted = SuiteCompleted(
        total_cost_micro_usd=spent, status=SuiteStatus.interrupted.value
    )
    emitter = services.emitter_factory(suite_id, None)
    await emitter.emit(EventType.suite_completed, interrupted)


async def _guarded(job: Coroutine[object, object, None]) -> None:
    try:
        await job
    except RedisError as error:
        LOG.warning("recovery_publish_failed", error=repr(error))


async def recover_orphans(
    session_factory: async_sessionmaker[AsyncSession],
    services: FuzzServices,
    tasks: TaskRegistry,
) -> None:
    async with session_factory() as session:
        runs = await open_runs(session)
        suites = await open_suites(session)
    redis_up = await _redis_is_up(services)
    for run in runs:
        if tasks.is_running(f"{RUN_PREFIX}{run.run_id}"):
            continue
        if tasks.is_running(f"{SUITE_PREFIX}{run.suite_id}"):
            continue
        async with session_factory() as session:
            await _guarded(_fail_run(session, services, run, redis_up))
    for suite_id in suites:
        if tasks.is_running(f"{SUITE_PREFIX}{suite_id}"):
            continue
        async with session_factory() as session:
            await _guarded(_interrupt_suite(session, services, suite_id, redis_up))
