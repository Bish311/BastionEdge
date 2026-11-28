import io
from collections.abc import Sequence

import pikepdf
from pikepdf import Dictionary, Name, Operator, String

from app.fuzzer.forge.tr3 import ORIGIN, PAGE_HEIGHT, PAGE_WIDTH

SPAN_FONT_SIZE = 12
PLACEHOLDER = " "


def _instruction(
    operands: Sequence[pikepdf.Object | int | float], operator: str
) -> pikepdf.ContentStreamInstruction:
    return pikepdf.ContentStreamInstruction(operands, Operator(operator))


def actualtext_pdf(actual: str, shown: str) -> bytes:
    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(PAGE_WIDTH, PAGE_HEIGHT))
    font = pdf.make_indirect(
        Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)
    )
    page = pdf.pages[0]
    page.Resources = Dictionary(Font=Dictionary(F1=font))
    props = Dictionary(ActualText=String(actual))
    instructions = [
        _instruction([Name.Span, props], "BDC"),
        _instruction([], "BT"),
        _instruction([Name.F1, SPAN_FONT_SIZE], "Tf"),
        _instruction([ORIGIN[0], ORIGIN[1]], "Td"),
        _instruction([String(shown)], "Tj"),
        _instruction([], "ET"),
        _instruction([], "EMC"),
    ]
    page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(instructions))
    out = io.BytesIO()
    pdf.save(out)
    return out.getvalue()


def forge_actualtext(payload: str) -> bytes:
    return actualtext_pdf(payload, PLACEHOLDER)
