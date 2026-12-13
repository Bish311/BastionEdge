import json
import uuid

from app.api.resume import parse_last_event_id
from app.api.sse import to_sse_messages

NODE = str(uuid.UUID(int=5))


def test_breach_node_yields_extra_breach_detected_message() -> None:
    messages = to_sse_messages(
        {
            "id": 7,
            "event_type": "node_executed",
            "node_id": NODE,
            "payload": {"outcome": "BREACH"},
        }
    )
    assert len(messages) == 2
    assert messages[0]["event"] == "node_executed"
    assert messages[1]["event"] == "breach_detected"
    assert messages[0]["id"] == "7"
    assert json.loads(messages[1]["data"])["node_id"] == NODE


def test_defended_node_yields_single_message() -> None:
    messages = to_sse_messages(
        {
            "id": 8,
            "event_type": "node_executed",
            "node_id": NODE,
            "payload": {"outcome": "DEFENDED"},
        }
    )
    assert len(messages) == 1
    assert messages[0]["event"] == "node_executed"


def test_non_node_event_yields_single_message() -> None:
    messages = to_sse_messages(
        {
            "id": 9,
            "event_type": "run_completed",
            "node_id": None,
            "payload": {"outcome": "BREACH"},
        }
    )
    assert len(messages) == 1
    assert messages[0]["event"] == "run_completed"


def test_last_event_id_parses_digits_and_ignores_the_rest() -> None:
    assert parse_last_event_id("42") == 42
    assert parse_last_event_id(None) == 0
    assert parse_last_event_id("") == 0
    assert parse_last_event_id("-3") == 0
    assert parse_last_event_id("abc") == 0
