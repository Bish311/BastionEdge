from typing import Any

import pytest

from app.api import state as state_module
from app.config import Settings
from app.llm.gateway import ModelSet


class FakeEngine:
    def __init__(self) -> None:
        self.disposed = False

    async def dispose(self) -> None:
        self.disposed = True


class FakeRedis:
    def __init__(self) -> None:
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True


class FactoryFailedError(Exception):
    pass


def failing_models(settings: Settings) -> ModelSet:
    raise FactoryFailedError


async def test_failed_startup_still_closes_resources(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    engine = FakeEngine()
    redis = FakeRedis()

    def fake_engine(url: str) -> Any:
        return engine

    def fake_redis(url: str, **kwargs: Any) -> Any:
        return redis

    monkeypatch.setattr(state_module, "make_engine", fake_engine)
    monkeypatch.setattr(state_module, "from_url", fake_redis)
    with pytest.raises(FactoryFailedError):
        async with state_module.build_state(failing_models, settings):
            pass
    assert engine.disposed
    assert redis.closed
