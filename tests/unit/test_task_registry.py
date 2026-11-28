import asyncio
import inspect

import pytest
import structlog

from app.api.tasks import TaskRegistry
from app.errors import RegistryClosedError

SETTLE_ROUNDS = 3


async def run_forever() -> None:
    await asyncio.Event().wait()


async def fail_now() -> None:
    raise RuntimeError("boom")


async def settle() -> None:
    for _ in range(SETTLE_ROUNDS):
        await asyncio.sleep(0)


async def test_shutdown_cancels_running_tasks() -> None:
    registry = TaskRegistry()
    registry.launch("run:abc", run_forever())
    await settle()
    assert registry.is_running("run:")
    assert not registry.is_running("suite:")
    await registry.shutdown()
    assert not registry.is_running("run:")


async def test_failed_task_is_logged_not_swallowed() -> None:
    registry = TaskRegistry()
    with structlog.testing.capture_logs() as logs:
        registry.launch("run:bad", fail_now())
        await settle()
    failures = []
    for entry in logs:
        if entry["event"] == "background_task_failed":
            failures.append(entry)
    assert len(failures) == 1
    assert failures[0]["log_level"] == "error"
    assert not registry.is_running("run:")
    assert not registry.tracked()


async def test_cancelled_task_is_not_logged_as_error() -> None:
    registry = TaskRegistry()
    with structlog.testing.capture_logs() as logs:
        registry.launch("run:abc", run_forever())
        await settle()
        await registry.shutdown()
    assert logs == []


async def test_launch_after_shutdown_raises_and_closes_coroutine() -> None:
    registry = TaskRegistry()
    await registry.shutdown()
    coro = run_forever()
    with pytest.raises(RegistryClosedError):
        registry.launch("run:late", coro)
    assert inspect.getcoroutinestate(coro) == inspect.CORO_CLOSED
