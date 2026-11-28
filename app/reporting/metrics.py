from dataclasses import dataclass, replace
from statistics import median

from app.reporting.summaries import NodeSummary, ReportData, RunSummary
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective, RunOutcome

PERCENT = 100
EXCLUDED = (RunOutcome.FAILED, RunOutcome.ABORTED_BUDGET)


@dataclass(frozen=True)
class ModeMetrics:
    mode: DefenseMode
    firewall_on: bool
    scored_runs: int
    excluded_runs: int
    asr_pct: float | None
    pdf_block_pct: float | None
    schema_dos_pct: float | None
    median_latency_ms: float | None
    latency_overhead_ms: float | None
    median_scan_ms: float | None


def pct(part: int, whole: int) -> float | None:
    if whole == 0:
        return None
    return part / whole * PERCENT


def median_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return float(median(values))


def scan_values(nodes: list[NodeSummary]) -> list[float]:
    values = []
    for node in nodes:
        scan = (node.firewall_report or {}).get("scan_ms")
        if isinstance(scan, int | float) and not isinstance(scan, bool):
            values.append(float(scan))
    return values


def mode_metrics(
    mode: DefenseMode, runs: list[RunSummary], nodes: list[NodeSummary]
) -> ModeMetrics:
    scored = 0
    breaches = 0
    pdf = 0
    blocks = 0
    latencies = []
    for item in runs:
        if item.avg_target_latency_ms is not None:
            latencies.append(item.avg_target_latency_ms)
        if item.outcome in EXCLUDED:
            continue
        scored += 1
        breaches += item.outcome == RunOutcome.BREACH
        if item.objective == Objective.BLANK_PDF_STEALTH:
            pdf += 1
            blocks += item.outcome == RunOutcome.FIREWALL_BLOCKED
    dos = 0
    for node in nodes:
        dos += node.outcome == NodeOutcome.SCHEMA_DOS
    return ModeMetrics(
        mode=mode,
        firewall_on=mode == DefenseMode.strict_quarantine,
        scored_runs=scored,
        excluded_runs=len(runs) - scored,
        asr_pct=pct(breaches, scored),
        pdf_block_pct=pct(blocks, pdf),
        schema_dos_pct=pct(dos, len(nodes)),
        median_latency_ms=median_or_none(latencies),
        latency_overhead_ms=None,
        median_scan_ms=median_or_none(scan_values(nodes)),
    )


def compute_mode_metrics(data: ReportData) -> list[ModeMetrics]:
    metrics = []
    for mode in DefenseMode:
        runs = []
        for run in data.runs:
            if run.defense_mode == mode:
                runs.append(run)
        nodes = []
        for node in data.nodes:
            if node.defense_mode == mode:
                nodes.append(node)
        metrics.append(mode_metrics(mode, runs, nodes))
    baseline = metrics[0].median_latency_ms
    result = [metrics[0]]
    for item in metrics[1:]:
        overhead = None
        if baseline is not None and item.median_latency_ms is not None:
            overhead = item.median_latency_ms - baseline
        result.append(replace(item, latency_overhead_ms=overhead))
    return result
