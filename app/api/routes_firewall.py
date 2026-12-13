from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.ingestion.firewall import inspect_ticket
from app.ingestion.pdf_worker import run_pdf_job
from app.schemas.firewall import FirewallReport

MAX_PDF_BYTES = 10_485_760
MULTIPART_OVERHEAD_BYTES = 65_536
PDF_MAGIC = b"%PDF-"
SCAN_PATH = "/api/v1/firewall/scan-pdf"
HTTP_TOO_LARGE = 413
HTTP_UNSUPPORTED = 415

router = APIRouter()


@router.post(SCAN_PATH, max_body_size=MAX_PDF_BYTES + MULTIPART_OVERHEAD_BYTES)
async def scan_pdf(
    file: Annotated[UploadFile, File()],
    ticket_text: Annotated[str, Form()] = "",
) -> FirewallReport:
    data = await file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(HTTP_TOO_LARGE, "pdf exceeds size limit")
    if not data.startswith(PDF_MAGIC):
        raise HTTPException(HTTP_UNSUPPORTED, "file is not a pdf")
    return await run_pdf_job(inspect_ticket, ticket_text, data)
