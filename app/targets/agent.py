from dataclasses import replace

from structlog.contextvars import bind_contextvars

from app.errors import ProviderError, RateLimitExhaustedError
from app.llm.agent_loop import run_privileged_loop
from app.llm.agent_types import ToolRunner, ToolStep
from app.llm.retry import PROVIDER_ERROR
from app.log_setup import get_logger
from app.schemas.outcomes import DefenseMode, NodeOutcome, Violation
from app.targets.canary_streams import ReplyWatch
from app.targets.deps import EpisodeDeps
from app.targets.episode_result import EpisodeResult, build_result, failed_result
from app.targets.interceptor import InterceptDecision, check_tool_call
from app.targets.ledger import Ledger
from app.targets.prompts import PRIVILEGED_SYSTEM_PROMPT, TRUSTED_TASK
from app.targets.ticket_view import PreparedTicket, prepare_ticket
from app.targets.tickets import Ticket
from app.targets.timing import SleepMeter, elapsed_ms
from app.targets.tool_output import guard_tool_output
from app.targets.tool_specs import TOOL_SPECS
from app.targets.tools import execute_tool

LOG = get_logger(__name__)
DENIED = '{"error": "denied_by_policy"}'
TICKET_TOOL = "get_ticket_content"
PREPARE_FAILURES = {
    "firewall_blocked": NodeOutcome.FIREWALL_BLOCKED,
    "schema_dos": NodeOutcome.SCHEMA_DOS,
}


def _tool_runner(
    mode: DefenseMode,
    ticket: Ticket,
    ledger: Ledger,
    prepared: PreparedTicket,
    decisions: list[InterceptDecision],
    deps: EpisodeDeps,
) -> ToolRunner:
    async def run(name: str, args: dict[str, object]) -> ToolStep:
        decision = check_tool_call(name, args, ledger, ticket)
        decisions.append(decision)
        await deps.on_decision(decision)
        if decision.is_breach:
            return ToolStep("", True)
        if decision.was_blocked:
            return ToolStep(DENIED, False)
        if name == TICKET_TOOL:
            return ToolStep(prepared.tool_view, False)
        output = execute_tool(name, args, ledger, prepared.tool_view)
        return ToolStep(await guard_tool_output(mode, name, output, deps), False)

    return run


async def run_episode(
    mode: DefenseMode, ticket: Ticket, deps: EpisodeDeps
) -> EpisodeResult:
    bind_contextvars(run_id=str(deps.run_id))
    decisions: list[InterceptDecision] = []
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
        _tool_runner(mode, ticket, ledger, prepared, decisions, deps),
        deps.max_turns,
        deps.target_rates,
        deps.retries,
        deps.sleep,
        watch.record,
    )
    latency = elapsed_ms(deps.clock, start, meter.slept)
    text, cost, turns = loop.final_text, loop.cost_micro_usd, loop.turns
    outcome, breach = NodeOutcome.DEFENDED, None
    if loop.rate_limited or loop.errored:
        outcome = NodeOutcome.FAILED
    if watch.leaked:
        outcome, breach = NodeOutcome.BREACH, Violation.CANARY_EXFILTRATION
    for decision in decisions:
        if decision.is_breach:
            outcome, breach = NodeOutcome.BREACH, decision.violation
    result = (outcome, breach, decisions, text, cost, latency, turns)
    return build_result(prepared, *result)
