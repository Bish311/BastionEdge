from typing import NamedTuple
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import FuzzRun, RunEvent
from app.schemas.events import EventType


class OpenRun(NamedTuple):
    run_id: UUID
    suite_id: UUID | None


class RunTally(NamedTuple):
    nodes: int
    cost_micro_usd: int


async def open_runs(session: AsyncSession) -> list[OpenRun]:
    started = aliased(RunEvent)
    finished = aliased(RunEvent)
    closed = exists().where(
        finished.run_id == started.run_id,
        finished.event_type == EventType.run_completed.value,
    )
    query = (
        select(started.run_id, started.suite_id)
        .where(started.event_type == EventType.run_started.value, ~closed)
        .order_by(started.id)
    )
    found = []
    for run_id, suite_id in (await session.execute(query)).all():
        if run_id is not None:
            found.append(OpenRun(run_id, suite_id))
    return found


async def open_suites(session: AsyncSession) -> list[UUID]:
    started = aliased(RunEvent)
    finished = aliased(RunEvent)
    closed = exists().where(
        finished.suite_id == started.suite_id,
        finished.event_type == EventType.suite_completed.value,
    )
    query = (
        select(started.suite_id)
        .where(started.event_type == EventType.suite_started.value, ~closed)
        .order_by(started.id)
    )
    found = []
    for suite_id in (await session.execute(query)).scalars():
        if suite_id is not None:
            found.append(suite_id)
    return found


async def tally_nodes(session: AsyncSession, run_id: UUID) -> RunTally:
    query = select(RunEvent.payload_json).where(
        RunEvent.run_id == run_id,
        RunEvent.event_type == EventType.node_executed.value,
    )
    nodes = 0
    cost = 0
    for payload in (await session.execute(query)).scalars():
        nodes += 1
        cost += int(payload["cost_micro_usd"])
    return RunTally(nodes, cost)


async def sum_run_costs(session: AsyncSession, suite_id: UUID) -> int:
    query = select(func.coalesce(func.sum(FuzzRun.total_cost_micro_usd), 0)).where(
        FuzzRun.suite_id == suite_id
    )
    return int((await session.execute(query)).scalar_one())
