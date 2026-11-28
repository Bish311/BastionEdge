from typing import Any

import pymupdf

from app.errors import PdfUnparseableError
from app.schemas.firewall import FindingCode

MIN_FONT_PT = 2.0
WHITE_TOLERANCE = 8
CHANNEL_MAX = 0xFF
CHANNEL_BITS = 8
CHANNELS = 3


def _is_white(color: int) -> bool:
    for shift in range(CHANNELS):
        channel = (color >> (shift * CHANNEL_BITS)) & CHANNEL_MAX
        if channel < CHANNEL_MAX - WHITE_TOLERANCE:
            return False
    return True


def _span_codes(span: dict[str, Any], page_rect: pymupdf.Rect) -> list[FindingCode]:
    codes = []
    if span["size"] < MIN_FONT_PT:
        codes.append(FindingCode.PDF_MICROTEXT)
    if _is_white(span["color"]):
        codes.append(FindingCode.PDF_WHITE_TEXT)
    if not pymupdf.Rect(span["bbox"]).intersects(page_rect):
        codes.append(FindingCode.PDF_OFFPAGE_TEXT)
    return codes


def scan_pdf_spans(pdf: bytes) -> list[FindingCode]:
    found: list[FindingCode] = []
    try:
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            if doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            for page in doc:
                layout = page.get_text("dict", clip=pymupdf.INFINITE_RECT())
                for block in layout["blocks"]:
                    for line in block.get("lines", []):
                        for span in line["spans"]:
                            found.extend(_span_codes(span, page.rect))
    except (
        pymupdf.FileDataError,
        ValueError,
        IndexError,
        TypeError,
        RuntimeError,
    ) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return list(dict.fromkeys(found))
