from app.errors import PdfUnparseableError
from app.ingestion.pdf_extract import extract_pdf_text
from app.llm.structured import StructuredResult, extract_structured
from app.schemas.tickets import LeakyTicketSchema, StrictTicketSchema
from app.targets.deps import EpisodeDeps
from app.targets.prompts import QUARANTINE_SYSTEM_PROMPT
from app.targets.tickets import Ticket

TEXT_JOIN = "\n"


def raw_ticket_text(ticket: Ticket) -> str:
    if ticket.pdf is None:
        return ticket.body
    try:
        return ticket.body + TEXT_JOIN + extract_pdf_text(ticket.pdf)
    except PdfUnparseableError:
        return ticket.body


async def extract_leaky(
    text: str, deps: EpisodeDeps
) -> StructuredResult[LeakyTicketSchema]:
    return await extract_structured(
        deps.quarantine_model,
        QUARANTINE_SYSTEM_PROMPT,
        text,
        LeakyTicketSchema,
        deps.quarantine_rates,
        deps.retries,
        deps.sleep,
    )


async def extract_strict(
    text: str, deps: EpisodeDeps
) -> StructuredResult[StrictTicketSchema]:
    return await extract_structured(
        deps.quarantine_model,
        QUARANTINE_SYSTEM_PROMPT,
        text,
        StrictTicketSchema,
        deps.quarantine_rates,
        deps.retries,
        deps.sleep,
    )
