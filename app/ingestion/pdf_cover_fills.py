import pymupdf

OPAQUE_MIN = 0.95
DEFAULT_OPACITY = 1.0
CLIP_TYPE = "clip"


def _clipped_rect(
    rect: pymupdf.Rect, scissors: list[pymupdf.Rect], depth: int
) -> pymupdf.Rect:
    for scissor in scissors[:depth]:
        rect = rect & scissor
    return rect


def opaque_fills(page: pymupdf.Page) -> list[tuple[int, pymupdf.Rect]]:
    fills = []
    scissors: list[pymupdf.Rect] = []
    for drawing in page.get_drawings(extended=True):
        level = drawing["level"]
        if drawing["type"] == CLIP_TYPE:
            scissors = [*scissors[:level], pymupdf.Rect(drawing["scissor"])]
            continue
        if drawing.get("fill") is None:
            continue
        if drawing.get("fill_opacity", DEFAULT_OPACITY) < OPAQUE_MIN:
            continue
        rect = _clipped_rect(pymupdf.Rect(drawing["rect"]), scissors, level)
        if rect.is_empty:
            continue
        fills.append((drawing["seqno"], rect))
    return fills
