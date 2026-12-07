from typing import Any

import pymupdf

from app.errors import PdfUnparseableError
from app.schemas.firewall import FindingCode

OPAQUE_MIN = 0.95
MIN_COVERED_CHARS = 20
HALF = 0.5
DEFAULT_OPACITY = 1.0


def _opaque_fills(page: pymupdf.Page) -> list[tuple[int, pymupdf.Rect]]:
    fills = []
    for drawing in page.get_drawings():
        if drawing.get("fill") is None:
            continue
        if drawing.get("fill_opacity", DEFAULT_OPACITY) < OPAQUE_MIN:
            continue
        fills.append((drawing["seqno"], pymupdf.Rect(drawing["rect"])))
    return fills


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


def _page_has_covered_text(page: pymupdf.Page) -> bool:
    fills = _opaque_fills(page)
    if not fills:
        return False
    covered = 0
    for span in page.get_texttrace():
        covered += _span_covered_chars(span, fills, MIN_COVERED_CHARS - covered)
        if covered >= MIN_COVERED_CHARS:
            return True
    return False


def scan_pdf_covers(pdf: bytes) -> list[FindingCode]:
    try:
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            if doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            for page in doc:
                if _page_has_covered_text(page):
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
