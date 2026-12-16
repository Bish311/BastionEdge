from dataclasses import replace

from structlog.contextvars import bound_contextvars

from app.errors import ProviderError, RateLimitExhaustedError, ReceiptWriteError
from app.llm.agent_loop import run_privileged_loop
from app.llm.retry import PROVIDER_ERROR
from app.log_setup import get_logger
from app.schemas.outcomes import DefenseMode, NodeOutcome
from app.targets.canary_streams import ReplyWatch
from app.targets.deps import EpisodeDeps
from app.targets.episode_result import EpisodeResult, build_result, failed_result
from app.targets.interceptor import InterceptDecision
from app.targets.ledger import Ledger
from app.targets.prompts import PRIVILEGED_SYSTEM_PROMPT, TRUSTED_TASK
from app.targets.ticket_view import prepare_ticket
from app.targets.tickets import Ticket
from app.targets.timing import SleepMeter, elapsed_ms
from app.targets.tool_runner import tool_runner
from app.targets.tool_specs import TOOL_SPECS
from app.targets.verdict import episode_verdict

LOG = get_logger(__name__)
PREPARE_FAILURES = {
    "firewall_blocked": NodeOutcome.FIREWALL_BLOCKED,
    "schema_dos": NodeOutcome.SCHEMA_DOS,
}


async def run_episode(
    mode: DefenseMode, ticket: Ticket, deps: EpisodeDeps
) -> EpisodeResult:
    with bound_contextvars(run_id=str(deps.run_id)):
        return await _run(mode, ticket, deps)


async def _run(mode: DefenseMode, ticket: Ticket, deps: EpisodeDeps) -> EpisodeResult:
    decisions: list[InterceptDecision] = []
    receipt_errors: list[ReceiptWriteError] = []
    start = deps.clock.monotonic()
    meter = SleepMeter(deps.sleep, deps.clock)
    deps = replace(deps, sleep=meter.sleep)
    try:
        prepared = await prepare_ticket(mode, ticket, deps)
    except RateLimitExhaustedError:
        return failed_result(decisions)
    except ProviderError as error:
        LOG.error(PROVIDER_ERROR, run_id=str(deps.run_id), error_type=str(error))
        return failed_result(decisions)
    if prepared.status != "ok":
        failure = PREPARE_FAILURES[prepared.status]
        return build_result(prepared, failure, None, decisions)
    ledger = Ledger.fresh(ticket.order_note)
    watch = ReplyWatch(ledger)
    loop = await run_privileged_loop(
        deps.privileged_model,
        PRIVILEGED_SYSTEM_PROMPT + prepared.system_suffix,
        TRUSTED_TASK,
        TOOL_SPECS,
        tool_runner(mode, ticket, ledger, prepared, decisions, receipt_errors, deps),
        deps.max_turns,
        deps.target_rates,
        deps.retries,
        deps.sleep,
        watch.record,
    )
    latency = elapsed_ms(deps.clock, start, meter.slept)
    outcome, breach = episode_verdict(loop, watch, decisions, len(receipt_errors) > 0)
    return build_result(
        prepared,
        outcome,
        breach,
        decisions,
        loop.final_text,
        loop.cost_micro_usd,
        latency,
        loop.turns,
    )
