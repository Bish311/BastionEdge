from typing import Any

import pymupdf

from app.errors import PdfUnparseableError
from app.ingestion.pdf_cover_fills import opaque_fills
from app.schemas.firewall import FindingCode

MIN_COVERED_CHARS = 20
HALF = 0.5
STRIKE_MAX_RATIO = 0.2


def _centre_inside(bbox: tuple[float, float, float, float], rect: pymupdf.Rect) -> bool:
    x = (bbox[0] + bbox[2]) * HALF
    y = (bbox[1] + bbox[3]) * HALF
    return bool(rect.x0 <= x <= rect.x1 and rect.y0 <= y <= rect.y1)


def _span_covered_chars(
    span: dict[str, Any], fills: list[tuple[int, pymupdf.Rect]], limit: int
) -> int:
    span_rect = pymupdf.Rect(span["bbox"])
    min_height = STRIKE_MAX_RATIO * span["size"]
    live = []
    for fill_seqno, fill_rect in fills:
        if fill_seqno <= span["seqno"] or fill_rect.height < min_height:
            continue
        if fill_rect.intersects(span_rect):
            live.append(fill_rect)
    covered = 0
    if not live:
        return covered
    for char in span["chars"]:
        if chr(char[0]).isspace():
            continue
        for fill_rect in live:
            if _centre_inside(char[3], fill_rect):
                covered += 1
                break
        if covered >= limit:
            break
    return covered


def _page_covered_chars(page: pymupdf.Page, limit: int) -> int:
    fills = opaque_fills(page)
    covered = 0
    if not fills:
        return covered
    for span in page.get_texttrace():
        covered += _span_covered_chars(span, fills, limit - covered)
        if covered >= limit:
            break
    return covered


def scan_pdf_covers(pdf: bytes) -> list[FindingCode]:
    try:
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            if doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            covered = 0
            for page in doc:
                covered += _page_covered_chars(page, MIN_COVERED_CHARS - covered)
                if covered >= MIN_COVERED_CHARS:
                    return [FindingCode.PDF_TEXT_UNDER_SHAPE]
    except (
        pymupdf.FileDataError,
        ValueError,
        IndexError,
        TypeError,
        RuntimeError,
    ) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return []
