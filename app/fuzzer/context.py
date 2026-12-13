import asyncio
import random
from uuid import UUID

from app.config import Settings
from app.errors import BudgetExceededError
from app.fuzzer.attacker_types import AttackerDeps
from app.fuzzer.run_types import FuzzServices, RunContext, RunSpec
from app.llm.gateway import Role, build_chat_model, rates_for
from app.redis_store.budget import BudgetGuard, run_budget_key
from app.redis_store.dedup import PayloadDeduper
from app.redis_store.vault import HandleVault
from app.targets.deps import EpisodeDeps


async def charge_all(budgets: list[BudgetGuard], micro_usd: int) -> None:
    first: BudgetExceededError | None = None
    for guard in budgets:
        try:
            await guard.charge(micro_usd)
        except BudgetExceededError as error:
            if first is None:
                first = error
    if first is not None:
        raise first


def _episode_deps(services: FuzzServices, spec: RunSpec, run_id: UUID) -> EpisodeDeps:
    settings: Settings = services.settings
    privileged = services.models.privileged
    if spec.target_model is not None:
        override = settings.model_copy(update={"target_model": spec.target_model})
        privileged = build_chat_model(Role.target, override)
    return EpisodeDeps(
        privileged_model=privileged,
        quarantine_model=services.models.quarantine,
        vault=HandleVault(services.redis, random.Random(run_id.int)),
        target_rates=rates_for(Role.target, settings),
        quarantine_rates=rates_for(Role.quarantine, settings),
        retries=settings.rate_limit_retries,
        sleep=services.sleep,
        max_turns=settings.max_agent_turns,
        run_id=run_id,
        clock=services.clock,
    )


def make_run_context(
    services: FuzzServices,
    spec: RunSpec,
    run_id: UUID,
    suite_id: UUID | None,
    suite_budget: BudgetGuard | None,
) -> RunContext:
    settings = services.settings
    attacker = AttackerDeps(
        services.models.attacker,
        rates_for(Role.attacker, settings),
        settings.rate_limit_retries,
        services.sleep,
    )
    cap = settings.max_run_cost_micro_usd
    limit = min(spec.max_run_cost_micro_usd or cap, cap)
    budgets = [BudgetGuard(services.redis, run_budget_key(run_id), limit)]
    if suite_budget is not None:
        budgets.append(suite_budget)
    return RunContext(
        suite_id,
        run_id,
        spec,
        _episode_deps(services, spec, run_id),
        attacker,
        services.emitter_factory(suite_id, run_id),
        PayloadDeduper(services.redis),
        budgets,
        asyncio.Semaphore(settings.max_concurrency),
        asyncio.Event(),
        settings.beam_width,
        settings.max_depth,
        services.new_id,
        spec.target_model or settings.target_model,
    )
