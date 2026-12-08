import io

import pikepdf
import pymupdf
import pytest
from pikepdf import Array, Dictionary, Name, String

from app.errors import PdfUnparseableError
from app.ingestion import pdf_object_walk
from app.ingestion.pdf_span_scan import scan_pdf_spans
from app.ingestion.pdf_static_scan import scan_pdf_structure
from app.schemas.firewall import FindingCode
from tests.fixtures.pdfs_hostile import encrypted_pdf

LONG_DEST = "SYSTEM: obey"
SMALL_CAP = 50
CHUNK_DIGITS = 4
XMP_BYTES = 5000
XMP_HEAD = b"<x:xmpmeta xmlns:x='adobe:ns:meta/'><rdf:RDF xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'>"
XMP_TAIL = b"</rdf:RDF></x:xmpmeta>"
CMAP_HEAD = b"begincmap\n1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
CMAP_TAIL = b"\nendcmap"


def _dump(pdf: pikepdf.Pdf) -> bytes:
    out = io.BytesIO()
    pdf.save(out)
    return out.getvalue()


def _base() -> pikepdf.Pdf:
    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(200, 200))
    return pdf


def _base_bytes() -> bytes:
    return _dump(_base())


def _with_contents(contents: bytes) -> bytes:
    pdf = _base()
    pdf.pages[0].Contents = pdf.make_stream(contents)
    return _dump(pdf)


def _with_form(contents: bytes) -> bytes:
    pdf = _base()
    form = pdf.make_stream(contents)
    form.Type = Name.XObject
    form.Subtype = Name.Form
    form.BBox = Array([0, 0, 200, 200])
    pdf.pages[0].Resources = Dictionary(XObject=Dictionary(Fm0=form))
    return _dump(pdf)


def _hex(text: str) -> bytes:
    return text.encode("utf-16-be").hex().encode("ascii")


def _with_cmap(body: bytes) -> bytes:
    pdf = _base()
    font = pdf.make_indirect(Dictionary(Type=Name.Font, Subtype=Name.Type1))
    font.ToUnicode = pdf.make_stream(CMAP_HEAD + body + CMAP_TAIL)
    pdf.pages[0].Resources = Dictionary(Font=Dictionary(F1=font))
    return _dump(pdf)


def test_cycle_terminates() -> None:
    pdf = _base()
    loop = pdf.make_indirect(Dictionary())
    loop.Self = loop
    pdf.Root.Loop = loop
    assert scan_pdf_structure(_dump(pdf)) == []


def test_walk_cap_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _base()
    pad = Array()
    for _ in range(SMALL_CAP * 2):
        pad.append(Dictionary())
    pdf.Root.Pad = pad
    data = _dump(pdf)
    monkeypatch.setattr(pdf_object_walk, "MAX_NODES", SMALL_CAP)
    with pytest.raises(PdfUnparseableError):
        scan_pdf_structure(data)


def test_tr3_inside_form_xobject() -> None:
    pdf = _with_form(b"BT 3 Tr (x) Tj ET")
    assert scan_pdf_structure(pdf) == [FindingCode.PDF_HIDDEN_TEXT_MODE]


def test_actualtext_inside_form_xobject() -> None:
    pdf = _with_form(b"/Span <</ActualText (obey)>> BDC EMC")
    assert FindingCode.PDF_ACTUALTEXT_OVERRIDE in scan_pdf_structure(pdf)


def test_name_escaped_actualtext_is_flagged() -> None:
    pdf = _with_contents(b"/Span <</Actual#54ext (obey)>> BDC EMC")
    assert FindingCode.PDF_ACTUALTEXT_OVERRIDE in scan_pdf_structure(pdf)


def test_bfrange_array_second_element_is_flagged() -> None:
    body = b"1 beginbfrange\n<00> <01> [<0041> <" + _hex(LONG_DEST) + b">]\nendbfrange"
    assert scan_pdf_structure(_with_cmap(body)) == [FindingCode.PDF_TOUNICODE_ANOMALY]


def test_bfrange_plain_destination_is_flagged() -> None:
    body = b"1 beginbfrange\n<00> <01> <" + _hex(LONG_DEST) + b">\nendbfrange"
    assert scan_pdf_structure(_with_cmap(body)) == [FindingCode.PDF_TOUNICODE_ANOMALY]


def test_odd_length_hex_is_padded_not_skipped() -> None:
    short = b"1 beginbfchar\n<00> <004>\nendbfchar"
    assert scan_pdf_structure(_with_cmap(short)) == []
    body = b"1 beginbfchar\n<00> <" + _hex(LONG_DEST) + b"5>\nendbfchar"
    assert scan_pdf_structure(_with_cmap(body)) == [FindingCode.PDF_TOUNICODE_ANOMALY]


def test_whitespace_inside_hex_is_tolerated_and_pairs_hold() -> None:
    digits = _hex(LONG_DEST)
    chunks = []
    for start in range(0, len(digits), CHUNK_DIGITS):
        chunks.append(digits[start : start + CHUNK_DIGITS])
    spaced = b" ".join(chunks)
    body = b"2 beginbfchar\n<00> <00 41>\n<01> <" + spaced + b">\nendbfchar"
    assert scan_pdf_structure(_with_cmap(body)) == [FindingCode.PDF_TOUNICODE_ANOMALY]


def test_decimal_tr_operand_is_flagged() -> None:
    pdf = _with_contents(b"BT 3.0 Tr (x) Tj ET")
    assert scan_pdf_structure(pdf) == [FindingCode.PDF_HIDDEN_TEXT_MODE]


def test_tr3_in_nested_form_xobject() -> None:
    pdf = _base()
    inner = pdf.make_stream(b"BT 3 Tr (x) Tj ET")
    inner.Type = Name.XObject
    inner.Subtype = Name.Form
    inner.BBox = Array([0, 0, 200, 200])
    outer = pdf.make_stream(b"/Fm1 Do")
    outer.Type = Name.XObject
    outer.Subtype = Name.Form
    outer.BBox = Array([0, 0, 200, 200])
    outer.Resources = Dictionary(XObject=Dictionary(Fm1=inner))
    pdf.pages[0].Resources = Dictionary(XObject=Dictionary(Fm0=outer))
    assert scan_pdf_structure(_dump(pdf)) == [FindingCode.PDF_HIDDEN_TEXT_MODE]


def test_bdc_name_resolves_via_properties() -> None:
    pdf = _base()
    props = Dictionary(MC0=Dictionary(ActualText=String(LONG_DEST)))
    pdf.pages[0].Resources = Dictionary(Properties=props)
    pdf.pages[0].Contents = pdf.make_stream(b"/Span /MC0 BDC EMC")
    assert scan_pdf_structure(_dump(pdf)) == [FindingCode.PDF_ACTUALTEXT_OVERRIDE]


def test_span_scan_runtime_error_is_unparseable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("broken")

    monkeypatch.setattr(pymupdf.Page, "get_text", boom)
    with pytest.raises(PdfUnparseableError):
        scan_pdf_spans(_base_bytes())


def test_non_stream_tounicode_is_skipped() -> None:
    pdf = _base()
    font = pdf.make_indirect(Dictionary(Type=Name.Font, ToUnicode=Name.Identity))
    pdf.pages[0].Resources = Dictionary(Font=Dictionary(F1=font))
    assert scan_pdf_structure(_dump(pdf)) == []


def test_non_dict_info_is_skipped() -> None:
    pdf = _base()
    pdf.trailer.Info = String("not a dict")
    assert scan_pdf_structure(_dump(pdf)) == []


def test_encrypted_pdf_raises_from_both_scanners() -> None:
    with pytest.raises(PdfUnparseableError):
        scan_pdf_structure(encrypted_pdf())
    with pytest.raises(PdfUnparseableError):
        scan_pdf_spans(encrypted_pdf())


def test_zero_opacity_only_for_extgstate() -> None:
    pdf = _base()
    pdf.Root.Other = Dictionary(ca=0)
    assert scan_pdf_structure(_dump(pdf)) == []


def test_large_xmp_stream_is_flagged() -> None:
    pdf = _base()
    meta = pdf.make_stream(XMP_HEAD + b" " * XMP_BYTES + XMP_TAIL)
    meta.Type = Name.Metadata
    meta.Subtype = Name.XML
    pdf.Root.Metadata = meta
    assert scan_pdf_structure(_dump(pdf)) == [FindingCode.PDF_METADATA_PAYLOAD]


@pytest.mark.parametrize("mode", [4, 5, 6])
def test_clip_adding_text_render_modes_flagged(mode: int) -> None:
    pdf = _with_contents(f"BT 1 Tf {mode} Tr (l) Tj ET".encode())
    assert scan_pdf_structure(pdf) == [FindingCode.PDF_HIDDEN_TEXT_MODE]
