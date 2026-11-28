from collections.abc import Awaitable, Callable

import openai
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import Runnable

from app.errors import RateLimitExhaustedError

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
