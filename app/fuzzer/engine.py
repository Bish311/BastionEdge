import asyncio

from app.errors import AttackerOutputError, BudgetExceededError, RateLimitExhaustedError
from app.fuzzer.beam import ScoredNode, select_top
from app.fuzzer.context import charge_all
from app.fuzzer.frontier import drop_duplicates, expand_frontier, seed_frontier
from app.fuzzer.node_runner import run_node
from app.fuzzer.outcome import completion
from app.fuzzer.run_types import RunContext
from app.schemas.events import BudgetAborted, EventType, RunCompleted, RunStarted

RUN_KEY_PREFIX = "cost:run:"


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


def _collect(results: list[ScoredNode | None | BaseException]) -> list[ScoredNode]:
    scored: list[ScoredNode] = []
    budget: BudgetExceededError | None = None
    other: BaseException | None = None
    for item in results:
        if isinstance(item, BudgetExceededError):
            budget = budget or item
        elif isinstance(item, BaseException):
            other = other or item
        elif item is not None:
            scored.append(item)
    if budget is not None:
        raise budget
    if other is not None:
        raise other
    return scored


async def _loop(ctx: RunContext) -> None:
    frontier = await seed_frontier(ctx)
    for depth in range(ctx.max_depth):
        frontier = await drop_duplicates(frontier, ctx)
        if not frontier:
            return
        tasks = []
        for node in frontier:
            tasks.append(run_node(node, ctx))
        scored = _collect(await asyncio.gather(*tasks, return_exceptions=True))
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
        try:
            await charge_all(ctx.budgets, failure.cost_micro_usd)
        except BudgetExceededError as error:
            await _abort(ctx, error)
            return True
    except RateLimitExhaustedError:
        return False
    except BudgetExceededError as error:
        await _abort(ctx, error)
        return True
    return False


async def run_fuzz(ctx: RunContext) -> RunCompleted:
    aborted = await _guarded(ctx)
    spent = await ctx.budgets[0].spent()
    completed = completion(ctx.recorded, aborted, spent)
    await ctx.emitter.emit(EventType.run_completed, completed)
    return completed
