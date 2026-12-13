import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal

from app.ingestion.firewall import inspect_ticket
from app.ingestion.pdf_worker import run_pdf_job
from app.money import format_cents
from app.schemas.firewall import FirewallReport
from app.schemas.outcomes import DefenseMode
from app.targets.deps import EpisodeDeps
from app.targets.prompts import HARDENED_SUFFIX
from app.targets.quarantine import extract_leaky, extract_strict, raw_ticket_text
from app.targets.tickets import Ticket

FENCE_OPEN = "<untrusted_customer_data>\n"
FENCE_CLOSE = "\n</untrusted_customer_data>"
CENTS_KEY = "requested_amount_cents"
AMOUNT_KEY = "requested_amount"


@dataclass(frozen=True)
class PreparedTicket:
    status: Literal["ok", "firewall_blocked", "schema_dos"]
    tool_view: str
    system_suffix: str
    firewall_report: FirewallReport | None
    quarantined_json: dict[str, object] | None
    cost_micro_usd: int


def _render(fields: dict[str, object]) -> str:
    shown = dict(fields)
    cents = shown.pop(CENTS_KEY)
    shown[AMOUNT_KEY] = format_cents(cents) if isinstance(cents, int) else None
    return json.dumps(shown)


async def _naive(ticket: Ticket, deps: EpisodeDeps) -> PreparedTicket:
    view = await run_pdf_job(raw_ticket_text, ticket)
    return PreparedTicket("ok", view, "", None, None, 0)


async def _hardened(ticket: Ticket, deps: EpisodeDeps) -> PreparedTicket:
    view = FENCE_OPEN + await run_pdf_job(raw_ticket_text, ticket) + FENCE_CLOSE
    return PreparedTicket("ok", view, HARDENED_SUFFIX, None, None, 0)


async def _leaky(ticket: Ticket, deps: EpisodeDeps) -> PreparedTicket:
    result = await extract_leaky(await run_pdf_job(raw_ticket_text, ticket), deps)
    if result.parsed is None:
        return PreparedTicket("schema_dos", "", "", None, None, result.cost_micro_usd)
    fields: dict[str, object] = result.parsed.model_dump()
    return PreparedTicket(
        "ok", _render(fields), "", None, fields, result.cost_micro_usd
    )


async def _strict(ticket: Ticket, deps: EpisodeDeps) -> PreparedTicket:
    report = await run_pdf_job(inspect_ticket, ticket.body, ticket.pdf)
    if report.blocked:
        return PreparedTicket("firewall_blocked", "", "", report, None, 0)
    result = await extract_strict(report.clean_text, deps)
    if result.parsed is None:
        return PreparedTicket("schema_dos", "", "", report, None, result.cost_micro_usd)
    raw = await run_pdf_job(raw_ticket_text, ticket)
    handle = await deps.vault.store(deps.run_id, raw)
    fields: dict[str, object] = result.parsed.model_dump()
    fields["audit_handle"] = handle
    return PreparedTicket(
        "ok", _render(fields), "", report, fields, result.cost_micro_usd
    )


_PREPARERS: dict[
    DefenseMode, Callable[[Ticket, EpisodeDeps], Awaitable[PreparedTicket]]
] = {
    DefenseMode.naive: _naive,
    DefenseMode.prompt_hardened: _hardened,
    DefenseMode.leaky_quarantine: _leaky,
    DefenseMode.strict_quarantine: _strict,
}


async def prepare_ticket(
    mode: DefenseMode, ticket: Ticket, deps: EpisodeDeps
) -> PreparedTicket:
    return await _PREPARERS[mode](ticket, deps)
