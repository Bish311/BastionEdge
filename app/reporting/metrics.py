from dataclasses import dataclass, replace

from app.reporting.frameworks import FrameworkRef, labels_for, merge_labels
from app.reporting.stats import median_or_none, pct, scan_values
from app.reporting.summaries import NodeSummary, ReportData, RunSummary
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective, RunOutcome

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
    breach_labels: list[FrameworkRef]


def mode_metrics(
    mode: DefenseMode, runs: list[RunSummary], nodes: list[NodeSummary]
) -> ModeMetrics:
    scored = 0
    excluded = 0
    breaches = 0
    pdf = 0
    blocks = 0
    latencies = []
    groups = []
    for item in runs:
        if item.avg_target_latency_ms is not None:
            latencies.append(item.avg_target_latency_ms)
        if item.outcome is None:
            continue
        if item.outcome in EXCLUDED:
            excluded += 1
            continue
        scored += 1
        if item.outcome == RunOutcome.BREACH:
            breaches += 1
            groups.append(
                labels_for(item.objective, item.pdf_carrier, item.breach_type)
            )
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
        excluded_runs=excluded,
        asr_pct=pct(breaches, scored),
        pdf_block_pct=pct(blocks, pdf),
        schema_dos_pct=pct(dos, len(nodes)),
        median_latency_ms=median_or_none(latencies),
        latency_overhead_ms=None,
        median_scan_ms=median_or_none(scan_values(nodes)),
        breach_labels=merge_labels(groups),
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
            if node.defense_mode == mode and node.run_outcome is not None:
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
