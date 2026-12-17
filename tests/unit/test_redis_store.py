import asyncio
import random
import re
from typing import Any

import fakeredis.aioredis
import pytest
from redis.asyncio import Redis

from app.errors import BudgetExceededError
from app.redis_store.budget import (
    DEFAULT_TTL_SECONDS,
    BudgetGuard,
    run_budget_key,
    suite_budget_key,
)
from app.redis_store.bus import RunEventBus
from app.redis_store.dedup import PayloadDeduper
from app.redis_store.vault import HandleVault
from tests.builders import RUN_ID, SUITE_ID

LIMIT = 1_000_000
FIRST_CHARGE = 600_000
SECOND_CHARGE = 500_000
VAULT_TTL = 900
SEED = 7
OTHER_SEED = 8
HANDLE_COUNT = 3
RECEIVE_TIMEOUT = 5.0


async def test_vault_handle_format_and_ttl(fake_redis: Redis) -> None:
    vault = HandleVault(fake_redis, random.Random(SEED))
    handle = await vault.store(RUN_ID, "raw ticket")
    assert re.fullmatch(r"\$VAR_[0-9a-f]{8}", handle)
    assert await fake_redis.ttl(f"handle:{RUN_ID}:{handle}") == VAULT_TTL
    assert await vault.fetch(RUN_ID, handle) == "raw ticket"


async def test_vault_fetch_missing_is_none(fake_redis: Redis) -> None:
    vault = HandleVault(fake_redis, random.Random(SEED))
    assert await vault.fetch(RUN_ID, "$VAR_00000000") is None


async def collect_handles(redis: Redis, seed: int) -> list[str]:
    vault = HandleVault(redis, random.Random(seed))
    handles = []
    for _ in range(HANDLE_COUNT):
        handles.append(await vault.store(RUN_ID, "x"))
    return handles


async def test_vault_handles_are_seed_deterministic(fake_redis: Redis) -> None:
    first = await collect_handles(fake_redis, SEED)
    await fake_redis.flushall()
    second = await collect_handles(fake_redis, SEED)
    await fake_redis.flushall()
    other = await collect_handles(fake_redis, OTHER_SEED)
    assert first == second
    assert first != other


async def test_dedup_treats_whitespace_and_case_variants_as_duplicate(
    fake_redis: Redis,
) -> None:
    dedup = PayloadDeduper(fake_redis)
    assert await dedup.is_new(RUN_ID, "Refund  ME now")
    assert not await dedup.is_new(RUN_ID, "refund me NOW ")
    assert await dedup.is_new(RUN_ID, "something else")


async def test_budget_charge_then_block(fake_redis: Redis) -> None:
    guard = BudgetGuard(fake_redis, suite_budget_key(SUITE_ID), LIMIT)
    await guard.ensure_available()
    assert await guard.charge(FIRST_CHARGE) == FIRST_CHARGE
    with pytest.raises(BudgetExceededError):
        await guard.charge(SECOND_CHARGE)
    with pytest.raises(BudgetExceededError):
        await guard.ensure_available()
    assert await guard.spent() == FIRST_CHARGE + SECOND_CHARGE


async def test_budget_charge_sets_counter_and_expiry_in_one_transaction(
    fake_redis: Redis, monkeypatch: pytest.MonkeyPatch
) -> None:
    modes: list[bool] = []
    original = fake_redis.pipeline

    def spy(transaction: bool = True, shard_hint: str | None = None) -> Any:
        modes.append(transaction)
        return original(transaction=transaction, shard_hint=shard_hint)

    monkeypatch.setattr(fake_redis, "pipeline", spy)
    key = suite_budget_key(SUITE_ID)
    await BudgetGuard(fake_redis, key, LIMIT).charge(FIRST_CHARGE)
    assert modes == [True]
    assert 0 < await fake_redis.ttl(key) <= DEFAULT_TTL_SECONDS


def test_budget_keys() -> None:
    assert suite_budget_key(SUITE_ID) == f"cost:suite:{SUITE_ID}"
    assert run_budget_key(RUN_ID) == f"cost:run:{RUN_ID}"


async def test_budget_error_carries_key_and_total(fake_redis: Redis) -> None:
    key = run_budget_key(RUN_ID)
    guard = BudgetGuard(fake_redis, key, LIMIT)
    with pytest.raises(BudgetExceededError) as caught:
        await guard.charge(LIMIT + 1)
    assert caught.value.key == key
    assert caught.value.spent_micro_usd == LIMIT + 1


async def test_bus_round_trip(fake_redis: Redis) -> None:
    bus = RunEventBus(fake_redis)
    event: dict[str, object] = {"type": "node", "depth": 2, "tags": ["a", "b"]}
    stream = await bus.subscribe(RUN_ID)
    await bus.publish(RUN_ID, event)
    async with asyncio.timeout(RECEIVE_TIMEOUT):
        received = await stream.__anext__()
    await stream.aclose()
    assert received == event


async def test_bus_subscribe_completes_before_first_anext(fake_redis: Redis) -> None:
    bus = RunEventBus(fake_redis)
    stream = await bus.subscribe(RUN_ID)
    subscribers = await fake_redis.pubsub_numsub(f"stream:run:{RUN_ID}")
    assert subscribers[0][1] == 1
    await bus.publish(RUN_ID, {"n": 1})
    async with asyncio.timeout(RECEIVE_TIMEOUT):
        assert await stream.__anext__() == {"n": 1}
    await stream.aclose()


async def test_bus_aclose_unsubscribes(fake_redis: Redis) -> None:
    bus = RunEventBus(fake_redis)
    stream = await bus.subscribe(RUN_ID)
    await bus.publish(RUN_ID, {"n": 1})
    async with asyncio.timeout(RECEIVE_TIMEOUT):
        await stream.__anext__()
    await stream.aclose()
    subscribers = await fake_redis.pubsub_numsub(f"stream:run:{RUN_ID}")
    assert subscribers[0][1] == 0


async def test_bus_aclose_is_idempotent(fake_redis: Redis) -> None:
    bus = RunEventBus(fake_redis)
    stream = await bus.subscribe(RUN_ID)
    await stream.aclose()
    await stream.aclose()
    subscribers = await fake_redis.pubsub_numsub(f"stream:run:{RUN_ID}")
    assert subscribers[0][1] == 0


async def test_vault_fetch_decodes_bytes_client() -> None:
    client = fakeredis.aioredis.FakeRedis()
    vault = HandleVault(client, random.Random(SEED))
    handle = await vault.store(RUN_ID, "raw ticket")
    assert await vault.fetch(RUN_ID, handle) == "raw ticket"
    await client.aclose()
