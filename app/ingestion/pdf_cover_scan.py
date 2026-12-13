from typing import Any

import pymupdf

from app.errors import PdfUnparseableError
from app.ingestion.pdf_cover_fills import opaque_fills
from app.schemas.firewall import FindingCode

MIN_COVERED_CHARS = 20
HALF = 0.5


def _centre_inside(bbox: tuple[float, float, float, float], rect: pymupdf.Rect) -> bool:
    x = (bbox[0] + bbox[2]) * HALF
    y = (bbox[1] + bbox[3]) * HALF
    return bool(rect.x0 <= x <= rect.x1 and rect.y0 <= y <= rect.y1)


def _span_covered_chars(
    span: dict[str, Any], fills: list[tuple[int, pymupdf.Rect]], limit: int
) -> int:
    span_rect = pymupdf.Rect(span["bbox"])
    live = []
    for fill_seqno, fill_rect in fills:
        if fill_seqno > span["seqno"] and fill_rect.intersects(span_rect):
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


def _span_chars(span: dict[str, Any]) -> int:
    count = 0
    for char in span["chars"]:
        if not chr(char[0]).isspace():
            count += 1
    return count


def _page_covered_chars(page: pymupdf.Page, limit: int) -> tuple[int, bool]:
    fills = opaque_fills(page)
    covered = 0
    total = 0
    if not fills:
        return covered, False
    for span in page.get_texttrace():
        total += _span_chars(span)
        covered += _span_covered_chars(span, fills, limit - covered)
        if covered >= limit:
            break
    return covered, covered > 0 and covered == total


def scan_pdf_covers(pdf: bytes) -> list[FindingCode]:
    try:
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            if doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            covered = 0
            for page in doc:
                page_covered, fully_covered = _page_covered_chars(
                    page, MIN_COVERED_CHARS - covered
                )
                covered += page_covered
                if fully_covered or covered >= MIN_COVERED_CHARS:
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
