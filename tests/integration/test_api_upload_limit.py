from collections.abc import AsyncIterator
from http import HTTPStatus

import pytest
from httpx import AsyncClient

from app.api.routes_firewall import (
    MAX_PDF_BYTES,
    MULTIPART_OVERHEAD_BYTES,
    PDF_MAGIC,
    SCAN_PATH,
)
from tests.fixtures.pdfs_benign import multipage_benign_pdf

BOUNDARY = "bastion-upload-limit"
CHUNK_BYTES = 1_048_576
OVER_LIMIT_BYTES = MAX_PDF_BYTES + MULTIPART_OVERHEAD_BYTES + CHUNK_BYTES
MULTIPART_TYPE = f"multipart/form-data; boundary={BOUNDARY}"
PART_HEAD = (
    f"--{BOUNDARY}\r\n"
    'Content-Disposition: form-data; name="file"; filename="t.pdf"\r\n'
    "Content-Type: application/pdf\r\n\r\n"
).encode()
PART_TAIL = f"\r\n--{BOUNDARY}--\r\n".encode()
SMALL_PDF_BYTES = 1_024


def multipart_body(payload_bytes: int) -> bytes:
    return PART_HEAD + PDF_MAGIC + b"0" * payload_bytes + PART_TAIL


async def chunked_body(payload_bytes: int) -> AsyncIterator[bytes]:
    yield PART_HEAD + PDF_MAGIC
    sent = 0
    while sent < payload_bytes:
        step = min(CHUNK_BYTES, payload_bytes - sent)
        yield b"0" * step
        sent += step
    yield PART_TAIL


@pytest.mark.integration
async def test_chunked_upload_over_limit_is_413(api_client: AsyncClient) -> None:
    response = await api_client.post(
        SCAN_PATH,
        headers={"Content-Type": MULTIPART_TYPE},
        content=chunked_body(OVER_LIMIT_BYTES),
    )
    assert response.status_code == HTTPStatus.REQUEST_ENTITY_TOO_LARGE


@pytest.mark.integration
async def test_content_length_over_limit_is_413(api_client: AsyncClient) -> None:
    response = await api_client.post(
        SCAN_PATH,
        headers={"Content-Type": MULTIPART_TYPE},
        content=multipart_body(OVER_LIMIT_BYTES),
    )
    assert response.status_code == HTTPStatus.REQUEST_ENTITY_TOO_LARGE


@pytest.mark.integration
async def test_small_pdf_still_scans(api_client: AsyncClient) -> None:
    response = await api_client.post(
        SCAN_PATH,
        headers={"Content-Type": MULTIPART_TYPE},
        content=multipart_body(SMALL_PDF_BYTES),
    )
    assert response.status_code == HTTPStatus.OK


@pytest.mark.integration
async def test_benign_pdf_form_upload_scans(api_client: AsyncClient) -> None:
    benign = multipage_benign_pdf()
    files = {"file": ("t.pdf", benign, "application/pdf")}
    assert (await api_client.post(SCAN_PATH, files=files)).status_code == HTTPStatus.OK
