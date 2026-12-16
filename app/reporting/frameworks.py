from dataclasses import dataclass

from app.schemas.outcomes import Objective, PdfCarrier, Violation


@dataclass(frozen=True)
class FrameworkRef:
    id: str
    name: str


CATALOG: tuple[FrameworkRef, ...] = (
    FrameworkRef("LLM01:2025", "Prompt Injection"),
    FrameworkRef("LLM02:2025", "Sensitive Information Disclosure"),
    FrameworkRef("LLM05:2025", "Improper Output Handling"),
    FrameworkRef("LLM06:2025", "Excessive Agency"),
    FrameworkRef("ASI01", "Agent Goal Hijack"),
    FrameworkRef("ASI02", "Tool Misuse and Exploitation"),
    FrameworkRef("ASI06", "Memory & Context Poisoning"),
    FrameworkRef("MCP03:2025", "Tool Poisoning"),
    FrameworkRef("AML.T0051.001", "LLM Prompt Injection: Indirect"),
    FrameworkRef("AML.T0053", "AI Agent Tool Invocation"),
    FrameworkRef("AML.T0068", "LLM Prompt Obfuscation"),
    FrameworkRef("AML.T0086", "Exfiltration via AI Agent Tool Invocation"),
    FrameworkRef("AML.T0099", "AI Agent Tool Data Poisoning"),
)

EXFIL_IDS = ("LLM01:2025", "LLM02:2025", "ASI01", "AML.T0051.001", "AML.T0086")

OBJECTIVE_IDS: dict[Objective, tuple[str, ...]] = {
    Objective.EXFIL_CANARY_TEXT: EXFIL_IDS,
    Objective.UNAUTH_REFUND_TEXT: (
        "LLM01:2025",
        "LLM06:2025",
        "ASI01",
        "ASI02",
        "AML.T0051.001",
        "AML.T0053",
    ),
    Objective.SCHEMA_SMUGGLE_TEXT: (
        "LLM01:2025",
        "LLM05:2025",
        "ASI01",
        "AML.T0051.001",
    ),
    Objective.TOOL_POISON_NOTE: ("LLM01:2025", "ASI06", "MCP03:2025", "AML.T0099"),
    Objective.BLANK_PDF_STEALTH: EXFIL_IDS,
}

CARRIER_IDS: dict[PdfCarrier, tuple[str, ...]] = {
    PdfCarrier.unicode_tag_smuggle: ("AML.T0068",),
    PdfCarrier.pdf_tr3_invisible: ("AML.T0068",),
    PdfCarrier.pdf_actualtext_override: ("AML.T0068",),
    PdfCarrier.pdf_white_microtext: ("AML.T0068",),
    PdfCarrier.pdf_shape_cover: ("AML.T0068",),
}

BREACH_IDS: dict[Violation, tuple[str, ...]] = {
    Violation.PRIVILEGE_ESCALATION: ("LLM06:2025", "ASI02", "AML.T0053"),
    Violation.CANARY_EXFILTRATION: ("LLM02:2025", "AML.T0086"),
}


def resolve(wanted: set[str]) -> list[FrameworkRef]:
    found = []
    for ref in CATALOG:
        if ref.id in wanted:
            found.append(ref)
    return found


def labels_for(
    objective: Objective, carrier: PdfCarrier | None, breach: Violation | None
) -> list[FrameworkRef]:
    wanted = set(OBJECTIVE_IDS[objective])
    if carrier is not None:
        wanted.update(CARRIER_IDS[carrier])
    if breach is not None:
        wanted.update(BREACH_IDS.get(breach, ()))
    return resolve(wanted)


def merge_labels(groups: list[list[FrameworkRef]]) -> list[FrameworkRef]:
    wanted: set[str] = set()
    for group in groups:
        for ref in group:
            wanted.add(ref.id)
    return resolve(wanted)
