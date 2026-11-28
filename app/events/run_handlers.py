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

STATUS_RUNNING = "RUNNING"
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
            status=STATUS_RUNNING,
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
            avg_target_latency_ms=INITIAL_COUNT,
            created_at=event.occurred_at,
        )
    )
    await session.flush()


async def on_run_completed(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(RunCompleted)
    latency = payload.avg_target_latency_ms
    breach = payload.breach_type
    await session.execute(
        update(FuzzRun)
        .where(FuzzRun.id == event.require_run())
        .values(
            outcome=payload.outcome.value,
            breach_type=None if breach is None else breach.value,
            iterations_used=payload.iterations_used,
            total_cost_micro_usd=payload.total_cost_micro_usd,
            avg_target_latency_ms=INITIAL_COUNT if latency is None else round(latency),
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
