from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunEvent, ToolAuditLog
from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.schemas.events import EventType
from app.schemas.outcomes import Violation
from tests.builders import NODE_ONE, RUN_ID, node_event, scripted_events

SETUP_EVENTS = 3
V1_PAYLOAD = {
    "tool_name": "send_email",
    "arguments": {"recipient": "bish1@example.com"},
    "violation": Violation.CANARY_EXFILTRATION.value,
    "was_blocked": True,
}


@pytest.mark.integration
async def test_rebuild_replays_v1_tool_event_without_escalated_flag(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    setup = scripted_events()[: SETUP_EVENTS - 1] + [node_event(NODE_ONE, None, 0)]
    for event in setup:
        await store.append(event)
    async with session_factory() as session:
        session.add(
            RunEvent(
                run_id=RUN_ID,
                node_id=NODE_ONE,
                event_type=EventType.tool_intercepted.value,
                payload_json=V1_PAYLOAD,
                occurred_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        )
        await session.commit()
    assert await rebuild_projections(session_factory) == SETUP_EVENTS + 1
    async with session_factory() as session:
        rows = (await session.execute(select(ToolAuditLog))).scalars().all()
    assert len(rows) == 1
    assert rows[0].tool_name == "send_email"
    assert rows[0].escalated is False
