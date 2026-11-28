import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import partial

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.state import build_state
from app.clock import FixedClock
from app.config import Settings
from app.events.store import EventStore
from app.llm.gateway import ModelSet
from app.main import create_app
from tests.fakes.scripted_chat import ScriptedChatModel

LOCALHOST = "127.0.0.1"
BASE_URL = "http://test"


def scripted_models(settings: Settings) -> ModelSet:
    return ModelSet(
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
    )


@asynccontextmanager
async def open_client(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(partial(build_state, scripted_models, settings))
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url=BASE_URL) as client:
            yield client


@pytest.fixture
def store(
    session_factory: async_sessionmaker[AsyncSession], fixed_clock: FixedClock
) -> EventStore:
    return EventStore(session_factory, fixed_clock)


@pytest_asyncio.fixture
async def api_client(
    settings: Settings, pg_db_url: str, redis_url: str
) -> AsyncIterator[AsyncClient]:
    live = settings.model_copy(
        update={"database_url": pg_db_url, "redis_url": redis_url}
    )
    async with open_client(live) as client:
        yield client


@pytest_asyncio.fixture
async def api_client_dead_redis(
    settings: Settings, pg_db_url: str
) -> AsyncIterator[AsyncClient]:
    with socket.socket() as probe:
        probe.bind((LOCALHOST, 0))
        port = probe.getsockname()[1]
    live = settings.model_copy(
        update={
            "database_url": pg_db_url,
            "redis_url": f"redis://{LOCALHOST}:{port}/0",
        }
    )
    async with open_client(live) as client:
        yield client
