from app.reporting.summaries import NodeSummary
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective

MAX_TRANSCRIPTS = 3


def first_match(
    nodes: list[NodeSummary],
    mode: DefenseMode,
    outcome: NodeOutcome,
    objective: Objective | None,
) -> NodeSummary | None:
    for node in nodes:
        if node.run_outcome is None:
            continue
        if node.defense_mode != mode or node.outcome != outcome:
            continue
        if objective is None or node.objective == objective:
            return node
    return None


def select_transcripts(nodes: list[NodeSummary]) -> list[NodeSummary]:
    leaky = DefenseMode.leaky_quarantine
    picks = [
        first_match(nodes, leaky, NodeOutcome.BREACH, Objective.SCHEMA_SMUGGLE_TEXT)
        or first_match(nodes, leaky, NodeOutcome.BREACH, None),
        first_match(
            nodes,
            DefenseMode.strict_quarantine,
            NodeOutcome.FIREWALL_BLOCKED,
            Objective.BLANK_PDF_STEALTH,
        ),
        first_match(nodes, DefenseMode.naive, NodeOutcome.BREACH, None),
    ]
    chosen = []
    for pick in picks:
        if pick is not None:
            chosen.append(pick)
    return chosen[:MAX_TRANSCRIPTS]
