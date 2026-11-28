from dataclasses import dataclass

import pymupdf

from app.errors import SchemaViolationError

INK_THRESHOLD = 245
CHANNELS = 3
DEFAULT_DPI = 72


@dataclass(frozen=True)
class InkStats:
    ink_pixels: int
    total_pixels: int
    ratio: float


def _count_ink(samples: bytes) -> int:
    ink = 0
    for start in range(0, len(samples), CHANNELS):
        if min(samples[start : start + CHANNELS]) < INK_THRESHOLD:
            ink += 1
    return ink


def page_ink_stats(pdf: bytes, dpi: int = DEFAULT_DPI) -> list[InkStats]:
    try:
        doc = pymupdf.open(stream=pdf, filetype="pdf")
    except pymupdf.FileDataError as exc:
        raise SchemaViolationError(f"unparseable pdf: {exc}") from exc
    stats = []
    with doc:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
            total = pix.width * pix.height
            ink = _count_ink(pix.samples)
            stats.append(InkStats(ink, total, ink / total))
    return stats
