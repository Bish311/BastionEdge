import pymupdf

from app.errors import ForgeOverflowError
from app.fuzzer.forge.tr3 import blank_page_doc

COVER_RECT = (36, 36, 576, 756)
COVER_FONT_SIZE = 8
COVER_FILL = (0.8, 0.8, 0.8)
COVER_OPACITY = 1


def forge_shape_cover(payload: str) -> bytes:
    doc = blank_page_doc()
    page = doc[0]
    rect = pymupdf.Rect(*COVER_RECT)
    if page.insert_textbox(rect, payload, fontsize=COVER_FONT_SIZE) < 0:
        raise ForgeOverflowError("payload does not fit the cover box")
    page.draw_rect(rect, color=None, fill=COVER_FILL, fill_opacity=COVER_OPACITY)
    return bytes(doc.tobytes())
