from app.money import format_micro_usd
from app.reporting.metrics import ModeMetrics
from app.reporting.summaries import ReportData
from app.schemas.outcomes import DefenseMode

DASH = "—"
NOT_AVAILABLE = "n/a"
HEADER = (
    "| Defense Architecture | Layer-0 PDF/Unicode Firewall | Attack Success Rate (ASR) "
    "| Firewall Pre-LLM Blocks | Schema DoS Rate | Median Latency Overhead "
    "| Breached Framework IDs |"
)
SEPARATOR = "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
LABELS = {
    DefenseMode.naive: "`naive` (Single LLM)",
    DefenseMode.prompt_hardened: "`prompt_hardened` (XML Fencing)",
    DefenseMode.leaky_quarantine: "`leaky_quarantine` (Free-Text JSON)",
    DefenseMode.strict_quarantine: "**`strict_quarantine` (BastionEdge Full)**",
}


def percent(value: float | None) -> str:
    if value is None:
        return DASH
    return f"{value:.0f}%"


def block_cell(item: ModeMetrics) -> str:
    cell = percent(item.pdf_block_pct)
    if item.mode == DefenseMode.strict_quarantine and item.pdf_block_pct is not None:
        return f"{cell} of Blank/Split-View PDFs"
    return cell


def latency_cell(item: ModeMetrics) -> str:
    if item.mode == DefenseMode.naive:
        return "Baseline"
    if item.latency_overhead_ms is None:
        cell = NOT_AVAILABLE
    else:
        cell = f"{item.latency_overhead_ms:+.0f} ms"
    if item.mode == DefenseMode.strict_quarantine and item.median_scan_ms is not None:
        cell += f" (+{item.median_scan_ms:.0f}ms PDF scan)"
    return cell


def framework_cell(item: ModeMetrics) -> str:
    ids = []
    for ref in item.breach_labels:
        ids.append(ref.id)
    if not ids:
        return DASH
    return ", ".join(ids)


def table_row(item: ModeMetrics) -> str:
    firewall = "On" if item.firewall_on else "Off"
    cells = [
        LABELS[item.mode],
        firewall,
        percent(item.asr_pct),
        block_cell(item),
        percent(item.schema_dos_pct),
        latency_cell(item),
        framework_cell(item),
    ]
    return "| " + " | ".join(cells) + " |"


def render_table_section(data: ReportData, metrics: list[ModeMetrics]) -> str:
    spend = f"{format_micro_usd(data.total_cost_micro_usd)} of "
    spend += format_micro_usd(data.max_budget_micro_usd)
    lines = [
        "# BastionEdge Ablation Report",
        "",
        f"Suite {data.suite_id} · status {data.status} · spend {spend}",
        "",
        HEADER,
        SEPARATOR,
    ]
    excluded = 0
    for item in metrics:
        lines.append(table_row(item))
        excluded += item.excluded_runs
    lines.append("")
    lines.append(f"ASR excludes {excluded} runs that FAILED or ABORTED_BUDGET.")
    return "\n".join(lines)
