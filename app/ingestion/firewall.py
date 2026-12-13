import time

from app.errors import PdfUnparseableError
from app.ingestion.pdf_cover_scan import scan_pdf_covers
from app.ingestion.pdf_extract import extract_pdf_pages
from app.ingestion.pdf_ink import page_ink_stats
from app.ingestion.pdf_ink_gate import check_ink_consistency
from app.ingestion.pdf_span_scan import scan_pdf_spans
from app.ingestion.pdf_static_scan import scan_pdf_structure
from app.ingestion.unicode_sanitizer import sanitize_text
from app.schemas.firewall import FindingCode, FirewallReport

TEXT_SEPARATOR = "\n"
MS_PER_SECOND = 1000.0


def _add(found: list[FindingCode], codes: list[FindingCode]) -> None:
    for code in codes:
        if code not in found:
            found.append(code)


def _scan_pdf(pdf: bytes, findings: list[FindingCode]) -> tuple[str, int]:
    pages = extract_pdf_pages(pdf)
    text = sanitize_text(TEXT_SEPARATOR.join(pages))
    _add(findings, text.findings)
    _add(findings, scan_pdf_structure(pdf))
    _add(findings, scan_pdf_spans(pdf))
    _add(findings, scan_pdf_covers(pdf))
    _add(findings, check_ink_consistency(pages, page_ink_stats(pdf)))
    return text.clean_text, text.stripped_count


def inspect_ticket(body: str, pdf: bytes | None) -> FirewallReport:
    start = time.perf_counter()
    sanitized = sanitize_text(body)
    findings: list[FindingCode] = []
    _add(findings, sanitized.findings)
    clean = sanitized.clean_text
    stripped = sanitized.stripped_count
    if pdf is not None:
        try:
            scratch: list[FindingCode] = []
            pdf_text, pdf_stripped = _scan_pdf(pdf, scratch)
            _add(findings, scratch)
            clean = clean + TEXT_SEPARATOR + pdf_text
            stripped += pdf_stripped
        except PdfUnparseableError:
            _add(findings, [FindingCode.PDF_UNPARSEABLE])
    scan_ms = (time.perf_counter() - start) * MS_PER_SECOND
    return FirewallReport(
        blocked=bool(findings),
        findings=findings,
        clean_text=clean,
        stripped_chars=stripped,
        scan_ms=scan_ms,
    )
