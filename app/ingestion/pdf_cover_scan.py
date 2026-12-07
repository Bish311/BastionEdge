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


def _is_covered(
    char: tuple[int, int, tuple[float, float], tuple[float, float, float, float]],
    fills: list[tuple[int, pymupdf.Rect]],
    seqno: int,
) -> bool:
    if chr(char[0]).isspace():
        return False
    centre = (
        pymupdf.Rect(char[3]).tl
        + (pymupdf.Rect(char[3]).br - pymupdf.Rect(char[3]).tl) * HALF
    )
    for fill_seqno, fill_rect in fills:
        if fill_seqno > seqno and fill_rect.contains(centre):
            return True
    return False


def _page_has_covered_text(page: pymupdf.Page) -> bool:
    fills = _opaque_fills(page)
    if not fills:
        return False
    covered = 0
    for span in page.get_texttrace():
        for char in span["chars"]:
            if _is_covered(char, fills, span["seqno"]):
                covered += 1
    return covered >= MIN_COVERED_CHARS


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
