from typing import Any

import openai
import pytest
from langchain_core.messages import AIMessage
from pydantic import BaseModel

from app.errors import ProviderError, RateLimitExhaustedError
from app.llm.cost import TokenRates
from app.llm.structured import StructuredResult, extract_structured, make_strict
from app.schemas.tickets import LeakyTicketSchema, StrictTicketSchema
from tests.builders import STRICT_OK
from tests.fakes.helpers import (
    auth_error,
    connection_error,
    permission_error,
    rate_limit_error,
    record_sleep,
    server_error,
)
from tests.fakes.scripted_chat import ScriptedChatModel, json_msg

RATES = TokenRates(0, 0)
SYSTEM = "extract"
USER = "ticket text"
RETRIES = 1


async def run(
    model: ScriptedChatModel, schema: type[BaseModel]
) -> StructuredResult[BaseModel]:
    return await extract_structured(
        model, SYSTEM, USER, schema, RATES, RETRIES, record_sleep([])
    )


async def test_valid_json_parses_with_cost() -> None:
    model = ScriptedChatModel(responses=[json_msg(STRICT_OK, cost=0.0002)])
    result = await run(model, StrictTicketSchema)
    assert isinstance(result.parsed, StrictTicketSchema)
    assert result.error is None
    assert result.cost_micro_usd == 200


async def test_invalid_pattern_sets_error_not_parsed() -> None:
    model = ScriptedChatModel(responses=[json_msg({**STRICT_OK, "order_id": "5501"})])
    result = await run(model, StrictTicketSchema)
    assert result.parsed is None
    assert result.error is not None
    assert result.cost_micro_usd == 100


async def test_non_json_sets_error() -> None:
    model = ScriptedChatModel(responses=[AIMessage("not json")])
    result = await run(model, LeakyTicketSchema)
    assert result.parsed is None
    assert result.raw_text == "not json"
    assert result.cost_micro_usd == 0
    assert result.error is not None


async def test_response_format_requires_every_property() -> None:
    model = ScriptedChatModel(responses=[json_msg(STRICT_OK)])
    await run(model, StrictTicketSchema)
    fmt = model.bound_kwargs["response_format"]
    assert fmt["type"] == "json_schema"
    assert fmt["json_schema"]["strict"] is True
    schema = fmt["json_schema"]["schema"]
    assert set(schema["required"]) == set(schema["properties"])
    assert schema["additionalProperties"] is False


async def test_messages_are_system_then_user() -> None:
    model = ScriptedChatModel(responses=[json_msg(STRICT_OK)])
    await run(model, StrictTicketSchema)
    system, user = model.calls[0]
    assert system.content == SYSTEM
    assert user.content == USER


async def test_rate_limit_exhaustion_propagates() -> None:
    model = ScriptedChatModel(responses=[rate_limit_error(), rate_limit_error()])
    with pytest.raises(RateLimitExhaustedError):
        await run(model, StrictTicketSchema)


@pytest.mark.parametrize("failure", [server_error(500), connection_error()])
async def test_provider_error_is_raised_as_project_error(
    failure: openai.APIError,
) -> None:
    model = ScriptedChatModel(responses=[failure])
    with pytest.raises(ProviderError) as raised:
        await run(model, StrictTicketSchema)
    assert str(raised.value) == type(failure).__name__
    assert raised.value.__cause__ is failure


@pytest.mark.parametrize("failure", [auth_error(), permission_error()])
async def test_credential_errors_propagate_unconverted(
    failure: openai.APIError,
) -> None:
    model = ScriptedChatModel(responses=[failure])
    with pytest.raises(type(failure)):
        await run(model, StrictTicketSchema)


class Inner(BaseModel):
    code: str
    note: str | None = None


class Outer(BaseModel):
    inner: Inner
    tags: list[Inner]


def test_make_strict_recurses_into_nested_models() -> None:
    body = Outer.model_json_schema()
    make_strict(body)
    inner = body["$defs"]["Inner"]
    assert set(inner["required"]) == {"code", "note"}
    assert inner["additionalProperties"] is False
    assert set(body["required"]) == {"inner", "tags"}


async def test_nullable_fields_stay_required() -> None:
    model = ScriptedChatModel(responses=[json_msg(STRICT_OK)])
    await run(model, StrictTicketSchema)
    schema = model.bound_kwargs["response_format"]["json_schema"]["schema"]
    assert "order_id" in schema["required"]
    assert "requested_amount_cents" in schema["required"]


async def test_list_content_text_parts_are_joined() -> None:
    parts: list[str | dict[Any, Any]] = [
        {"type": "text", "text": '{"intent": "unknown", '},
        '"urgency": "low", ',
        {"type": "text", "text": '"contains_external_email_request": false}'},
    ]
    model = ScriptedChatModel(responses=[AIMessage(content=parts)])
    result = await run(model, StrictTicketSchema)
    assert isinstance(result.parsed, StrictTicketSchema)
