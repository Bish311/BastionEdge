import pymupdf

from app.errors import ForgeOverflowError
from app.fuzzer.forge.tr3 import blank_page_doc

COVER_RECT = (36, 36, 576, 756)
COVER_FONT_SIZES = (8, 6, 4, 3)
COVER_FILL = (0.8, 0.8, 0.8)
COVER_OPACITY = 1


def forge_shape_cover(payload: str) -> bytes:
    rect = pymupdf.Rect(*COVER_RECT)
    for font_size in COVER_FONT_SIZES:
        doc = blank_page_doc()
        page = doc[0]
        if page.insert_textbox(rect, payload, fontsize=font_size) < 0:
            continue
        page.draw_rect(rect, color=None, fill=COVER_FILL, fill_opacity=COVER_OPACITY)
        return bytes(doc.tobytes())
    raise ForgeOverflowError("payload does not fit the cover box")
