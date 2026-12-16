from dataclasses import replace
from uuid import UUID

from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from app.errors import ReceiptWriteError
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
        try:
            await ctx.emitter.emit(EventType.tool_intercepted, receipt, node_id)
        except (SQLAlchemyError, RedisError, OSError) as error:
            raise ReceiptWriteError(str(error)) from error

    return replace(ctx.episode_deps, on_decision=on_decision)
