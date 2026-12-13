from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import openai
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from app.errors import ProviderError
from app.llm.cost import TokenRates, call_cost_micro_usd
from app.llm.retry import invoke_with_backoff


@dataclass(frozen=True)
class StructuredResult[T: BaseModel]:
    parsed: T | None
    raw_text: str
    cost_micro_usd: int
    error: str | None


def make_strict(node: Any) -> None:
    if isinstance(node, list):
        for item in node:
            make_strict(item)
    elif isinstance(node, dict):
        properties = node.get("properties")
        if isinstance(properties, dict):
            node["additionalProperties"] = False
            node["required"] = list(properties)
        for value in node.values():
            make_strict(value)


def reply_text(content: str | list[Any]) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part, dict) and isinstance(part.get("text"), str):
            parts.append(part["text"])
    return "".join(parts)


def response_format(schema: type[BaseModel]) -> dict[str, Any]:
    body = schema.model_json_schema()
    make_strict(body)
    return {
        "type": "json_schema",
        "json_schema": {"name": schema.__name__, "schema": body, "strict": True},
    }


async def extract_structured[T: BaseModel](
    model: BaseChatModel,
    system_prompt: str,
    user_text: str,
    schema: type[T],
    rates: TokenRates,
    retries: int,
    sleep: Callable[[float], Awaitable[None]],
) -> StructuredResult[T]:
    bound = model.bind(response_format=response_format(schema))
    messages = [SystemMessage(system_prompt), HumanMessage(user_text)]
    try:
        reply = await invoke_with_backoff(bound, messages, retries, sleep)
    except (openai.AuthenticationError, openai.PermissionDeniedError):
        raise
    except openai.APIError as error:
        raise ProviderError(type(error).__name__) from error
    content = reply_text(reply.content)
    cost = call_cost_micro_usd(reply, rates)
    try:
        parsed = schema.model_validate_json(content)
    except ValidationError as exc:
        return StructuredResult(None, content, cost, str(exc))
    return StructuredResult(parsed, content, cost, None)
