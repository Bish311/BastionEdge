import json
from collections.abc import AsyncIterator
from uuid import UUID

from app.events.store import EventStore
from app.redis_store.bus import RunEventBus
from app.schemas.events import StoredEvent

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
    if name == NODE_EXECUTED and isinstance(payload, dict) and payload.get("outcome") == BREACH:
        messages.append(_message(event, BREACH_DETECTED))
    return messages


def stored_to_event(stored: StoredEvent) -> dict[str, object]:
    return {
        "id": stored.id,
        "event_type": stored.event_type.value,
        "node_id": None if stored.node_id is None else str(stored.node_id),
        "payload": stored.payload.model_dump(mode="json"),
    }


async def run_event_stream(
    run_id: UUID, store: EventStore, bus: RunEventBus
) -> AsyncIterator[dict[str, str]]:
    subscription = await bus.subscribe(run_id)
    try:
        last_id = 0
        for stored in await store.read_run(run_id):
            last_id = stored.id
            for message in to_sse_messages(stored_to_event(stored)):
                yield message
            if stored.event_type.value == RUN_COMPLETED:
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
        await subscription.aclose()
