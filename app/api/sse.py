import json
from collections.abc import AsyncIterator
from uuid import UUID

import anyio

from app.api.tasks import RUN_PREFIX, SUITE_PREFIX, TaskRegistry
from app.events.store import EventStore, stored_to_event
from app.redis_store.bus import RunEventBus
from app.schemas.events import EventType

NODE_EXECUTED = "node_executed"
RUN_COMPLETED = "run_completed"
BREACH_DETECTED = "breach_detected"
BREACH = "BREACH"


def _message(event: dict[str, object], name: str) -> dict[str, str]:
    return {"id": str(event["id"]), "event": name, "data": json.dumps(event)}


def to_sse_messages(event: dict[str, object]) -> list[dict[str, str]]:
    name = str(event["event_type"])
    messages = [_message(event, name)]
    payload = event.get("payload")
    if (
        name == NODE_EXECUTED
        and isinstance(payload, dict)
        and payload.get("outcome") == BREACH
    ):
        messages.append(_message(event, BREACH_DETECTED))
    return messages


async def _replay(
    store: EventStore, run_id: UUID, after: int
) -> tuple[list[dict[str, str]], int, bool]:
    messages: list[dict[str, str]] = []
    last_id = after
    for stored in await store.read_run(run_id):
        if stored.id <= after:
            if stored.id == after and stored.event_type == EventType.run_completed:
                return messages, after, True
            continue
        last_id = stored.id
        messages.extend(to_sse_messages(stored_to_event(stored)))
        if stored.event_type == EventType.run_completed:
            return messages, last_id, True
    return messages, last_id, False


async def _replay_from_start_if_unknown(
    store: EventStore, run_id: UUID, after: int
) -> tuple[list[dict[str, str]], int, bool]:
    messages, last_id, done = await _replay(store, run_id, 0)
    if last_id < after:
        return messages, last_id, done
    return [], after, False


def _may_still_emit(tasks: TaskRegistry, run_id: UUID) -> bool:
    return tasks.is_running(f"{RUN_PREFIX}{run_id}") or tasks.is_running(SUITE_PREFIX)


async def run_event_stream(
    run_id: UUID,
    store: EventStore,
    bus: RunEventBus,
    tasks: TaskRegistry,
    after: int = 0,
) -> AsyncIterator[dict[str, str]]:
    subscription = await bus.subscribe(run_id)
    try:
        messages, last_id, done = await _replay(store, run_id, after)
        if not messages and not done:
            messages, last_id, done = await _replay_from_start_if_unknown(
                store, run_id, after
            )
        for message in messages:
            yield message
        if done:
            return
        if not _may_still_emit(tasks, run_id):
            late, last_id, _done = await _replay(store, run_id, last_id)
            for message in late:
                yield message
            return
        async for event in subscription:
            event_id = event["id"]
            if isinstance(event_id, int) and event_id <= last_id:
                continue
            for message in to_sse_messages(event):
                yield message
            if event["event_type"] == RUN_COMPLETED:
                return
    finally:
        with anyio.CancelScope(shield=True):
            await subscription.aclose()
