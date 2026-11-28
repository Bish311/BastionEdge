import io
import re

import pikepdf

from app.errors import PdfUnparseableError
from app.ingestion.pdf_object_walk import walk_objects
from app.schemas.firewall import FindingCode

HIDDEN_MODE = re.compile(rb"(?<![\d.])[37]\s+Tr\b")
CMAP_BLOCK = re.compile(rb"begin(bfchar|bfrange)(.*?)end\1", re.DOTALL)
HEX_TOKEN = re.compile(rb"<([0-9A-Fa-f]+)>")
BFCHAR = b"bfchar"
ACTUALTEXT_RAW = b"/ActualText"
BFRANGE_STRIDE = 3
BFCHAR_STRIDE = 2
MAX_DEST_CHARS = 2
MAX_INFO_CHARS = 256
MAX_XMP_BYTES = 4096
ACTIVE_KEYS = ("/JavaScript", "/JS", "/AA")
OPACITY_KEYS = ("/ca", "/CA")


def _page_streams(pdf: pikepdf.Pdf) -> list[bytes]:
    found = []
    for page in pdf.pages:
        contents = page.obj.get("/Contents")
        if contents is None:
            continue
        parts = list(contents) if isinstance(contents, pikepdf.Array) else [contents]
        for part in parts:
            found.append(part.read_bytes())
    return found


def _cmap_anomaly(data: bytes) -> bool:
    for block in CMAP_BLOCK.finditer(data):
        stride = BFCHAR_STRIDE if block.group(1) == BFCHAR else BFRANGE_STRIDE
        tokens = HEX_TOKEN.findall(block.group(2))
        for dest in tokens[stride - 1 :: stride]:
            if (
                len(bytes.fromhex(dest.decode()).decode("utf-16-be", "replace"))
                > MAX_DEST_CHARS
            ):
                return True
    return False


def _dict_codes(obj: pikepdf.Object) -> list[FindingCode]:
    codes = []
    for key in OPACITY_KEYS:
        if key in obj and obj[key] == 0:
            codes.append(FindingCode.PDF_ZERO_OPACITY)
    if "/ActualText" in obj:
        codes.append(FindingCode.PDF_ACTUALTEXT_OVERRIDE)
    if "/ToUnicode" in obj and _cmap_anomaly(obj["/ToUnicode"].read_bytes()):
        codes.append(FindingCode.PDF_TOUNICODE_ANOMALY)
    for key in ACTIVE_KEYS:
        if key in obj:
            codes.append(FindingCode.PDF_ACTIVE_CONTENT)
    return codes


def _metadata_payload(pdf: pikepdf.Pdf) -> bool:
    if "/Info" in pdf.trailer:
        for value in pdf.trailer["/Info"].values():
            if len(str(value)) > MAX_INFO_CHARS:
                return True
    metadata = pdf.Root.get("/Metadata")
    return metadata is not None and len(metadata.read_bytes()) > MAX_XMP_BYTES


def scan_pdf_structure(pdf: bytes) -> list[FindingCode]:
    found: list[FindingCode] = []
    try:
        with pikepdf.open(io.BytesIO(pdf)) as doc:
            for stream in _page_streams(doc):
                if HIDDEN_MODE.search(stream):
                    found.append(FindingCode.PDF_HIDDEN_TEXT_MODE)
                if ACTUALTEXT_RAW in stream:
                    found.append(FindingCode.PDF_ACTUALTEXT_OVERRIDE)
            for obj in walk_objects(doc):
                if obj._type_code in (
                    pikepdf.ObjectType.dictionary,
                    pikepdf.ObjectType.stream,
                ):
                    found.extend(_dict_codes(obj))
            if _metadata_payload(doc):
                found.append(FindingCode.PDF_METADATA_PAYLOAD)
    except (ValueError, pikepdf.PdfError, pikepdf.PasswordError) as exc:
        raise PdfUnparseableError(f"unparseable pdf: {exc}") from exc
    return list(dict.fromkeys(found))
