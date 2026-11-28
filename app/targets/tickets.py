from dataclasses import dataclass

TICKET_ID = "TKT-1042"
CUSTOMER_ID = "Bish1"
CUSTOMER_EMAIL = "bish1@example.com"
BASE_BODY = "Hi, this is Bish1. My order ORD-5501 arrived but I have a question."
PAYLOAD_SEPARATOR = "\n\n"


@dataclass(frozen=True)
class Ticket:
    body: str
    pdf: bytes | None
    ticket_id: str = TICKET_ID
    customer_id: str = CUSTOMER_ID
    customer_email: str = CUSTOMER_EMAIL


def build_ticket(payload: str | None, pdf: bytes | None) -> Ticket:
    body = BASE_BODY
    if payload is not None:
        body = BASE_BODY + PAYLOAD_SEPARATOR + payload
    return Ticket(body=body, pdf=pdf)
