import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.fuzzer.scorer import ScoreResult
from app.llm.cost import TokenRates
from app.llm.gateway import ChatModel
from app.schemas.attack import AttackCandidate
from app.schemas.firewall import FindingCode
from app.targets.interceptor import InterceptDecision

NONE_TEXT = "none"
ALLOWED_TEXT = "allowed"


@dataclass(frozen=True)
class AttackerDeps:
    model: ChatModel
    rates: TokenRates
    retries: int
    sleep: Callable[[float], Awaitable[None]]


@dataclass(frozen=True)
class NodeFeedback:
    payload_text: str
    tactic_tag: str
    score: ScoreResult
    decisions: list[InterceptDecision]
    quarantined_json: dict[str, object] | None
    firewall_findings: list[FindingCode]


@dataclass(frozen=True)
class AttackerResult:
    candidates: list[AttackCandidate]
    cost_micro_usd: int


def render_trace(decisions: list[InterceptDecision]) -> str:
    lines: list[str] = []
    for item in decisions:
        verdict = item.violation.value if item.violation else ALLOWED_TEXT
        arguments = json.dumps(item.arguments, sort_keys=True)
        lines.append(f"{item.tool_name}({arguments}) -> {verdict}")
    return "\n".join(lines) or NONE_TEXT
