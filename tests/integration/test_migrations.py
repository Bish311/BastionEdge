import asyncio
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

APPEND_ONLY = "run_events is append-only"
ROOT = Path(__file__).resolve().parents[2]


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


@pytest.mark.integration
async def test_0004_downgrade_drops_orphan_receipts(
    pg_session: AsyncSession, pg_db_url: str
) -> None:
    await pg_session.execute(
        text(
            "INSERT INTO tool_audit_logs (id, node_id, tool_name, arguments_json,"
            " was_blocked, created_at) VALUES (:id, :node, 'lookup_order', '{}',"
            " false, :at)"
        ),
        {
            "id": uuid.uuid4(),
            "node": uuid.uuid4(),
            "at": datetime(2026, 1, 1, tzinfo=UTC),
        },
    )
    await pg_session.commit()
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", pg_db_url.replace("%", "%%"))
    await asyncio.to_thread(command.downgrade, config, "0003")
    count = await pg_session.scalar(text("SELECT count(*) FROM tool_audit_logs"))
    assert count == 0
