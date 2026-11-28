from statistics import median

from app.reporting.summaries import NodeSummary

PERCENT = 100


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
