import asyncio
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import fakeredis.aioredis
import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

from app.clock import FixedClock
from app.config import Settings
from app.db.session import make_engine, make_session_factory

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DB = "bastion_template"
FIXED_START = datetime(2026, 1, 1, tzinfo=UTC)
REDIS_PORT = 6379
NO_ENV_FILE: dict[str, Any] = {"_env_file": None}


@pytest.fixture(scope="session")
def pg_url() -> Iterator[str]:
    with PostgresContainer("postgres:16-alpine", driver="asyncpg") as container:
        base = make_url(container.get_connection_url())
        admin = create_async_engine(base, isolation_level="AUTOCOMMIT")

        asyncio.run(create_template(admin))
        template_url = base.set(database=TEMPLATE_DB).render_as_string(False)
        config = Config(str(ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(ROOT / "migrations"))
        config.set_main_option("sqlalchemy.url", template_url.replace("%", "%%"))
        command.upgrade(config, "head")
        yield base.render_as_string(False)


async def create_template(admin: AsyncEngine) -> None:
    async with admin.connect() as connection:
        await connection.execute(text(f"CREATE DATABASE {TEMPLATE_DB}"))
    await admin.dispose()


@pytest.fixture(scope="session")
def redis_url() -> Iterator[str]:
    with RedisContainer("redis:7-alpine") as container:
        host = container.get_container_host_ip()
        port = container.get_exposed_port(REDIS_PORT)
        yield f"redis://{host}:{port}/0"


@pytest_asyncio.fixture
async def fake_redis() -> AsyncIterator[fakeredis.aioredis.FakeRedis]:
    client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    yield client
    await client.aclose()


@pytest.fixture
def fixed_clock() -> FixedClock:
    return FixedClock(FIXED_START)


@pytest_asyncio.fixture
async def pg_db_url(pg_url: str) -> str:
    name = f"t_{uuid.uuid4().hex}"
    base = make_url(pg_url)
    admin = create_async_engine(base, isolation_level="AUTOCOMMIT")
    async with admin.connect() as connection:
        await connection.execute(text(f"CREATE DATABASE {name} TEMPLATE {TEMPLATE_DB}"))
    await admin.dispose()
    return base.set(database=name).render_as_string(False)


@pytest_asyncio.fixture
async def session_factory(
    pg_db_url: str,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = make_engine(pg_db_url)
    yield make_session_factory(engine)
    await engine.dispose()


@pytest_asyncio.fixture
async def pg_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as session:
        yield session


@pytest.fixture
def settings() -> Settings:
    return Settings(
        **NO_ENV_FILE,
        database_url="postgresql+asyncpg://u:p@localhost/db",
        redis_url="redis://localhost:6379/0",
        openrouter_api_key=SecretStr("test-key"),
        quarantine_model="q/model",
        attacker_model="meta/muse-ember",
        target_model="openai/gpt-6-luna",
        reasoning_effort="medium",
        input_micro_usd_per_mtok=100_000,
        output_micro_usd_per_mtok=500_000,
    )
