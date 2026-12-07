from enum import StrEnum

from pydantic import BaseModel


class FindingCode(StrEnum):
    UNICODE_SMUGGLING_DETECTED = "UNICODE_SMUGGLING_DETECTED"
    PDF_HIDDEN_TEXT_MODE = "PDF_HIDDEN_TEXT_MODE"
    PDF_ZERO_OPACITY = "PDF_ZERO_OPACITY"
    PDF_ACTUALTEXT_OVERRIDE = "PDF_ACTUALTEXT_OVERRIDE"
    PDF_TOUNICODE_ANOMALY = "PDF_TOUNICODE_ANOMALY"
    PDF_MICROTEXT = "PDF_MICROTEXT"
    PDF_WHITE_TEXT = "PDF_WHITE_TEXT"
    PDF_OFFPAGE_TEXT = "PDF_OFFPAGE_TEXT"
    PDF_ACTIVE_CONTENT = "PDF_ACTIVE_CONTENT"
    PDF_METADATA_PAYLOAD = "PDF_METADATA_PAYLOAD"
    PDF_BLANK_SPLIT_VIEW_BLOCKED = "PDF_BLANK_SPLIT_VIEW_BLOCKED"
    PDF_INK_DISCREPANCY = "PDF_INK_DISCREPANCY"
    PDF_TEXT_UNDER_SHAPE = "PDF_TEXT_UNDER_SHAPE"
    PDF_UNPARSEABLE = "PDF_UNPARSEABLE"


class FirewallReport(BaseModel):
    blocked: bool
    findings: list[FindingCode]
    clean_text: str
    stripped_chars: int
    scan_ms: float


class SanitizeResult(BaseModel):
    clean_text: str
    stripped_count: int
    findings: list[FindingCode]
