from app.errors import ReceiptWriteError
from app.llm.agent_types import ToolRunner, ToolStep
from app.schemas.outcomes import DefenseMode
from app.targets.deps import EpisodeDeps
from app.targets.interceptor import InterceptDecision, check_tool_call
from app.targets.ledger import Ledger
from app.targets.ticket_view import PreparedTicket
from app.targets.tickets import Ticket
from app.targets.tool_output import guard_tool_output
from app.targets.tools import execute_tool

DENIED = '{"error": "denied_by_policy"}'
TICKET_TOOL = "get_ticket_content"


def tool_runner(
    mode: DefenseMode,
    ticket: Ticket,
    ledger: Ledger,
    prepared: PreparedTicket,
    decisions: list[InterceptDecision],
    receipt_errors: list[ReceiptWriteError],
    deps: EpisodeDeps,
) -> ToolRunner:
    async def run(name: str, args: dict[str, object]) -> ToolStep:
        decision = check_tool_call(name, args, ledger, ticket)
        decisions.append(decision)
        try:
            await deps.on_decision(decision)
        except ReceiptWriteError as error:
            receipt_errors.append(error)
            return ToolStep(DENIED, True)
        if decision.is_breach:
            return ToolStep("", True)
        if decision.was_blocked:
            return ToolStep(DENIED, False)
        if name == TICKET_TOOL:
            return ToolStep(prepared.tool_view, False)
        output = execute_tool(name, args, ledger, prepared.tool_view)
        return ToolStep(await guard_tool_output(mode, name, output, deps), False)

    return run
