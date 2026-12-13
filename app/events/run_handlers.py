from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BenchmarkSuite, FuzzRun
from app.schemas.events import (
    RunCompleted,
    RunStarted,
    StoredEvent,
    SuiteCompleted,
    SuiteStarted,
)
from app.schemas.outcomes import SuiteStatus

INITIAL_COUNT = 0


async def on_suite_started(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(SuiteStarted)
    session.add(
        BenchmarkSuite(
            id=event.require_suite(),
            target_model=payload.target_model,
            attacker_model=payload.attacker_model,
            quarantine_model=payload.quarantine_model,
            max_budget_micro_usd=payload.max_budget_micro_usd,
            total_cost_micro_usd=INITIAL_COUNT,
            status=SuiteStatus.RUNNING.value,
            created_at=event.occurred_at,
        )
    )
    await session.flush()


async def on_run_started(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(RunStarted)
    carrier = payload.pdf_carrier
    session.add(
        FuzzRun(
            id=event.require_run(),
            suite_id=event.suite_id,
            defense_mode=payload.defense_mode.value,
            objective=payload.objective.value,
            pdf_carrier=None if carrier is None else carrier.value,
            target_model=payload.target_model,
            beam_width=payload.beam_width,
            max_depth=payload.max_depth,
            outcome=None,
            breach_type=None,
            iterations_used=INITIAL_COUNT,
            total_cost_micro_usd=INITIAL_COUNT,
            avg_target_latency_ms=None,
            created_at=event.occurred_at,
        )
    )
    await session.flush()


async def on_run_completed(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(RunCompleted)
    breach = payload.breach_type
    await session.execute(
        update(FuzzRun)
        .where(FuzzRun.id == event.require_run())
        .values(
            outcome=payload.outcome.value,
            breach_type=None if breach is None else breach.value,
            iterations_used=payload.iterations_used,
            total_cost_micro_usd=payload.total_cost_micro_usd,
            avg_target_latency_ms=payload.avg_target_latency_ms,
        )
    )
    if event.suite_id is None:
        return
    await session.execute(
        update(BenchmarkSuite)
        .where(
            BenchmarkSuite.id == event.suite_id,
            BenchmarkSuite.status == SuiteStatus.RUNNING.value,
        )
        .values(
            total_cost_micro_usd=BenchmarkSuite.total_cost_micro_usd
            + payload.total_cost_micro_usd
        )
    )


async def on_suite_completed(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(SuiteCompleted)
    await session.execute(
        update(BenchmarkSuite)
        .where(BenchmarkSuite.id == event.require_suite())
        .values(
            total_cost_micro_usd=payload.total_cost_micro_usd, status=payload.status
        )
    )
