from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID

from app.clock import Clock
from app.llm.cost import TokenRates
from app.llm.gateway import ChatModel
from app.redis_store.vault import HandleVault
from app.targets.interceptor import InterceptDecision


async def ignore_decision(decision: InterceptDecision) -> None:
    return None


@dataclass
class EpisodeDeps:
    privileged_model: ChatModel
    quarantine_model: ChatModel
    vault: HandleVault
    target_rates: TokenRates
    quarantine_rates: TokenRates
    retries: int
    sleep: Callable[[float], Awaitable[None]]
    max_turns: int
    run_id: UUID
    clock: Clock
    on_decision: Callable[[InterceptDecision], Awaitable[None]] = ignore_decision
