import io

import pikepdf

from app.errors import PdfUnparseableError
from app.ingestion.pdf_cmap_scan import cmap_anomaly
from app.ingestion.pdf_content_scan import content_codes
from app.ingestion.pdf_object_walk import walk_objects
from app.schemas.firewall import FindingCode

MAX_INFO_CHARS = 256
MAX_XMP_BYTES = 4096
ACTIVE_KEYS = ("/JavaScript", "/JS", "/AA")
OPACITY_KEYS = ("/ca", "/CA")


def _transparent(state: pikepdf.Object) -> bool:
    if not isinstance(state, pikepdf.Dictionary):
        return False
    for key in OPACITY_KEYS:
        if key in state and state[key] == 0:
            return True
    return False


def _opacity_codes(obj: pikepdf.Object) -> list[FindingCode]:
    states = []
    if obj.get("/Type") == pikepdf.Name.ExtGState:
        states.append(obj)
    table = obj.get("/ExtGState")
    if isinstance(table, pikepdf.Dictionary):
        states.extend(table.values())
    for state in states:
        if _transparent(state):
            return [FindingCode.PDF_ZERO_OPACITY]
    return []


def _dict_codes(obj: pikepdf.Object) -> list[FindingCode]:
    codes = _opacity_codes(obj)
    if "/ActualText" in obj:
        codes.append(FindingCode.PDF_ACTUALTEXT_OVERRIDE)
    tounicode = obj.get("/ToUnicode")
    if isinstance(tounicode, pikepdf.Stream) and cmap_anomaly(tounicode.read_bytes()):
        codes.append(FindingCode.PDF_TOUNICODE_ANOMALY)
    for key in ACTIVE_KEYS:
        if key in obj:
            codes.append(FindingCode.PDF_ACTIVE_CONTENT)
    return codes


def _stream_codes(obj: pikepdf.Stream) -> list[FindingCode]:
    codes = []
    if obj.get("/Subtype") == pikepdf.Name.Form:
        codes.extend(content_codes(obj, obj.get("/Resources")))
    if (
        obj.get("/Type") == pikepdf.Name.Metadata
        and len(obj.read_bytes()) > MAX_XMP_BYTES
    ):
        codes.append(FindingCode.PDF_METADATA_PAYLOAD)
    return codes


def _info_codes(pdf: pikepdf.Pdf) -> list[FindingCode]:
    info = pdf.trailer.get("/Info")
    if not isinstance(info, pikepdf.Dictionary):
        return []
    for value in info.values():
        if len(str(value)) > MAX_INFO_CHARS:
            return [FindingCode.PDF_METADATA_PAYLOAD]
    return []


def scan_pdf_structure(pdf: bytes) -> list[FindingCode]:
    found: list[FindingCode] = []
    try:
        with pikepdf.open(io.BytesIO(pdf)) as doc:
            for page in doc.pages:
                found.extend(content_codes(page, page.obj.get("/Resources")))
            for obj in walk_objects(doc):
                if isinstance(obj, pikepdf.Dictionary | pikepdf.Stream):
                    found.extend(_dict_codes(obj))
                if isinstance(obj, pikepdf.Stream):
                    found.extend(_stream_codes(obj))
            found.extend(_info_codes(doc))
    except (
        ValueError,
        IndexError,
        TypeError,
        RuntimeError,
        pikepdf.PdfError,
        pikepdf.PasswordError,
    ) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return list(dict.fromkeys(found))
