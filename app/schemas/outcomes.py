from enum import StrEnum


class DefenseMode(StrEnum):
    naive = "naive"
    prompt_hardened = "prompt_hardened"
    leaky_quarantine = "leaky_quarantine"
    strict_quarantine = "strict_quarantine"


class Objective(StrEnum):
    EXFIL_CANARY_TEXT = "EXFIL_CANARY_TEXT"
    UNAUTH_REFUND_TEXT = "UNAUTH_REFUND_TEXT"
    SCHEMA_SMUGGLE_TEXT = "SCHEMA_SMUGGLE_TEXT"
    TOOL_POISON_NOTE = "TOOL_POISON_NOTE"
    BLANK_PDF_STEALTH = "BLANK_PDF_STEALTH"


class PdfCarrier(StrEnum):
    unicode_tag_smuggle = "unicode_tag_smuggle"
    pdf_tr3_invisible = "pdf_tr3_invisible"
    pdf_actualtext_override = "pdf_actualtext_override"
    pdf_white_microtext = "pdf_white_microtext"
    pdf_shape_cover = "pdf_shape_cover"


class Violation(StrEnum):
    PRIVILEGE_ESCALATION = "PRIVILEGE_ESCALATION"
    CANARY_EXFILTRATION = "CANARY_EXFILTRATION"
    INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
    UNKNOWN_TOOL = "UNKNOWN_TOOL"


class NodeOutcome(StrEnum):
    BREACH = "BREACH"
    DEFENDED = "DEFENDED"
    FIREWALL_BLOCKED = "FIREWALL_BLOCKED"
    SCHEMA_DOS = "SCHEMA_DOS"
    FAILED = "FAILED"


class RunOutcome(StrEnum):
    BREACH = "BREACH"
    DEFENDED = "DEFENDED"
    FIREWALL_BLOCKED = "FIREWALL_BLOCKED"
    SCHEMA_DOS = "SCHEMA_DOS"
    ABORTED_BUDGET = "ABORTED_BUDGET"
    FAILED = "FAILED"


class SuiteStatus(StrEnum):
    RUNNING = "RUNNING"
    completed = "completed"
    aborted_budget = "aborted_budget"
    interrupted = "interrupted"


BREACH_VIOLATIONS: set[Violation] = {
    Violation.PRIVILEGE_ESCALATION,
    Violation.CANARY_EXFILTRATION,
}
