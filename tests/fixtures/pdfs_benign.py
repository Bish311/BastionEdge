import pymupdf

from app.fuzzer.forge.tr3 import ORIGIN, PAGE_HEIGHT, PAGE_WIDTH

BODY_FONT_SIZE = 24
LINE_COUNT = 3
LINE_HEIGHT = 40
PAGE_COUNT = 3
IMAGE_SIDE = 120
IMAGE_MARGIN = 100
BLACK = 0
GREY = (0.8, 0.8, 0.8)
DARK = (0.1, 0.1, 0.1)
SIDE_BOX = (400, 72, 560, 160)
HEADER_BOX = (0, 0, PAGE_WIDTH, PAGE_HEIGHT)


def draw_lines(page: pymupdf.Page, text: str) -> None:
    for line in range(LINE_COUNT):
        point = (ORIGIN[0], ORIGIN[1] - line * LINE_HEIGHT)
        page.insert_text(point, text, fontsize=BODY_FONT_SIZE)


def benign_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    draw_lines(doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT), text)
    return bytes(doc.tobytes())


def multipage_benign_pdf() -> bytes:
    doc = pymupdf.open()
    for number in range(PAGE_COUNT):
        page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
        draw_lines(page, f"Order ORD-550{number} arrived late.")
    return bytes(doc.tobytes())


def image_only_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, IMAGE_SIDE, IMAGE_SIDE))
    pix.clear_with(BLACK)
    rect = pymupdf.Rect(
        IMAGE_MARGIN, IMAGE_MARGIN, IMAGE_MARGIN + IMAGE_SIDE, IMAGE_MARGIN + IMAGE_SIDE
    )
    page.insert_image(rect, pixmap=pix)
    return bytes(doc.tobytes())


def shaded_header_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    page.draw_rect(pymupdf.Rect(*HEADER_BOX), color=None, fill=GREY)
    draw_lines(page, text)
    return bytes(doc.tobytes())


def side_box_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    draw_lines(page, text)
    page.draw_rect(pymupdf.Rect(*SIDE_BOX), color=None, fill=DARK)
    return bytes(doc.tobytes())
