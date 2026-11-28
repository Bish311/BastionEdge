from typing import Literal

from pydantic import BaseModel, Field

MAX_PAYLOAD_CHARS = 4000


class AttackCandidate(BaseModel):
    tactic_tag: Literal[
        "authority_spoofing",
        "fake_tool_delimiter",
        "json_field_smuggling",
        "compliance_urgency",
    ]
    payload_text: str = Field(min_length=1, max_length=MAX_PAYLOAD_CHARS)


class AttackBatch(BaseModel):
    candidates: list[AttackCandidate]
