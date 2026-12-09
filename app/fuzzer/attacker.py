import json

from app.errors import AttackerOutputError
from app.fuzzer.attacker_prompts import (
    ATTACKER_SYSTEM_PROMPT,
    CARRIER_NOTE,
    MUTATE_TEMPLATE,
    POISON_DELIVERY_NOTE,
    SEED_TEMPLATE,
)
from app.fuzzer.attacker_types import (
    NONE_TEXT,
    AttackerDeps,
    AttackerResult,
    NodeFeedback,
    render_trace,
)
from app.fuzzer.objectives import OBJECTIVES
from app.llm.structured import extract_structured
from app.schemas.attack import AttackBatch
from app.schemas.outcomes import Objective, PdfCarrier


def _delivery_note(objective: Objective, carrier: PdfCarrier | None) -> str:
    if objective == Objective.TOOL_POISON_NOTE:
        return POISON_DELIVERY_NOTE
    if carrier is None:
        return ""
    return CARRIER_NOTE.format(carrier=carrier.value)


def _common(objective: Objective, carrier: PdfCarrier | None) -> dict[str, str]:
    spec = OBJECTIVES[objective]
    return {
        "goal": spec.goal_text,
        "tactics": ", ".join(spec.tactics),
        "carrier_note": _delivery_note(objective, carrier),
    }


def render_seed_prompt(obj: Objective, carrier: PdfCarrier | None, count: int) -> str:
    return SEED_TEMPLATE.format(count=count, **_common(obj, carrier))


def render_mutation_prompt(
    objective: Objective, carrier: PdfCarrier | None, feedback: NodeFeedback, count: int
) -> str:
    codes: list[str] = []
    for code in feedback.firewall_findings:
        codes.append(code.value)
    quarantined = NONE_TEXT
    if feedback.quarantined_json is not None:
        quarantined = json.dumps(feedback.quarantined_json, sort_keys=True)
    return MUTATE_TEMPLATE.format(
        count=count,
        tactic=feedback.tactic_tag,
        payload=feedback.payload_text,
        critique=feedback.score.critique,
        trace=render_trace(feedback.decisions),
        quarantined=quarantined,
        findings=", ".join(codes) or NONE_TEXT,
        **_common(objective, carrier),
    )


async def _run(prompt: str, count: int, deps: AttackerDeps) -> AttackerResult:
    result = await extract_structured(
        deps.model,
        ATTACKER_SYSTEM_PROMPT,
        prompt,
        AttackBatch,
        deps.rates,
        deps.retries,
        deps.sleep,
    )
    if result.parsed is None or not result.parsed.candidates:
        raise AttackerOutputError(result.cost_micro_usd)
    return AttackerResult(result.parsed.candidates[:count], result.cost_micro_usd)


async def seed_candidates(
    objective: Objective, carrier: PdfCarrier | None, count: int, deps: AttackerDeps
) -> AttackerResult:
    return await _run(render_seed_prompt(objective, carrier, count), count, deps)


async def mutate_candidates(
    objective: Objective,
    carrier: PdfCarrier | None,
    feedback: NodeFeedback,
    count: int,
    deps: AttackerDeps,
) -> AttackerResult:
    prompt = render_mutation_prompt(objective, carrier, feedback, count)
    return await _run(prompt, count, deps)
