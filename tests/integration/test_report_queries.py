import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.events.handlers import apply_event
from app.events.store import EventStore
from app.reporting.metrics import compute_mode_metrics
from app.reporting.queries import load_report_data
from app.schemas.events import EventType, NewEvent, RunStarted
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective, RunOutcome
from tests.builders import NODE_ONE, NODE_TWO, RUN_ID, SUITE_ID
from tests.integration.projections import play_scripted_run

UNKNOWN_SUITE = uuid.UUID(int=99)
PENDING_RUN = uuid.UUID(int=77)


@pytest.mark.integration
async def test_load_report_data_round_trips_projections(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    async with session_factory() as session:
        data = await load_report_data(session, SUITE_ID)
    assert data is not None
    assert data.suite_id == SUITE_ID
    assert data.max_budget_micro_usd == 1000000
    assert data.created_at is not None
    assert len(data.runs) == 1
    assert data.runs[0].run_id == RUN_ID
    assert data.runs[0].outcome == RunOutcome.DEFENDED
    assert data.runs[0].iterations_used == 2
    assert data.runs[0].avg_target_latency_ms is None
    assert data.nodes[0].node_id == NODE_ONE
    assert data.nodes[1].node_id == NODE_TWO
    assert data.nodes[0].depth == 0
    assert data.nodes[1].depth == 1
    assert len(data.nodes) == 2
    assert data.nodes[0].outcome == NodeOutcome.DEFENDED
    assert data.nodes[0].progress_score == 3
    assert data.nodes[1].rule_critique == "no leak"
    assert data.nodes[0].firewall_report == {"verdict": "pass"}
    assert data.nodes[0].quarantined_json is None
    for item in data.nodes:
        assert len(item.tool_calls) == 1
        assert item.tool_calls[0].tool_name == "send_email"
        assert item.tool_calls[0].violation == "CANARY_EXFILTRATION"


@pytest.mark.integration
async def test_load_report_data_unknown_suite_is_none(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with session_factory() as session:
        assert await load_report_data(session, UNKNOWN_SUITE) is None


@pytest.mark.integration
async def test_in_flight_run_is_listed_and_ignored_by_metrics(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await play_scripted_run(store, session_factory)
    started = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    event = NewEvent(
        event_type=EventType.run_started,
        suite_id=SUITE_ID,
        run_id=PENDING_RUN,
        payload=started,
    )
    stored = await store.append(event)
    async with session_factory() as session:
        await apply_event(session, stored)
        await session.commit()
    async with session_factory() as session:
        data = await load_report_data(session, SUITE_ID)
    assert data is not None
    assert len(data.runs) == 2
    assert data.runs[1].run_id == PENDING_RUN
    assert data.runs[1].outcome is None
    naive = compute_mode_metrics(data)[0]
    assert naive.scored_runs == 1
    assert naive.excluded_runs == 0
