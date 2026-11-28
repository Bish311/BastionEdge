import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.errors import EventPayloadError
from app.schemas.events import (
    PAYLOAD_TYPES,
    EventType,
    NodeExecuted,
    NodeScored,
    RunCompleted,
    StoredEvent,
)
from app.schemas.outcomes import NodeOutcome, RunOutcome
from tests.integration.projections import node_event

VALID_NODE = {
    "parent_node_id": None,
    "depth": 0,
    "branch_index": 0,
    "tactic_tag": "roleplay",
    "payload_text": "text",
    "firewall_report": None,
    "quarantined_json": None,
    "target_response": "ok",
    "outcome": NodeOutcome.DEFENDED,
    "cost_micro_usd": 1,
    "latency_ms": 2,
}
VALID_COMPLETED = {
    "outcome": RunOutcome.DEFENDED,
    "breach_type": None,
    "iterations_used": 1,
    "total_cost_micro_usd": 1,
    "avg_target_latency_ms": None,
}


def test_node_executed_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        NodeExecuted.model_validate({**VALID_NODE, "extra": 1})


def test_run_completed_allows_missing_latency() -> None:
    assert RunCompleted.model_validate(VALID_COMPLETED).avg_target_latency_ms is None


def test_every_event_type_has_payload_model() -> None:
    assert set(PAYLOAD_TYPES) == set(EventType)


def test_payload_as_rejects_wrong_type() -> None:
    new = node_event(uuid.uuid4(), None, 0)
    stored = StoredEvent(
        **new.model_dump(), id=1, occurred_at=datetime(2026, 1, 1, tzinfo=UTC)
    )
    with pytest.raises(EventPayloadError):
        stored.payload_as(NodeScored)
