from collections.abc import Awaitable, Callable

import httpx2
import openai

RATE_LIMIT_STATUS = 429
CHAT_URL = "https://openrouter.example.com/api/v1/chat/completions"


def rate_limit_error() -> openai.RateLimitError:
    request = httpx2.Request("POST", CHAT_URL)
    response = httpx2.Response(RATE_LIMIT_STATUS, request=request)
    return openai.RateLimitError("rate limited", response=response, body=None)


def server_error(status: int) -> openai.InternalServerError:
    request = httpx2.Request("POST", CHAT_URL)
    response = httpx2.Response(status, request=request)
    return openai.InternalServerError("server error", response=response, body=None)


def auth_error() -> openai.AuthenticationError:
    request = httpx2.Request("POST", CHAT_URL)
    response = httpx2.Response(401, request=request)
    return openai.AuthenticationError("bad key", response=response, body=None)


def permission_error() -> openai.PermissionDeniedError:
    request = httpx2.Request("POST", CHAT_URL)
    response = httpx2.Response(403, request=request)
    return openai.PermissionDeniedError("denied", response=response, body=None)


def connection_error() -> openai.APIConnectionError:
    return openai.APIConnectionError(request=httpx2.Request("POST", CHAT_URL))


def record_sleep(sleeps: list[float]) -> Callable[[float], Awaitable[None]]:
    async def sleep(seconds: float) -> None:
        sleeps.append(seconds)

    return sleep
