import io

import pikepdf
import pymupdf

from app.errors import SchemaViolationError

ACTUALTEXT_KEY = "/ActualText"
BDC_OPERATOR = "BDC"
PAGE_SEPARATOR = "\n"


def _actualtext_strings(page: pikepdf.Page) -> list[str]:
    found = []
    for instruction in pikepdf.parse_content_stream(page):
        if str(instruction.operator) != BDC_OPERATOR:
            continue
        props = instruction.operands[-1]
        if isinstance(props, pikepdf.Dictionary) and ACTUALTEXT_KEY in props:
            found.append(str(props[ACTUALTEXT_KEY]))
    return found


def extract_pdf_pages(pdf: bytes) -> list[str]:
    try:
        fitz_doc = pymupdf.open(stream=pdf, filetype="pdf")
        pike_doc = pikepdf.open(io.BytesIO(pdf))
    except (pymupdf.FileDataError, pikepdf.PdfError) as exc:
        raise SchemaViolationError(f"unparseable pdf: {exc}") from exc
    pages = []
    with fitz_doc, pike_doc:
        for index, page in enumerate(fitz_doc):
            text = page.get_text(clip=pymupdf.INFINITE_RECT())
            parts = [text]
            for override in _actualtext_strings(pike_doc.pages[index]):
                if override not in text:
                    parts.append(override)
            pages.append(PAGE_SEPARATOR.join(parts))
    return pages


def extract_pdf_text(pdf: bytes) -> str:
    return PAGE_SEPARATOR.join(extract_pdf_pages(pdf))
