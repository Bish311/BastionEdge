import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clock import FixedClock
from app.events.store import EventStore


@pytest.fixture
def store(
    session_factory: async_sessionmaker[AsyncSession], fixed_clock: FixedClock
) -> EventStore:
    return EventStore(session_factory, fixed_clock)
