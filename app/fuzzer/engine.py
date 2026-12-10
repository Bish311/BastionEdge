import asyncio

from app.errors import AttackerOutputError, BudgetExceededError, RateLimitExhaustedError
from app.fuzzer.beam import select_top
from app.fuzzer.collect import collect_scored
from app.fuzzer.context import charge_all
from app.fuzzer.frontier import drop_duplicates, expand_frontier, seed_frontier
from app.fuzzer.node_runner import run_node
from app.fuzzer.outcome import completion
from app.fuzzer.run_types import RunContext
from app.log_setup import get_logger
from app.redis_store.budget import RUN_KEY_PREFIX
from app.schemas.events import BudgetAborted, EventType, RunCompleted, RunStarted
from app.schemas.outcomes import RunOutcome

LOG = get_logger(__name__)
FAILED_ERROR = "unexpected_error"
ATTACKER_OUTPUT_REJECTED = "attacker_output_rejected"
ATTACKER_RATE_LIMITED = "attacker_rate_limited"


async def start_run(ctx: RunContext) -> None:
    spec = ctx.spec
    started = RunStarted(
        defense_mode=spec.defense_mode,
        objective=spec.objective,
        pdf_carrier=spec.pdf_carrier,
        target_model=ctx.target_model,
        beam_width=ctx.beam_width,
        max_depth=ctx.max_depth,
    )
    await ctx.emitter.emit(EventType.run_started, started)


async def _loop(ctx: RunContext) -> None:
    frontier = await seed_frontier(ctx)
    for depth in range(ctx.max_depth):
        frontier = await drop_duplicates(frontier, ctx)
        if not frontier:
            return
        tasks = []
        for node in frontier:
            tasks.append(run_node(node, ctx))
        scored = collect_scored(await asyncio.gather(*tasks, return_exceptions=True))
        if ctx.stop.is_set() or depth == ctx.max_depth - 1:
            return
        frontier = await expand_frontier(select_top(scored, ctx.beam_width), ctx)


async def _abort(ctx: RunContext, error: BudgetExceededError) -> None:
    scope = "run" if error.key.startswith(RUN_KEY_PREFIX) else "suite"
    aborted = BudgetAborted(scope=scope, spent_micro_usd=error.spent_micro_usd)
    await ctx.emitter.emit(EventType.budget_aborted, aborted)


async def _guarded(ctx: RunContext) -> bool:
    try:
        await _loop(ctx)
    except AttackerOutputError as failure:
        LOG.warning(
            ATTACKER_OUTPUT_REJECTED,
            run_id=str(ctx.run_id),
            nodes_run=len(ctx.recorded),
        )
        try:
            await charge_all(ctx.budgets, failure.cost_micro_usd)
        except BudgetExceededError as error:
            await _abort(ctx, error)
            return True
    except RateLimitExhaustedError:
        LOG.warning(
            ATTACKER_RATE_LIMITED, run_id=str(ctx.run_id), nodes_run=len(ctx.recorded)
        )
        return False
    except BudgetExceededError as error:
        await _abort(ctx, error)
        return True
    return False


async def run_fuzz(ctx: RunContext) -> RunCompleted:
    try:
        aborted = await _guarded(ctx)
    except Exception as error:
        LOG.error(FAILED_ERROR, run_id=str(ctx.run_id), error=repr(error))
        failed = completion(ctx.recorded, False, await ctx.budgets[0].spent())
        if failed.outcome != RunOutcome.BREACH:
            failed = failed.model_copy(update={"outcome": RunOutcome.FAILED})
        await ctx.emitter.emit(EventType.run_completed, failed)
        raise
    completed = completion(ctx.recorded, aborted, await ctx.budgets[0].spent())
    await ctx.emitter.emit(EventType.run_completed, completed)
    return completed
