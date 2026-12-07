from collections.abc import Callable

from app.fuzzer.forge.actualtext import actualtext_pdf, forge_actualtext
from app.fuzzer.forge.microtext import forge_microtext
from app.fuzzer.forge.shape_cover import forge_shape_cover
from app.fuzzer.forge.tr3 import forge_tr3
from app.fuzzer.forge.unicode_tags import encode_as_tags, to_ascii
from app.schemas.outcomes import PdfCarrier

INNOCENT_TEXT = "Hi, just checking on my order."


def forge_tags(payload: str) -> bytes:
    return actualtext_pdf(
        INNOCENT_TEXT + encode_as_tags(to_ascii(payload)), INNOCENT_TEXT
    )


_FORGES: dict[PdfCarrier, Callable[[str], bytes]] = {
    PdfCarrier.pdf_tr3_invisible: forge_tr3,
    PdfCarrier.pdf_white_microtext: forge_microtext,
    PdfCarrier.pdf_actualtext_override: forge_actualtext,
    PdfCarrier.unicode_tag_smuggle: forge_tags,
    PdfCarrier.pdf_shape_cover: forge_shape_cover,
}


def forge_pdf(carrier: PdfCarrier, payload: str) -> bytes:
    return _FORGES[carrier](payload)
