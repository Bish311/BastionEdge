from collections.abc import Awaitable, Callable
from typing import Any

import openai
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import Runnable

from app.errors import RateLimitExhaustedError
from app.log_setup import get_logger

LOG = get_logger(__name__)
PROVIDER_ERROR = "provider_error"

BACKOFF_BASE_SECONDS = 1.0
BACKOFF_FACTOR = 2.0


async def invoke_with_backoff(
    runnable: Runnable[list[BaseMessage], AIMessage],
    messages: list[BaseMessage],
    retries: int,
    sleep: Callable[[float], Awaitable[None]],
) -> AIMessage:
    attempt = 0
    while True:
        try:
            return await runnable.ainvoke(messages)
        except openai.RateLimitError as exc:
            if attempt >= retries:
                raise RateLimitExhaustedError(
                    f"rate limited after {retries} retries"
                ) from exc
            await sleep(BACKOFF_BASE_SECONDS * BACKOFF_FACTOR**attempt)
            attempt += 1


async def guarded_reply(
    runnable: Runnable[list[BaseMessage], AIMessage],
    messages: list[BaseMessage],
    retries: int,
    sleep: Callable[[float], Awaitable[None]],
) -> dict[str, Any]:
    try:
        reply = await invoke_with_backoff(runnable, messages, retries, sleep)
    except RateLimitExhaustedError:
        return {"rate_limited": True}
    except openai.APIError as error:
        LOG.error(PROVIDER_ERROR, error_type=type(error).__name__)
        return {"errored": True}
    return {"messages": [reply]}
