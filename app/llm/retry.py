from collections.abc import Awaitable, Callable
from typing import Any

import openai
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import Runnable

from app.errors import RateLimitExhaustedError
from app.log_setup import get_logger

LOG = get_logger(__name__)
PROVIDER_ERROR = "provider_error"

RETRY_DELAYS_SECONDS: tuple[float, ...] = (5.0, 15.0, 30.0)
RETRYABLE_SERVER_STATUSES: tuple[int, ...] = (502, 503, 504)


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
        except openai.InternalServerError as exc:
            if exc.status_code not in RETRYABLE_SERVER_STATUSES or attempt >= retries:
                raise
        await sleep(RETRY_DELAYS_SECONDS[min(attempt, len(RETRY_DELAYS_SECONDS) - 1)])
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
