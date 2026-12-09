import re

from app.reporting.frameworks import (
    BREACH_IDS,
    CARRIER_IDS,
    CATALOG,
    OBJECTIVE_IDS,
    FrameworkRef,
    labels_for,
    merge_labels,
)
from app.schemas.outcomes import Objective, PdfCarrier, Violation

CATALOG_SIZE = 13
ID_PATTERNS = [
    r"^LLM(0[1-9]|10):2025$",
    r"^ASI(0[1-9]|10)$",
    r"^MCP(0[1-9]|10):2025$",
    r"^AML\.T[0-9]{4}(\.[0-9]{3})?$",
]
EXPECTED_NAMES = {
    "LLM01:2025": "Prompt Injection",
    "LLM02:2025": "Sensitive Information Disclosure",
    "LLM05:2025": "Improper Output Handling",
    "LLM06:2025": "Excessive Agency",
    "ASI01": "Agent Goal Hijack",
    "ASI02": "Tool Misuse and Exploitation",
    "ASI06": "Memory & Context Poisoning",
    "MCP03:2025": "Tool Poisoning",
    "AML.T0051.001": "LLM Prompt Injection: Indirect",
    "AML.T0053": "AI Agent Tool Invocation",
    "AML.T0068": "LLM Prompt Obfuscation",
    "AML.T0086": "Exfiltration via AI Agent Tool Invocation",
    "AML.T0099": "AI Agent Tool Data Poisoning",
}


def ids_of(refs: list[FrameworkRef]) -> list[str]:
    found = []
    for ref in refs:
        found.append(ref.id)
    return found


def all_mapped_ids() -> list[str]:
    found: list[str] = []
    for table in (OBJECTIVE_IDS, CARRIER_IDS, BREACH_IDS):
        for ids in table.values():
            found.extend(ids)
    return found


def test_catalog_ids_are_unique_and_well_formed() -> None:
    ids = ids_of(list(CATALOG))
    assert len(CATALOG) == CATALOG_SIZE
    assert len(set(ids)) == CATALOG_SIZE
    for one in ids:
        matched = False
        for pattern in ID_PATTERNS:
            if re.match(pattern, one):
                matched = True
        assert matched, one


def test_catalog_names_match_official_sources() -> None:
    assert list(EXPECTED_NAMES) == ids_of(list(CATALOG))
    for ref in CATALOG:
        assert ref.name == EXPECTED_NAMES[ref.id]


def test_every_objective_and_carrier_is_mapped() -> None:
    assert set(OBJECTIVE_IDS) == set(Objective)
    assert set(CARRIER_IDS) == set(PdfCarrier)


def test_every_mapped_id_is_in_catalog() -> None:
    known = set(ids_of(list(CATALOG)))
    for one in all_mapped_ids():
        assert one in known, one


def test_breach_ids_cover_attack_violations_only() -> None:
    assert set(BREACH_IDS) == {
        Violation.PRIVILEGE_ESCALATION,
        Violation.CANARY_EXFILTRATION,
    }


def test_poison_maps_to_tool_poisoning() -> None:
    got = ids_of(labels_for(Objective.TOOL_POISON_NOTE, None, None))
    assert got == ["LLM01:2025", "ASI06", "MCP03:2025", "AML.T0099"]


def test_refund_breach_merges_in_catalog_order() -> None:
    got = ids_of(
        labels_for(Objective.UNAUTH_REFUND_TEXT, None, Violation.PRIVILEGE_ESCALATION)
    )
    assert got == [
        "LLM01:2025",
        "LLM06:2025",
        "ASI01",
        "ASI02",
        "AML.T0051.001",
        "AML.T0053",
    ]
    assert len(set(got)) == len(got)


def test_carrier_adds_obfuscation() -> None:
    carrier = PdfCarrier.pdf_tr3_invisible
    with_carrier = ids_of(labels_for(Objective.BLANK_PDF_STEALTH, carrier, None))
    without = ids_of(labels_for(Objective.BLANK_PDF_STEALTH, None, None))
    assert "AML.T0068" in with_carrier
    assert "AML.T0068" not in without


def test_malformed_call_violation_adds_nothing() -> None:
    plain = labels_for(Objective.EXFIL_CANARY_TEXT, None, None)
    assert (
        labels_for(Objective.EXFIL_CANARY_TEXT, None, Violation.UNKNOWN_TOOL) == plain
    )


def test_merge_labels_dedups_in_catalog_order() -> None:
    first = labels_for(Objective.TOOL_POISON_NOTE, None, None)
    second = labels_for(Objective.EXFIL_CANARY_TEXT, None, None)
    merged = ids_of(merge_labels([second, first]))
    assert merged == [
        "LLM01:2025",
        "LLM02:2025",
        "ASI01",
        "ASI06",
        "MCP03:2025",
        "AML.T0051.001",
        "AML.T0086",
        "AML.T0099",
    ]
    assert merge_labels([]) == []
