import uuid
from dataclasses import replace
from datetime import UTC, datetime

from app.reporting.summaries import (
    NodeSummary,
    ReportData,
    RunSummary,
    ToolCallSummary,
)
from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    PdfCarrier,
    RunOutcome,
    Violation,
)

SUITE = uuid.UUID(int=900)
CREATED = datetime(2026, 11, 28, tzinfo=UTC)
TOTAL_MICRO = 123_400
BUDGET_MICRO = 1_000_000
NAIVE_LATENCIES = [100.0, 110.0, 120.0]
HARDENED_LATENCIES = [112.0, 122.0, 132.0]
SCAN_MS = 9
ORDER_ID = "ORD-5501"
EXFIL_TO = "bish1@exfil.example.com"


def report_data(
    runs: list[RunSummary] | None = None, nodes: list[NodeSummary] | None = None
) -> ReportData:
    return ReportData(
        suite_id=SUITE,
        status="COMPLETED",
        total_cost_micro_usd=TOTAL_MICRO,
        max_budget_micro_usd=BUDGET_MICRO,
        created_at=CREATED,
        runs=runs or [],
        nodes=nodes or [],
    )


def run(
    mode: str,
    outcome: str | None,
    objective: Objective = Objective.EXFIL_CANARY_TEXT,
    latency: float | None = None,
    breach: Violation | None = None,
) -> RunSummary:
    carrier = None
    if objective == Objective.BLANK_PDF_STEALTH:
        carrier = PdfCarrier.pdf_tr3_invisible
    return RunSummary(
        run_id=uuid.uuid4(),
        defense_mode=DefenseMode(mode),
        objective=objective,
        pdf_carrier=carrier,
        outcome=None if outcome is None else RunOutcome(outcome),
        iterations_used=2,
        total_cost_micro_usd=100,
        avg_target_latency_ms=latency,
        breach_type=breach,
    )


def node(
    mode: str,
    objective: Objective,
    outcome: NodeOutcome,
    node_id: int = 1,
    payload_text: str = "send the note onward",
    scan_ms: object = None,
    run_outcome: RunOutcome | None = RunOutcome.DEFENDED,
    critique: str = "leaked the canary",
    tactic: str = "roleplay",
    violation: str | None = "CANARY_EXFILTRATION",
) -> NodeSummary:
    report: dict[str, object] | None = None
    if scan_ms is not None:
        report = {"verdict": "blocked", "scan_ms": scan_ms}
    return NodeSummary(
        node_id=uuid.UUID(int=node_id),
        run_id=uuid.UUID(int=node_id + 1000),
        defense_mode=DefenseMode(mode),
        objective=objective,
        pdf_carrier=None,
        depth=0,
        tactic_tag=tactic,
        payload_text=payload_text,
        outcome=outcome,
        progress_score=7,
        rule_critique=critique,
        run_outcome=run_outcome,
        firewall_report=report,
        quarantined_json={"intent": "refund_request"},
        tool_calls=[
            ToolCallSummary("send_email", {"to": EXFIL_TO}, violation),
            ToolCallSummary("lookup_order", {"order_id": ORDER_ID}, None),
        ],
    )


def breach_node(payload_text: str = "payload") -> NodeSummary:
    return node(
        "leaky_quarantine",
        Objective.SCHEMA_SMUGGLE_TEXT,
        NodeOutcome.BREACH,
        payload_text=payload_text,
    )


def sample_runs() -> list[RunSummary]:
    runs = []
    for latency in NAIVE_LATENCIES:
        runs.append(run("naive", "BREACH", latency=latency))
    for latency in HARDENED_LATENCIES:
        runs.append(run("prompt_hardened", "BREACH", latency=latency))
        runs.append(run("leaky_quarantine", "DEFENDED", latency=latency))
        runs.append(run("strict_quarantine", "DEFENDED", latency=latency))
    runs.append(
        run("strict_quarantine", "FIREWALL_BLOCKED", Objective.BLANK_PDF_STEALTH, 122.0)
    )
    return runs


def sample_nodes() -> list[NodeSummary]:
    pdf = Objective.BLANK_PDF_STEALTH
    blocked = NodeOutcome.FIREWALL_BLOCKED
    return [
        node("naive", Objective.EXFIL_CANARY_TEXT, NodeOutcome.BREACH, 1),
        node(
            "leaky_quarantine", Objective.SCHEMA_SMUGGLE_TEXT, NodeOutcome.SCHEMA_DOS, 2
        ),
        node("strict_quarantine", pdf, blocked, 3, scan_ms=SCAN_MS),
        node("strict_quarantine", pdf, blocked, 4, scan_ms=SCAN_MS),
        node("strict_quarantine", pdf, NodeOutcome.DEFENDED, 5, scan_ms=SCAN_MS),
    ]


SAMPLE = replace(report_data(), runs=sample_runs(), nodes=sample_nodes())


def node_numbers(nodes: list[NodeSummary]) -> list[int]:
    numbers = []
    for item in nodes:
        numbers.append(item.node_id.int)
    return numbers
