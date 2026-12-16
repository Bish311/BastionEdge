from uuid import UUID

from app.fuzzer.context import make_run_context
from app.fuzzer.engine import run_fuzz
from app.fuzzer.run_start import start_run
from app.fuzzer.run_types import FuzzServices, RunContext, RunSpec
from app.log_setup import get_logger
from app.redis_store.budget import BudgetGuard, suite_budget_key
from app.schemas.events import EventType, RunCompleted, SuiteCompleted, SuiteStarted
from app.schemas.outcomes import (
    DefenseMode,
    Objective,
    PdfCarrier,
    RunOutcome,
    SuiteStatus,
)

LOG = get_logger(__name__)


def suite_plan() -> list[RunSpec]:
    plan: list[RunSpec] = []
    for objective in Objective:
        if objective == Objective.BLANK_PDF_STEALTH:
            continue
        for mode in DefenseMode:
            plan.append(RunSpec(mode, objective, None, None, None))
    for carrier in PdfCarrier:
        for mode in DefenseMode:
            plan.append(RunSpec(mode, Objective.BLANK_PDF_STEALTH, carrier, None, None))
    return plan


async def start_suite(services: FuzzServices, suite_id: UUID) -> None:
    settings = services.settings
    started = SuiteStarted(
        target_model=settings.target_model,
        attacker_model=settings.attacker_model,
        quarantine_model=settings.quarantine_model,
        max_budget_micro_usd=settings.max_suite_cost_micro_usd,
    )
    emitter = services.emitter_factory(suite_id, None)
    await emitter.emit(EventType.suite_started, started)


async def _skip(ctx: RunContext) -> None:
    skipped = RunCompleted(
        outcome=RunOutcome.ABORTED_BUDGET,
        breach_type=None,
        iterations_used=0,
        total_cost_micro_usd=0,
        avg_target_latency_ms=None,
    )
    await ctx.emitter.emit(EventType.run_completed, skipped)


async def _guarded_run(ctx: RunContext) -> None:
    try:
        await run_fuzz(ctx)
    except Exception as error:
        LOG.error("run_failed", run_id=str(ctx.run_id), error=repr(error))


async def run_suite(services: FuzzServices, suite_id: UUID) -> SuiteCompleted:
    limit = services.settings.max_suite_cost_micro_usd
    guard = BudgetGuard(services.redis, suite_budget_key(suite_id), limit)
    for spec in suite_plan():
        ctx = make_run_context(services, spec, services.new_id(), suite_id, guard)
        await start_run(ctx)
        if await guard.spent() >= limit:
            await _skip(ctx)
        else:
            await _guarded_run(ctx)
    spent = await guard.spent()
    status = SuiteStatus.aborted_budget if spent >= limit else SuiteStatus.completed
    completed = SuiteCompleted(total_cost_micro_usd=spent, status=status.value)
    emitter = services.emitter_factory(suite_id, None)
    await emitter.emit(EventType.suite_completed, completed)
    return completed
