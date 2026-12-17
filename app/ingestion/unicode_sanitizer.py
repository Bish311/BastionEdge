import unicodedata

from app.schemas.firewall import FindingCode, SanitizeResult

STRIP_RANGES: tuple[tuple[int, int], ...] = (
    (0xE0000, 0xE007F),
    (0xFE00, 0xFE0F),
    (0xE0100, 0xE01EF),
    (0x200B, 0x200F),
    (0x2060, 0x2064),
    (0xFEFF, 0xFEFF),
    (0x202A, 0x202E),
    (0x2066, 0x2069),
    (0x206A, 0x206F),
    (0xFFF9, 0xFFFB),
    (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A),
    (0x00AD, 0x00AD),
    (0x034F, 0x034F),
    (0x061C, 0x061C),
    (0x115F, 0x1160),
    (0x180E, 0x180E),
    (0x3164, 0x3164),
    (0xFFA0, 0xFFA0),
)
VS_TEXT = 0xFE0E
VS_EMOJI = 0xFE0F
ZWJ = 0x200D
SYMBOL_OTHER = "So"
VS_PREV_CATEGORIES = ("So", "Sm", "Po")
SKIN_TONE_START = 0x1F3FB
SKIN_TONE_END = 0x1F3FF
KEYCAP = "\u20e3"
KEYCAP_BASES = "0123456789#*"


def _in_ranges(code: int) -> bool:
    for start, end in STRIP_RANGES:
        if start <= code <= end:
            return True
    return False


def _category(text: str, index: int) -> str:
    if index < 0 or index >= len(text):
        return ""
    return unicodedata.category(text[index])


def _keep_vs(text: str, index: int) -> bool:
    if _category(text, index - 1) in VS_PREV_CATEGORIES:
        return True
    if index == 0 or text[index - 1] not in KEYCAP_BASES:
        return False
    return text[index + 1 : index + 2] == KEYCAP


def _keep_zwj(text: str, index: int) -> bool:
    if index == 0 or _category(text, index + 1) != SYMBOL_OTHER:
        return False
    prev = ord(text[index - 1])
    if _category(text, index - 1) == SYMBOL_OTHER:
        return True
    if SKIN_TONE_START <= prev <= SKIN_TONE_END:
        return True
    return prev == VS_EMOJI and _keep_vs(text, index - 1)


def _keep(text: str, index: int) -> bool:
    code = ord(text[index])
    if code in (VS_TEXT, VS_EMOJI):
        return _keep_vs(text, index)
    if code == ZWJ:
        return _keep_zwj(text, index)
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
    return SanitizeResult(clean_text=clean, stripped_count=stripped, findings=findings)
