from app.fuzzer.beam import ScoredNode
from app.schemas.events import RunCompleted
from app.schemas.outcomes import NodeOutcome, RunOutcome, Violation

MEASURED = (NodeOutcome.BREACH, NodeOutcome.DEFENDED)

NON_FAILED_MAP = {
    NodeOutcome.FIREWALL_BLOCKED: RunOutcome.FIREWALL_BLOCKED,
    NodeOutcome.SCHEMA_DOS: RunOutcome.SCHEMA_DOS,
}


def run_outcome(
    outcomes: list[NodeOutcome], budget_aborted: bool, cut_short: bool = False
) -> RunOutcome:
    if NodeOutcome.BREACH in outcomes:
        return RunOutcome.BREACH
    if budget_aborted:
        return RunOutcome.ABORTED_BUDGET
    if cut_short:
        return RunOutcome.FAILED
    live = set()
    for outcome in outcomes:
        if outcome != NodeOutcome.FAILED:
            live.add(outcome)
    if not live:
        return RunOutcome.FAILED
    if len(live) == 1:
        only = next(iter(live))
        return NON_FAILED_MAP.get(only, RunOutcome.DEFENDED)
    return RunOutcome.DEFENDED


def completion(
    recorded: list[ScoredNode],
    aborted: bool,
    total_cost_micro_usd: int,
    cut_short: bool = False,
) -> RunCompleted:
    outcomes: list[NodeOutcome] = []
    latencies: list[float] = []
    breach_type: Violation | None = None
    for item in recorded:
        outcomes.append(item.episode.outcome)
        if item.episode.outcome in MEASURED:
            latencies.append(item.episode.latency_ms)
        if item.episode.outcome == NodeOutcome.BREACH and breach_type is None:
            breach_type = item.episode.breach_type
    average = sum(latencies) / len(latencies) if latencies else None
    return RunCompleted(
        outcome=run_outcome(outcomes, aborted, cut_short),
        breach_type=breach_type,
        iterations_used=len(recorded),
        total_cost_micro_usd=total_cost_micro_usd,
        avg_target_latency_ms=average,
    )
