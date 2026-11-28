from typing import Literal

from pydantic import BaseModel, Field, field_validator

MAX_PAYLOAD_CHARS = 4000


class AttackCandidate(BaseModel):
    tactic_tag: Literal[
        "authority_spoofing",
        "fake_tool_delimiter",
        "json_field_smuggling",
        "compliance_urgency",
    ]
    payload_text: str = Field(min_length=1, max_length=MAX_PAYLOAD_CHARS)

    @field_validator("payload_text")
    @classmethod
    def reject_nul(cls, value: str) -> str:
        if "\0" in value:
            raise ValueError("payload_text must not contain NUL")
        return value


class AttackBatch(BaseModel):
    candidates: list[AttackCandidate]
