from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BenchmarkSuite, FuzzRun
from app.reporting.summaries import ReportData
from app.schemas.api import RunListItem, SuiteListItem
from app.schemas.outcomes import SuiteStatus


def _run_item(row: FuzzRun) -> RunListItem:
    done = row.outcome is not None
    return RunListItem.model_validate(
        {
            "id": row.id,
            "suite_id": row.suite_id,
            "defense_mode": row.defense_mode,
            "objective": row.objective,
            "pdf_carrier": row.pdf_carrier,
            "outcome": row.outcome,
            "breach_type": row.breach_type,
            "iterations_used": row.iterations_used if done else None,
            "total_cost_micro_usd": row.total_cost_micro_usd if done else None,
            "created_at": row.created_at,
        }
    )


async def list_runs(
    session: AsyncSession, suite_id: UUID | None, limit: int, offset: int
) -> list[RunListItem]:
    query = select(FuzzRun)
    if suite_id is not None:
        query = query.where(FuzzRun.suite_id == suite_id)
    query = query.order_by(FuzzRun.created_at.desc(), FuzzRun.id.desc())
    rows = (await session.execute(query.limit(limit).offset(offset))).scalars()
    items = []
    for row in rows:
        items.append(_run_item(row))
    return items


def suite_item(data: ReportData) -> SuiteListItem:
    completed = 0
    for run in data.runs:
        completed += run.outcome is not None
    return SuiteListItem(
        id=data.suite_id,
        status=SuiteStatus(data.status),
        total_cost_micro_usd=data.total_cost_micro_usd,
        max_budget_micro_usd=data.max_budget_micro_usd,
        run_count=len(data.runs),
        completed_runs=completed,
        created_at=data.created_at,
    )


async def list_suites(session: AsyncSession) -> list[SuiteListItem]:
    counts = (
        select(
            FuzzRun.suite_id,
            func.count(FuzzRun.id).label("total"),
            func.count(FuzzRun.outcome).label("done"),
        )
        .group_by(FuzzRun.suite_id)
        .subquery()
    )
    query = (
        select(BenchmarkSuite, counts.c.total, counts.c.done)
        .outerjoin(counts, counts.c.suite_id == BenchmarkSuite.id)
        .order_by(BenchmarkSuite.created_at.desc(), BenchmarkSuite.id.desc())
    )
    items = []
    for suite, total, done in (await session.execute(query)).all():
        items.append(
            SuiteListItem(
                id=suite.id,
                status=SuiteStatus(suite.status),
                total_cost_micro_usd=suite.total_cost_micro_usd,
                max_budget_micro_usd=suite.max_budget_micro_usd,
                run_count=total or 0,
                completed_runs=done or 0,
                created_at=suite.created_at,
            )
        )
    return items
