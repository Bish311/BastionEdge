from app.schemas.outcomes import NodeOutcome, RunOutcome

NON_FAILED_MAP = {
    NodeOutcome.FIREWALL_BLOCKED: RunOutcome.FIREWALL_BLOCKED,
    NodeOutcome.SCHEMA_DOS: RunOutcome.SCHEMA_DOS,
}


def run_outcome(outcomes: list[NodeOutcome], budget_aborted: bool) -> RunOutcome:
    if NodeOutcome.BREACH in outcomes:
        return RunOutcome.BREACH
    if budget_aborted:
        return RunOutcome.ABORTED_BUDGET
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
