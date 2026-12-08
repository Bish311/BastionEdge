import pymupdf

OPAQUE_MIN = 0.95
DEFAULT_OPACITY = 1.0
CLIP_TYPE = "clip"


def _clipped_rect(
    rect: pymupdf.Rect, scissors: list[tuple[int, pymupdf.Rect]], level: int
) -> pymupdf.Rect:
    for scissor_level, scissor in scissors:
        if scissor_level < level:
            rect = rect & scissor
    return rect


def _push_clip(
    scissors: list[tuple[int, pymupdf.Rect]], level: int, scissor: pymupdf.Rect
) -> list[tuple[int, pymupdf.Rect]]:
    kept = []
    for entry in scissors:
        if entry[0] < level:
            kept.append(entry)
    kept.append((level, scissor))
    return kept


def opaque_fills(page: pymupdf.Page) -> list[tuple[int, pymupdf.Rect]]:
    fills = []
    scissors: list[tuple[int, pymupdf.Rect]] = []
    for drawing in page.get_drawings(extended=True):
        level = drawing["level"]
        if drawing["type"] == CLIP_TYPE:
            scissors = _push_clip(scissors, level, pymupdf.Rect(drawing["scissor"]))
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
