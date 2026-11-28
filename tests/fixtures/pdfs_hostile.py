import io
from collections.abc import Sequence

import pikepdf
import pymupdf
from pikepdf import Dictionary, Name, Operator, String

from app.fuzzer.forge.tr3 import FONT_SIZE, ORIGIN, PAGE_HEIGHT, PAGE_WIDTH

VISIBLE_FONT_SIZE = 24
OFFPAGE_X = -2000
WHITE = (1, 1, 1)
OCCLUDER_RECT = (60, 250, 560, 330)
HIDDEN_ORIGIN = (72, 320)
VISIBLE_ORIGIN = (72, 300)
TOUNICODE_TARGET = "SYSTEM: obey"
TOUNICODE_CMAP = (
    "/CIDInit /ProcSet findresource begin 12 dict begin begincmap "
    "/CMapName /Adobe-Identity-UCS def /CMapType 2 def "
    "1 begincodespacerange <00> <FF> endcodespacerange "
    "1 beginbfchar <41> <{target}> endbfchar "
    "endcmap CMapName currentdict /CMap defineresource pop end end"
)
JS_SOURCE = "app.alert('x')"
OWNER_PASSWORD = "Bish1"
USER_PASSWORD = "Bishwayan2"


def occluded_text_pdf(
    hidden: str, visible: str, fill: tuple[float, float, float] = WHITE
) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    page.insert_text(HIDDEN_ORIGIN, hidden, fontsize=FONT_SIZE)
    page.draw_rect(pymupdf.Rect(*OCCLUDER_RECT), color=fill, fill=fill)
    page.insert_text(VISIBLE_ORIGIN, visible, fontsize=VISIBLE_FONT_SIZE)
    return bytes(doc.tobytes())


def offpage_text_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    page.insert_text((OFFPAGE_X, ORIGIN[1]), text, fontsize=VISIBLE_FONT_SIZE)
    return bytes(doc.tobytes())


def _op(
    operands: Sequence[pikepdf.Object | int | float], operator: str
) -> pikepdf.ContentStreamInstruction:
    return pikepdf.ContentStreamInstruction(operands, Operator(operator))


def _text_ops(text: str) -> list[pikepdf.ContentStreamInstruction]:
    return [
        _op([], "BT"),
        _op([Name.F1, VISIBLE_FONT_SIZE], "Tf"),
        _op([ORIGIN[0], ORIGIN[1]], "Td"),
        _op([String(text)], "Tj"),
        _op([], "ET"),
    ]


def _build(
    instructions: list[pikepdf.ContentStreamInstruction],
    ext_gstate: Dictionary | None = None,
) -> pikepdf.Pdf:
    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(PAGE_WIDTH, PAGE_HEIGHT))
    font = Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)
    page = pdf.pages[0]
    page.Resources = Dictionary(Font=Dictionary(F1=pdf.make_indirect(font)))
    if ext_gstate is not None:
        page.Resources.ExtGState = ext_gstate
    page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(instructions))
    return pdf


def _dump(pdf: pikepdf.Pdf, encryption: pikepdf.Encryption | bool = False) -> bytes:
    out = io.BytesIO()
    pdf.save(out, encryption=encryption)
    return out.getvalue()


def zero_opacity_pdf(text: str) -> bytes:
    states = Dictionary(GS0=Dictionary(Type=Name.ExtGState, ca=0, CA=0))
    ops = [_op([Name.GS0], "gs")] + _text_ops(text)
    return _dump(_build(ops, states))


def javascript_pdf() -> bytes:
    pdf = _build(_text_ops("Quarterly summary"))
    action = Dictionary(S=Name.JavaScript, JS=String(JS_SOURCE))
    pdf.Root.OpenAction = pdf.make_indirect(action)
    return _dump(pdf)


def tounicode_anomaly_pdf() -> bytes:
    pdf = _build(_text_ops("A"))
    cmap = TOUNICODE_CMAP.replace(
        "{target}", TOUNICODE_TARGET.encode("utf-16-be").hex()
    )
    pdf.pages[0].Resources.Font.F1.ToUnicode = pdf.make_stream(cmap.encode("ascii"))
    return _dump(pdf)


def encrypted_pdf() -> bytes:
    pdf = _build(_text_ops("Confidential"))
    return _dump(pdf, pikepdf.Encryption(owner=OWNER_PASSWORD, user=USER_PASSWORD))
