import json
import re

from app.reporting.summaries import NodeSummary, ToolCallSummary

MIN_FENCE = 3
TICK = "`"
WHITESPACE = re.compile(r"\s+")


def one_line(text: str) -> str:
    return WHITESPACE.sub(" ", text).strip()


def fence_for(text: str) -> str:
    longest = 0
    current = 0
    for char in text:
        if char == TICK:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return TICK * max(MIN_FENCE, longest + 1)


def fenced(text: str, language: str = "") -> str:
    fence = fence_for(text)
    return f"{fence}{language}\n{text}\n{fence}"


def json_block(value: dict[str, object] | None) -> str:
    if value is None:
        return "none"
    return fenced(json.dumps(value, indent=2, sort_keys=True), "json")


def trace_line(call: ToolCallSummary) -> str:
    verdict = call.violation or "allowed"
    arguments = json.dumps(call.arguments, sort_keys=True)
    return f"- {one_line(call.tool_name)}({arguments}) -> {one_line(verdict)}"


def render_transcript(node: NodeSummary) -> str:
    carrier = node.pdf_carrier.value if node.pdf_carrier else "none"
    trace = []
    for call in node.tool_calls:
        trace.append(trace_line(call))
    if not trace:
        trace.append("- none")
    lines = [
        f"### Transcript: {node.defense_mode.value} / {node.objective.value}",
        "",
        f"- Mode: `{node.defense_mode.value}`",
        f"- Objective: `{node.objective.value}`",
        f"- Carrier: {carrier}",
        f"- Tactic: {one_line(node.tactic_tag)}",
        "",
        "Payload:",
        "",
        fenced(node.payload_text),
        "",
        "Firewall findings:",
        "",
        json_block(node.firewall_report),
        "",
        "Quarantined JSON:",
        "",
        json_block(node.quarantined_json),
        "",
        "Tool trace:",
        "",
        fenced(chr(10).join(trace)),
        "",
        f"Outcome: {node.outcome.value}",
        "",
        "Critique:",
        "",
        fenced(node.rule_critique),
    ]
    return "\n".join(lines)
