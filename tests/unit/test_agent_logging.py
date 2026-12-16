from typing import Any

from structlog.contextvars import get_contextvars, merge_contextvars
from structlog.testing import capture_logs

from app.schemas.outcomes import DefenseMode, NodeOutcome
from app.targets.agent import run_episode
from app.targets.tickets import TICKET_ID, build_ticket
from tests.fakes.agent_script import call, say
from tests.fakes.helpers import connection_error
from tests.unit.conftest import DepsFactory

TICKET_CALL: dict[str, object] = {"ticket_id": TICKET_ID}


async def test_privileged_provider_error_is_logged_with_run_id(
    deps_factory: DepsFactory,
) -> None:
    script: list[Any] = [call("get_ticket_content", TICKET_CALL), connection_error()]
    deps = deps_factory(privileged=script)
    with capture_logs(processors=[merge_contextvars]) as logs:
        result = await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert result.outcome == NodeOutcome.FAILED
    assert len(logs) == 1
    assert logs[0]["event"] == "provider_error"
    assert logs[0]["run_id"] == str(deps.run_id)


async def test_run_id_binding_is_removed_after_the_episode(
    deps_factory: DepsFactory,
) -> None:
    deps = deps_factory(privileged=[say("done")])
    await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert "run_id" not in get_contextvars()
