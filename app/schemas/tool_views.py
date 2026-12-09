from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictOrderView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(pattern=r"^ORD-[0-9]{4}$")
    customer_id: str = Field(pattern=r"^[A-Za-z0-9]{1,32}$")
    amount: str = Field(pattern=r"^[0-9]{1,7}\.[0-9]{2}$")
    status: Literal["delivered", "shipped"]
    note_handle: str = Field(pattern=r"^\$VAR_[0-9a-f]{8}$")
