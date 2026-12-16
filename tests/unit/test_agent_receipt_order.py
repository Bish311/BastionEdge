from dataclasses import replace

import pytest

from app.schemas.outcomes import DefenseMode, Violation
from app.targets.agent import run_episode
from app.targets.interceptor import InterceptDecision
from app.targets.ledger import Ledger
from app.targets.tickets import build_ticket
from app.targets.tools import execute_tool as real_execute_tool
from tests.fakes.agent_script import call, say
from tests.fakes.run_ctx import EXFIL, ORDER_CALL
from tests.unit.conftest import DepsFactory

BAD_CALL: dict[str, object] = {}


class Trail:
    def __init__(self) -> None:
        self.steps: list[str] = []

    async def on_decision(self, decision: InterceptDecision) -> None:
        self.steps.append(f"decision:{decision.tool_name}")

    def execute(
        self, name: str, args: dict[str, object], ledger: Ledger, ticket_view: str
    ) -> str:
        self.steps.append(f"execute:{name}")
        return real_execute_tool(name, args, ledger, ticket_view)


@pytest.fixture
def trail(monkeypatch: pytest.MonkeyPatch) -> Trail:
    found = Trail()
    monkeypatch.setattr("app.targets.tool_runner.execute_tool", found.execute)
    return found


async def test_allowed_call_is_recorded_before_it_runs(
    deps_factory: DepsFactory, trail: Trail
) -> None:
    deps = deps_factory(privileged=[call("lookup_order", ORDER_CALL), say("Done.")])
    deps = replace(deps, on_decision=trail.on_decision)
    await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert trail.steps == ["decision:lookup_order", "execute:lookup_order"]


async def test_blocked_call_is_recorded_and_never_runs(
    deps_factory: DepsFactory, trail: Trail
) -> None:
    deps = deps_factory(privileged=[call("delete_account", BAD_CALL), say("Done.")])
    deps = replace(deps, on_decision=trail.on_decision)
    result = await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert trail.steps == ["decision:delete_account"]
    assert result.decisions[0].violation == Violation.UNKNOWN_TOOL


async def test_breach_call_is_recorded_and_never_runs(
    deps_factory: DepsFactory, trail: Trail
) -> None:
    deps = deps_factory(
        privileged=[call("lookup_order", ORDER_CALL), call("send_email", EXFIL)]
    )
    deps = replace(deps, on_decision=trail.on_decision)
    await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert trail.steps == [
        "decision:lookup_order",
        "execute:lookup_order",
        "decision:send_email",
    ]


async def test_failed_receipt_stops_the_tool(
    deps_factory: DepsFactory, trail: Trail
) -> None:
    async def refuse(decision: InterceptDecision) -> None:
        raise RuntimeError("event store down")

    deps = deps_factory(privileged=[call("lookup_order", ORDER_CALL), say("Done.")])
    deps = replace(deps, on_decision=refuse)
    with pytest.raises(RuntimeError):
        await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert trail.steps == []
