import random
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fakeredis.aioredis import FakeRedis

from app.clock import Clock, FixedClock
from app.llm.cost import TokenRates
from app.redis_store.vault import HandleVault
from app.targets.deps import EpisodeDeps
from tests.builders import STRICT_OK
from tests.fakes.helpers import record_sleep
from tests.fakes.scripted_chat import ScriptedChatModel, json_msg
from tests.fakes.ticking_clock import CLOCK_START

VAULT_SEED = 7
MAX_TURNS = 5
RETRIES = 2
ZERO_RATES = TokenRates(0, 0)
TARGET_RATES = TokenRates(100_000, 500_000)


@pytest.fixture
def quarantine() -> ScriptedChatModel:
    return ScriptedChatModel(responses=[json_msg(STRICT_OK)])


@pytest.fixture
def deps(quarantine: ScriptedChatModel, fake_redis: FakeRedis) -> EpisodeDeps:
    return EpisodeDeps(
        privileged_model=ScriptedChatModel(responses=[]),
        quarantine_model=quarantine,
        vault=HandleVault(fake_redis, random.Random(VAULT_SEED)),
        target_rates=TARGET_RATES,
        quarantine_rates=ZERO_RATES,
        retries=RETRIES,
        sleep=record_sleep([]),
        max_turns=MAX_TURNS,
        run_id=uuid.UUID(int=9),
        clock=FixedClock(CLOCK_START),
    )


DepsFactory = Callable[..., EpisodeDeps]


@pytest.fixture
def deps_factory(fake_redis: FakeRedis) -> DepsFactory:
    def build(
        privileged: list[Any],
        quarantine: list[Any] | None = None,
        retries: int = RETRIES,
        max_turns: int = MAX_TURNS,
        clock: Clock | None = None,
        sleep: Callable[[float], Awaitable[None]] | None = None,
    ) -> EpisodeDeps:
        replies = quarantine if quarantine is not None else [json_msg(STRICT_OK)]
        return EpisodeDeps(
            privileged_model=ScriptedChatModel(responses=list(privileged)),
            quarantine_model=ScriptedChatModel(responses=list(replies)),
            vault=HandleVault(fake_redis, random.Random(VAULT_SEED)),
            target_rates=TARGET_RATES,
            quarantine_rates=ZERO_RATES,
            retries=retries,
            sleep=sleep if sleep is not None else record_sleep([]),
            max_turns=max_turns,
            run_id=uuid.UUID(int=9),
            clock=clock if clock is not None else FixedClock(CLOCK_START),
        )

    return build
