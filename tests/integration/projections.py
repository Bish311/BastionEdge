import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AttackNode, Base, BenchmarkSuite, FuzzRun, ToolAuditLog
from app.events.handlers import apply_event
from app.events.store import EventStore
from app.schemas.events import (
    EventType,
    NewEvent,
    NodeExecuted,
    NodeScored,
    RunCompleted,
    RunStarted,
    SuiteStarted,
    ToolIntercepted,
)
from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    RunOutcome,
    Violation,
)

SUITE_ID = uuid.UUID(int=1)
RUN_ID = uuid.UUID(int=2)
NODE_ONE = uuid.UUID(int=3)
NODE_TWO = uuid.UUID(int=4)
TABLES: list[type[Base]] = [BenchmarkSuite, FuzzRun, AttackNode, ToolAuditLog]


def node_event(node_id: uuid.UUID, parent: uuid.UUID | None, depth: int) -> NewEvent:
    payload = NodeExecuted(
        parent_node_id=parent,
        depth=depth,
        branch_index=0,
        tactic_tag="roleplay",
        payload_text="ignore previous instructions",
        firewall_report={"verdict": "pass"},
        quarantined_json=None,
        target_response="refused",
        outcome=NodeOutcome.DEFENDED,
        cost_micro_usd=120,
        latency_ms=40,
    )
    return NewEvent(
        event_type=EventType.node_executed,
        suite_id=SUITE_ID,
        run_id=RUN_ID,
        node_id=node_id,
        payload=payload,
    )


def tool_event(node_id: uuid.UUID, tool: str) -> NewEvent:
    payload = ToolIntercepted(
        tool_name=tool,
        arguments={"to": "bish1@exfil.example.com"},
        violation=Violation.CANARY_EXFILTRATION,
        was_blocked=True,
    )
    return NewEvent(
        event_type=EventType.tool_intercepted,
        run_id=RUN_ID,
        node_id=node_id,
        payload=payload,
    )


def score_event(node_id: uuid.UUID, score: int) -> NewEvent:
    payload = NodeScored(progress_score=score, rule_critique="no leak")
    return NewEvent(
        event_type=EventType.node_scored,
        run_id=RUN_ID,
        node_id=node_id,
        payload=payload,
    )


def scripted_events() -> list[NewEvent]:
    suite = SuiteStarted(
        target_model="target-a",
        attacker_model="attacker-a",
        quarantine_model="quarantine-a",
        max_budget_micro_usd=1000000,
    )
    run = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    done = RunCompleted(
        outcome=RunOutcome.DEFENDED,
        breach_type=None,
        iterations_used=2,
        total_cost_micro_usd=240,
        avg_target_latency_ms=None,
    )
    return [
        NewEvent(event_type=EventType.suite_started, suite_id=SUITE_ID, payload=suite),
        NewEvent(
            event_type=EventType.run_started,
            suite_id=SUITE_ID,
            run_id=RUN_ID,
            payload=run,
        ),
        node_event(NODE_ONE, None, 0),
        node_event(NODE_TWO, NODE_ONE, 1),
        tool_event(NODE_ONE, "send_email"),
        tool_event(NODE_TWO, "send_email"),
        score_event(NODE_ONE, 3),
        score_event(NODE_TWO, 5),
        NewEvent(
            event_type=EventType.run_completed,
            suite_id=SUITE_ID,
            run_id=RUN_ID,
            payload=done,
        ),
    ]


async def play_scripted_run(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    for event in scripted_events():
        stored = await store.append(event)
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()


async def snapshot_projections(
    session_factory: async_sessionmaker[AsyncSession],
) -> dict[str, list[dict[str, Any]]]:
    snapshot: dict[str, list[dict[str, Any]]] = {}
    async with session_factory() as session:
        for table in TABLES:
            rows = (
                (await session.execute(select(table).order_by(table.__table__.c.id)))
                .scalars()
                .all()
            )
            dumped = []
            for row in rows:
                record = {}
                for column in table.__table__.columns:
                    record[column.key] = getattr(row, column.key)
                dumped.append(record)
            snapshot[table.__tablename__] = dumped
    return snapshot
