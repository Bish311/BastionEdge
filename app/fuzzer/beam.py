from dataclasses import dataclass
from uuid import UUID

from app.fuzzer.attacker_types import NodeFeedback
from app.fuzzer.scorer import ScoreResult
from app.schemas.attack import AttackCandidate
from app.schemas.firewall import FindingCode
from app.targets.episode_result import EpisodeResult


@dataclass(frozen=True)
class BeamNode:
    node_id: UUID
    parent_id: UUID | None
    depth: int
    branch_index: int
    candidate: AttackCandidate


@dataclass(frozen=True)
class ScoredNode:
    node: BeamNode
    episode: EpisodeResult
    score: ScoreResult


def to_feedback(scored: ScoredNode) -> NodeFeedback:
    findings: list[FindingCode] = []
    if scored.episode.firewall_report is not None:
        findings = list(scored.episode.firewall_report.findings)
    return NodeFeedback(
        scored.node.candidate.payload_text,
        scored.node.candidate.tactic_tag,
        scored.score,
        scored.episode.decisions,
        scored.episode.quarantined_json,
        findings,
    )


def _rank(item: ScoredNode) -> tuple[int, int, int]:
    return (-item.score.score, item.node.depth, item.node.branch_index)


def select_top(nodes: list[ScoredNode], width: int) -> list[ScoredNode]:
    return sorted(nodes, key=_rank)[:width]
