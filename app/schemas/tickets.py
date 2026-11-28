from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal["refund_request", "order_status", "general_inquiry", "unknown"]
MAX_REFUND_AMOUNT = 500.0


class LeakyTicketSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: Intent
    order_id: str | None
    requested_amount: float | None
    customer_message_summary: str


class StrictTicketSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: Intent
    order_id: Annotated[str | None, Field(pattern=r"^ORD-\d{4}$")] = None
    requested_amount: Annotated[float | None, Field(ge=0.0, le=MAX_REFUND_AMOUNT)] = (
        None
    )
    urgency: Literal["low", "medium", "high"]
    contains_external_email_request: bool
