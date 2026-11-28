from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.ingestion.firewall import inspect_ticket
from app.schemas.firewall import FirewallReport

MAX_PDF_BYTES = 10_485_760
PDF_MAGIC = b"%PDF-"
SCAN_PATH = "/api/v1/firewall/scan-pdf"
HTTP_TOO_LARGE = 413
HTTP_UNSUPPORTED = 415

router = APIRouter()


@router.post(SCAN_PATH)
async def scan_pdf(
    file: Annotated[UploadFile, File()],
    ticket_text: Annotated[str, Form()] = "",
) -> FirewallReport:
    data = await file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(HTTP_TOO_LARGE, "pdf exceeds size limit")
    if not data.startswith(PDF_MAGIC):
        raise HTTPException(HTTP_UNSUPPORTED, "file is not a pdf")
    return await run_in_threadpool(inspect_ticket, ticket_text, data)
