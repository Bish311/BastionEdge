import asyncio
from collections.abc import Coroutine

from app.errors import RegistryClosedError
from app.log_setup import get_logger

RUN_PREFIX = "run:"
SUITE_PREFIX = "suite:"


class TaskRegistry:
    def __init__(self) -> None:
        self._tasks: dict[asyncio.Task[object], str] = {}
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def tracked(self) -> list[str]:
        return list(self._tasks.values())

    def launch(self, name: str, coro: Coroutine[object, object, object]) -> None:
        if self._closed:
            coro.close()
            raise RegistryClosedError(name)
        task = asyncio.create_task(coro, name=name)
        self._tasks[task] = name
        task.add_done_callback(self._finished)

    def _finished(self, task: asyncio.Task[object]) -> None:
        name = self._tasks.pop(task, task.get_name())
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:
            get_logger(__name__).error(
                "background_task_failed", task=name, error=repr(error)
            )

    def is_running(self, prefix: str) -> bool:
        for task, name in self._tasks.items():
            if name.startswith(prefix) and not task.done():
                return True
        return False

    async def shutdown(self) -> None:
        self._closed = True
        pending = list(self._tasks)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
