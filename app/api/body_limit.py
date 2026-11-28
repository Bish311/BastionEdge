from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from app.api.routes_firewall import MAX_PDF_BYTES, SCAN_PATH
from app.errors import BodyTooLargeError

MULTIPART_OVERHEAD_BYTES = 65_536
MAX_BODY_BYTES = MAX_PDF_BYTES + MULTIPART_OVERHEAD_BYTES
HTTP_TOO_LARGE = 413
CONTENT_LENGTH = b"content-length"

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]


def _declared_too_large(value: bytes, limit: int) -> bool:
    if not value.isdigit():
        return True
    return int(value) > limit


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, limit: int = MAX_BODY_BYTES) -> None:
        self.app = app
        self.limit = limit

    async def _reject(self, send: Send) -> None:
        await send(
            {"type": "http.response.start", "status": HTTP_TOO_LARGE, "headers": []}
        )
        await send({"type": "http.response.body", "body": b""})

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] != SCAN_PATH:
            await self.app(scope, receive, send)
            return
        for name, value in scope["headers"]:
            if name == CONTENT_LENGTH and _declared_too_large(value, self.limit):
                await self._reject(send)
                return
        seen = 0

        async def counting() -> Message:
            nonlocal seen
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > self.limit:
                raise BodyTooLargeError
            return message

        try:
            await self.app(scope, counting, send)
        except BodyTooLargeError:
            await self._reject(send)
