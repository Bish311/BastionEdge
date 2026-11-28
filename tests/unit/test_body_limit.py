from collections.abc import MutableMapping
from typing import Any

from app.api.body_limit import BodyLimitMiddleware

Scope = MutableMapping[str, Any]
SCAN_PATH = "/api/v1/firewall/scan-pdf"
LIMIT = 100
HTTP_TOO_LARGE = 413
HTTP_OK = 200
CHUNK = b"x" * 60


class Probe:
    def __init__(self) -> None:
        self.called = False
        self.consumed = 0

    async def __call__(self, scope: Scope, receive: Any, send: Any) -> None:
        self.called = True
        more = True
        while more:
            message = await receive()
            self.consumed += len(message.get("body", b""))
            more = message.get("more_body", False)
        await send({"type": "http.response.start", "status": HTTP_OK, "headers": []})
        await send({"type": "http.response.body", "body": b""})


async def drive(
    app: BodyLimitMiddleware,
    path: str,
    headers: list[tuple[bytes, bytes]],
    chunks: list[bytes],
) -> list[int]:
    queue = list(chunks)
    statuses: list[int] = []

    async def receive() -> Scope:
        body = queue.pop(0)
        return {"type": "http.request", "body": body, "more_body": bool(queue)}

    async def send(message: Scope) -> None:
        if message["type"] == "http.response.start":
            statuses.append(message["status"])

    scope = {"type": "http", "method": "POST", "path": path, "headers": headers}
    await app(scope, receive, send)
    return statuses


async def test_oversized_content_length_rejected_without_handler() -> None:
    probe = Probe()
    app = BodyLimitMiddleware(probe, LIMIT)
    headers = [(b"content-length", str(LIMIT + 1).encode())]
    statuses = await drive(app, SCAN_PATH, headers, [CHUNK])
    assert statuses == [HTTP_TOO_LARGE]
    assert not probe.called


async def test_streamed_over_limit_body_rejected() -> None:
    probe = Probe()
    app = BodyLimitMiddleware(probe, LIMIT)
    statuses = await drive(app, SCAN_PATH, [], [CHUNK, CHUNK, CHUNK])
    assert statuses == [HTTP_TOO_LARGE]
    assert probe.consumed <= LIMIT


async def test_within_limit_and_other_paths_pass() -> None:
    probe = Probe()
    app = BodyLimitMiddleware(probe, LIMIT)
    assert await drive(app, SCAN_PATH, [], [CHUNK]) == [HTTP_OK]
    other = Probe()
    app = BodyLimitMiddleware(other, LIMIT)
    assert await drive(app, "/health", [], [CHUNK, CHUNK, CHUNK]) == [HTTP_OK]


async def test_malformed_content_length_rejected_without_handler() -> None:
    probe = Probe()
    app = BodyLimitMiddleware(probe, LIMIT)
    headers = [(b"content-length", b"12abc")]
    statuses = await drive(app, SCAN_PATH, headers, [CHUNK])
    assert statuses == [HTTP_TOO_LARGE]
    assert not probe.called
