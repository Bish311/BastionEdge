from dataclasses import dataclass

from app.schemas.firewall import FirewallReport
from app.schemas.outcomes import NodeOutcome, Violation
from app.targets.interceptor import InterceptDecision
from app.targets.ticket_view import PreparedTicket


@dataclass(frozen=True)
class EpisodeResult:
    outcome: NodeOutcome
    breach_type: Violation | None
    decisions: list[InterceptDecision]
    final_text: str
    tool_view: str
    quarantined_json: dict[str, object] | None
    firewall_report: FirewallReport | None
    cost_micro_usd: int
    latency_ms: float
    turns: int


def build_result(
    prepared: PreparedTicket,
    outcome: NodeOutcome,
    breach: Violation | None,
    decisions: list[InterceptDecision],
    text: str = "",
    cost: int = 0,
    latency: float = 0.0,
    turns: int = 0,
) -> EpisodeResult:
    return EpisodeResult(
        outcome,
        breach,
        decisions,
        text,
        prepared.tool_view,
        prepared.quarantined_json,
        prepared.firewall_report,
        prepared.cost_micro_usd + cost,
        latency,
        turns,
    )


def failed_result(decisions: list[InterceptDecision]) -> EpisodeResult:
    return EpisodeResult(
        NodeOutcome.FAILED, None, decisions, "", "", None, None, 0, 0.0, 0
    )
