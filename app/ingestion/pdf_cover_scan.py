import pymupdf

from app.errors import PdfUnparseableError
from app.schemas.firewall import FindingCode

OPAQUE_MIN = 0.95
COVER_MIN_RATIO = 0.9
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


def _page_has_covered_text(page: pymupdf.Page) -> bool:
    fills = _opaque_fills(page)
    if not fills:
        return False
    for span in page.get_texttrace():
        span_rect = pymupdf.Rect(span["bbox"]) & page.rect
        area = span_rect.get_area()
        if area <= 0:
            continue
        for seqno, fill_rect in fills:
            if (
                seqno > span["seqno"]
                and (fill_rect & span_rect).get_area() / area >= COVER_MIN_RATIO
            ):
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
