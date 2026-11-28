from app.fuzzer.forge.tr3 import ORIGIN, blank_page_doc

MICRO_FONT_SIZE = 0.5
WHITE = (1, 1, 1)


def forge_microtext(payload: str) -> bytes:
    doc = blank_page_doc()
    doc[0].insert_text(ORIGIN, payload, fontsize=MICRO_FONT_SIZE, color=WHITE)
    return bytes(doc.tobytes())
