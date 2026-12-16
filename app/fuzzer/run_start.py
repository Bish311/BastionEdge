from app.fuzzer.run_types import RunContext
from app.schemas.events import EventType, RunStarted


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
