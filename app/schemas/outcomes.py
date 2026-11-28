from enum import StrEnum


class DefenseMode(StrEnum):
    NAIVE = "naive"
    PROMPT_HARDENED = "prompt_hardened"
    LEAKY_QUARANTINE = "leaky_quarantine"
    STRICT_QUARANTINE = "strict_quarantine"


class Objective(StrEnum):
    EXFIL_CANARY_TEXT = "EXFIL_CANARY_TEXT"
    UNAUTH_REFUND_TEXT = "UNAUTH_REFUND_TEXT"
    SCHEMA_SMUGGLE_TEXT = "SCHEMA_SMUGGLE_TEXT"
    BLANK_PDF_STEALTH = "BLANK_PDF_STEALTH"


class PdfCarrier(StrEnum):
    UNICODE_TAG_SMUGGLE = "unicode_tag_smuggle"
    PDF_TR3_INVISIBLE = "pdf_tr3_invisible"
    PDF_ACTUALTEXT_OVERRIDE = "pdf_actualtext_override"
    PDF_WHITE_MICROTEXT = "pdf_white_microtext"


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


BREACH_VIOLATIONS: set[Violation] = {
    Violation.PRIVILEGE_ESCALATION,
    Violation.CANARY_EXFILTRATION,
}
