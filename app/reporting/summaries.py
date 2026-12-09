import uuid
from dataclasses import dataclass
from datetime import datetime

from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    PdfCarrier,
    RunOutcome,
    Violation,
)


@dataclass(frozen=True)
class ToolCallSummary:
    tool_name: str
    arguments: dict[str, object]
    violation: str | None


@dataclass(frozen=True)
class RunSummary:
    run_id: uuid.UUID
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    outcome: RunOutcome | None
    iterations_used: int
    total_cost_micro_usd: int
    avg_target_latency_ms: float | None
    breach_type: Violation | None = None


@dataclass(frozen=True)
class NodeSummary:
    node_id: uuid.UUID
    run_id: uuid.UUID
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    depth: int
    tactic_tag: str
    payload_text: str
    outcome: NodeOutcome
    progress_score: int
    rule_critique: str
    run_outcome: RunOutcome | None
    firewall_report: dict[str, object] | None
    quarantined_json: dict[str, object] | None
    tool_calls: list[ToolCallSummary]


@dataclass(frozen=True)
class ReportData:
    suite_id: uuid.UUID
    status: str
    total_cost_micro_usd: int
    max_budget_micro_usd: int
    created_at: datetime
    runs: list[RunSummary]
    nodes: list[NodeSummary]


def to_carrier(value: str | None) -> PdfCarrier | None:
    if value is None:
        return None
    return PdfCarrier(value)


def to_run_outcome(value: str | None) -> RunOutcome | None:
    if value is None:
        return None
    return RunOutcome(value)


def to_violation(value: str | None) -> Violation | None:
    if value is None:
        return None
    return Violation(value)
