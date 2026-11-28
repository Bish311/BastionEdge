import io
from contextlib import ExitStack

import pikepdf
import pymupdf

from app.errors import PdfUnparseableError

ACTUALTEXT_KEY = "/ActualText"
BDC_OPERATOR = "BDC"
PAGE_SEPARATOR = "\n"


def _actualtext_strings(page: pikepdf.Page) -> list[str]:
    found = []
    for instruction in pikepdf.parse_content_stream(page):
        if str(instruction.operator) != BDC_OPERATOR or not instruction.operands:
            continue
        props = instruction.operands[-1]
        if isinstance(props, pikepdf.Dictionary) and ACTUALTEXT_KEY in props:
            found.append(str(props[ACTUALTEXT_KEY]))
    return found


def extract_pdf_pages(pdf: bytes) -> list[str]:
    pages = []
    try:
        with ExitStack() as stack:
            fitz_doc = stack.enter_context(pymupdf.open(stream=pdf, filetype="pdf"))
            pike_doc = stack.enter_context(pikepdf.open(io.BytesIO(pdf)))
            if fitz_doc.needs_pass:
                raise PdfUnparseableError("password-protected pdf")
            if len(pike_doc.pages) != len(fitz_doc):
                raise PdfUnparseableError("page count mismatch")
            for index, page in enumerate(fitz_doc):
                text = page.get_text(clip=pymupdf.INFINITE_RECT())
                parts = [text]
                for override in _actualtext_strings(pike_doc.pages[index]):
                    if override not in text:
                        parts.append(override)
                pages.append(PAGE_SEPARATOR.join(parts))
    except (
        pymupdf.FileDataError,
        ValueError,
        IndexError,
        TypeError,
        RuntimeError,
        pikepdf.PdfError,
        pikepdf.PasswordError,
    ) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return pages


def extract_pdf_text(pdf: bytes) -> str:
    return PAGE_SEPARATOR.join(extract_pdf_pages(pdf))
