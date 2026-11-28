import asyncio

import structlog

from app.api.tasks import TaskRegistry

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
    assert logs[0]["log_level"] == "error"
    assert not registry.is_running("run:")
