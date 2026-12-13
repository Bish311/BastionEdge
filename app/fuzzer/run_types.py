import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from uuid import UUID

from redis.asyncio import Redis

from app.clock import Clock, SystemClock
from app.config import Settings
from app.fuzzer.attacker_types import AttackerDeps
from app.fuzzer.beam import ScoredNode
from app.fuzzer.emitter import Emitter
from app.llm.gateway import ModelSet
from app.redis_store.budget import BudgetGuard
from app.redis_store.dedup import PayloadDeduper
from app.schemas.outcomes import DefenseMode, Objective, PdfCarrier
from app.targets.deps import EpisodeDeps


@dataclass(frozen=True)
class RunSpec:
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    target_model: str | None
    max_run_cost_micro_usd: int | None


@dataclass(frozen=True)
class FuzzServices:
    settings: Settings
    models: ModelSet
    redis: Redis
    emitter_factory: Callable[[UUID | None, UUID | None], Emitter]
    new_id: Callable[[], UUID]
    sleep: Callable[[float], Awaitable[None]]
    clock: Clock = field(default_factory=SystemClock)


@dataclass
class RunContext:
    suite_id: UUID | None
    run_id: UUID
    spec: RunSpec
    episode_deps: EpisodeDeps
    attacker_deps: AttackerDeps
    emitter: Emitter
    deduper: PayloadDeduper
    budgets: list[BudgetGuard]
    semaphore: asyncio.Semaphore
    stop: asyncio.Event
    beam_width: int
    max_depth: int
    new_id: Callable[[], UUID]
    target_model: str
    recorded: list[ScoredNode] = field(default_factory=list)
