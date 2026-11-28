import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

APPEND_ONLY = "run_events is append-only"


async def insert_event(session: AsyncSession) -> None:
    await session.execute(
        text(
            "INSERT INTO run_events (run_id, event_type, payload_json, occurred_at)"
            " VALUES (:run_id, 'run_started', '{}', :at)"
        ),
        {"run_id": uuid.uuid4(), "at": datetime(2026, 1, 1, tzinfo=UTC)},
    )
    await session.commit()


async def table_names(session: AsyncSession) -> set[str]:
    result = await session.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    )
    return set(result.scalars().all())


@pytest.mark.integration
async def test_run_events_rejects_update(pg_session: AsyncSession) -> None:
    await insert_event(pg_session)
    with pytest.raises(DBAPIError, match=APPEND_ONLY):
        await pg_session.execute(text("UPDATE run_events SET event_type='x'"))


@pytest.mark.integration
async def test_run_events_rejects_delete(pg_session: AsyncSession) -> None:
    await insert_event(pg_session)
    with pytest.raises(DBAPIError, match=APPEND_ONLY):
        await pg_session.execute(text("DELETE FROM run_events"))


@pytest.mark.integration
async def test_run_events_rejects_truncate(pg_session: AsyncSession) -> None:
    await insert_event(pg_session)
    with pytest.raises(DBAPIError, match=APPEND_ONLY):
        await pg_session.execute(text("TRUNCATE run_events"))


@pytest.mark.integration
async def test_projection_tables_exist(pg_session: AsyncSession) -> None:
    expected = {"benchmark_suites", "fuzz_runs", "attack_nodes", "tool_audit_logs"}
    assert expected <= await table_names(pg_session)


@pytest.mark.integration
async def test_each_test_gets_isolated_database(pg_session: AsyncSession) -> None:
    count = await pg_session.scalar(text("SELECT count(*) FROM run_events"))
    assert count == 0
