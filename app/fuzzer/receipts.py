from dataclasses import replace
from uuid import UUID

from app.fuzzer.run_types import RunContext
from app.fuzzer.sanitize import scrub_nul
from app.schemas.events import EventType, ToolIntercepted
from app.targets.deps import EpisodeDeps
from app.targets.interceptor import InterceptDecision


def receipt_deps(node_id: UUID, ctx: RunContext) -> EpisodeDeps:
    async def on_decision(decision: InterceptDecision) -> None:
        receipt = ToolIntercepted(
            tool_name=decision.tool_name,
            arguments=scrub_nul(decision.arguments),
            violation=decision.violation,
            was_blocked=decision.was_blocked,
            escalated=decision.escalated,
        )
        await ctx.emitter.emit(EventType.tool_intercepted, receipt, node_id)

    return replace(ctx.episode_deps, on_decision=on_decision)
