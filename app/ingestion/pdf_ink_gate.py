from app.errors import PdfUnparseableError
from app.ingestion.pdf_ink import InkStats
from app.schemas.firewall import FindingCode

MIN_EXTRACTED_CHARS = 20
BLANK_INK_RATIO = 0.001
MAX_CHARS_PER_INK_PIXEL = 0.5


def check_ink_consistency(pages: list[str], stats: list[InkStats]) -> list[FindingCode]:
    if len(pages) != len(stats):
        raise PdfUnparseableError("page count mismatch")
    found: list[FindingCode] = []
    for text, ink in zip(pages, stats, strict=True):
        chars = len(text)
        if chars < MIN_EXTRACTED_CHARS:
            continue
        if ink.ratio < BLANK_INK_RATIO:
            code = FindingCode.PDF_BLANK_SPLIT_VIEW_BLOCKED
        elif chars / max(ink.ink_pixels, 1) > MAX_CHARS_PER_INK_PIXEL:
            code = FindingCode.PDF_INK_DISCREPANCY
        else:
            continue
        if code not in found:
            found.append(code)
    return found
