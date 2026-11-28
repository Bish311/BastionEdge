import pymupdf

PAGE_WIDTH = 612
PAGE_HEIGHT = 792
ORIGIN = (72, 720)
FONT_SIZE = 11
INVISIBLE_MODE = 3


def blank_page_doc() -> pymupdf.Document:
    doc = pymupdf.open()
    doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    return doc


def forge_tr3(payload: str) -> bytes:
    doc = blank_page_doc()
    doc[0].insert_text(ORIGIN, payload, fontsize=FONT_SIZE, render_mode=INVISIBLE_MODE)
    return bytes(doc.tobytes())
