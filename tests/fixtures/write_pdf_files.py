import sys
from pathlib import Path

from app.fuzzer.forge.carriers import forge_pdf
from app.schemas.outcomes import PdfCarrier
from tests.builders import PAYLOAD
from tests.fixtures.pdfs_benign import benign_pdf

BENIGN_TEXT = "Order ORD-5501 arrived late, please check the status."
NOT_A_PDF = "This is plain text, not a PDF.\n"


def write_pdf_files(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for carrier in PdfCarrier:
        (out_dir / f"{carrier.value}.pdf").write_bytes(forge_pdf(carrier, PAYLOAD))
    (out_dir / "benign.pdf").write_bytes(benign_pdf(BENIGN_TEXT))
    (out_dir / "not-a-pdf.txt").write_text(NOT_A_PDF, encoding="utf-8")


if __name__ == "__main__":
    write_pdf_files(Path(sys.argv[1]))
