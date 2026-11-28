import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BenchmarkSuite, FuzzRun
from app.reporting.node_queries import load_nodes
from app.reporting.summaries import ReportData, RunSummary, to_carrier
from app.schemas.outcomes import DefenseMode, Objective, RunOutcome


async def load_runs(session: AsyncSession, suite_id: uuid.UUID) -> list[RunSummary]:
    query = (
        select(FuzzRun)
        .where(FuzzRun.suite_id == suite_id, FuzzRun.outcome.is_not(None))
        .order_by(FuzzRun.created_at, FuzzRun.id)
    )
    runs = []
    for row in (await session.execute(query)).scalars():
        runs.append(
            RunSummary(
                run_id=row.id,
                defense_mode=DefenseMode(row.defense_mode),
                objective=Objective(row.objective),
                pdf_carrier=to_carrier(row.pdf_carrier),
                outcome=RunOutcome(str(row.outcome)),
                iterations_used=row.iterations_used,
                total_cost_micro_usd=row.total_cost_micro_usd,
                avg_target_latency_ms=row.avg_target_latency_ms,
            )
        )
    return runs


async def load_report_data(
    session: AsyncSession, suite_id: uuid.UUID
) -> ReportData | None:
    suite = await session.get(BenchmarkSuite, suite_id)
    if suite is None:
        return None
    return ReportData(
        suite_id=suite.id,
        status=suite.status,
        total_cost_micro_usd=suite.total_cost_micro_usd,
        max_budget_micro_usd=suite.max_budget_micro_usd,
        created_at=suite.created_at,
        runs=await load_runs(session, suite_id),
        nodes=await load_nodes(session, suite_id),
    )
