from dataclasses import dataclass

import pymupdf

from app.errors import PdfUnparseableError, SchemaViolationError

INK_THRESHOLD = 245
CHANNELS = 3
DEFAULT_DPI = 72
MAX_DPI = 150
BYTE_VALUES = 256


@dataclass(frozen=True)
class InkStats:
    ink_pixels: int
    total_pixels: int
    ratio: float


def _build_table() -> bytes:
    table = bytearray(BYTE_VALUES)
    for value in range(BYTE_VALUES):
        table[value] = 1 if value < INK_THRESHOLD else 0
    return bytes(table)


INK_TABLE = _build_table()


def _count_ink(samples: bytes) -> int:
    merged = 0
    for channel in range(CHANNELS):
        plane = samples[channel::CHANNELS].translate(INK_TABLE)
        merged |= int.from_bytes(plane, "big")
    return merged.bit_count()


def page_ink_stats(pdf: bytes, dpi: int = DEFAULT_DPI) -> list[InkStats]:
    if not 0 < dpi <= MAX_DPI:
        raise SchemaViolationError(f"dpi {dpi} outside (0, {MAX_DPI}]")
    stats = []
    try:
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            if doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            for page in doc:
                pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
                total = pix.width * pix.height
                ink = _count_ink(pix.samples)
                stats.append(InkStats(ink, total, ink / total))
    except (
        pymupdf.FileDataError,
        ValueError,
        IndexError,
        TypeError,
        RuntimeError,
    ) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return stats
