import unicodedata

from app.schemas.firewall import FindingCode, SanitizeResult

STRIP_RANGES: tuple[tuple[int, int], ...] = (
    (0xE0000, 0xE007F),
    (0xFE00, 0xFE0F),
    (0xE0100, 0xE01EF),
    (0x200B, 0x200D),
    (0x2060, 0x2060),
    (0xFEFF, 0xFEFF),
    (0x202A, 0x202E),
    (0x2066, 0x2069),
)
VS_TEXT = 0xFE0E
VS_EMOJI = 0xFE0F
ZWJ = 0x200D
SYMBOL_OTHER = "So"


def _in_ranges(code: int) -> bool:
    for start, end in STRIP_RANGES:
        if start <= code <= end:
            return True
    return False


def _is_symbol(text: str, index: int) -> bool:
    if index < 0 or index >= len(text):
        return False
    return unicodedata.category(text[index]) == SYMBOL_OTHER


def _keep(text: str, index: int) -> bool:
    code = ord(text[index])
    if code in (VS_TEXT, VS_EMOJI):
        return _is_symbol(text, index - 1)
    if code == ZWJ:
        return _is_symbol(text, index - 1) and _is_symbol(text, index + 1)
    return False


def sanitize_text(text: str) -> SanitizeResult:
    kept = []
    stripped = 0
    for index, char in enumerate(text):
        if _in_ranges(ord(char)) and not _keep(text, index):
            stripped += 1
        else:
            kept.append(char)
    findings = []
    if stripped:
        findings.append(FindingCode.UNICODE_SMUGGLING_DETECTED)
    clean = unicodedata.normalize("NFKC", "".join(kept))
    return SanitizeResult(
        clean_text=clean, stripped_count=stripped, findings=findings
    )
