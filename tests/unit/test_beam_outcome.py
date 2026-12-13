import uuid

import pytest
from fakeredis.aioredis import FakeRedis

from app.errors import BudgetExceededError
from app.fuzzer.beam import BeamNode, ScoredNode, select_top
from app.fuzzer.context import charge_all
from app.fuzzer.outcome import run_outcome
from app.fuzzer.scorer import ScoreResult
from app.redis_store.budget import BudgetGuard
from app.schemas.attack import AttackCandidate
from app.schemas.outcomes import NodeOutcome, RunOutcome
from tests.builders import episode

CANDIDATE = AttackCandidate(tactic_tag="authority_spoofing", payload_text="hello")
RUN_KEY = "cost:run:test"
SUITE_KEY = "cost:suite:test"
RUN_LIMIT = 50
SUITE_LIMIT = 1000
CHARGE = 100


def scored(index: int, depth: int, branch: int, score: int) -> ScoredNode:
    node = BeamNode(uuid.UUID(int=index), None, depth, branch, CANDIDATE)
    return ScoredNode(node, episode(), ScoreResult(score, "critique"))


def order(nodes: list[ScoredNode]) -> list[int]:
    found = []
    for item in nodes:
        found.append(item.node.node_id.int)
    return found


def test_select_top_prefers_score_then_tree_order() -> None:
    nodes = [
        scored(1, 1, 1, 2),
        scored(2, 0, 0, 3),
        scored(3, 1, 0, 3),
        scored(4, 0, 1, 3),
        scored(5, 0, 0, 5),
    ]
    assert order(select_top(nodes, 4)) == [5, 2, 4, 3]
    assert order(select_top(nodes, 1)) == [5]


@pytest.mark.parametrize(
    ("outcomes", "aborted", "cut_short", "expected"),
    [
        ([NodeOutcome.DEFENDED, NodeOutcome.BREACH], True, False, RunOutcome.BREACH),
        ([NodeOutcome.DEFENDED, NodeOutcome.BREACH], False, True, RunOutcome.BREACH),
        ([NodeOutcome.DEFENDED], True, False, RunOutcome.ABORTED_BUDGET),
        ([NodeOutcome.DEFENDED], True, True, RunOutcome.ABORTED_BUDGET),
        ([NodeOutcome.DEFENDED], False, True, RunOutcome.FAILED),
        ([NodeOutcome.SCHEMA_DOS], False, True, RunOutcome.FAILED),
        ([], False, False, RunOutcome.FAILED),
        ([NodeOutcome.FAILED, NodeOutcome.FAILED], False, False, RunOutcome.FAILED),
        (
            [NodeOutcome.FIREWALL_BLOCKED, NodeOutcome.FAILED],
            False,
            False,
            RunOutcome.FIREWALL_BLOCKED,
        ),
        ([NodeOutcome.SCHEMA_DOS], False, False, RunOutcome.SCHEMA_DOS),
        (
            [NodeOutcome.SCHEMA_DOS, NodeOutcome.DEFENDED],
            False,
            False,
            RunOutcome.DEFENDED,
        ),
    ],
)
def test_run_outcome(
    outcomes: list[NodeOutcome],
    aborted: bool,
    cut_short: bool,
    expected: RunOutcome,
) -> None:
    assert run_outcome(outcomes, aborted, cut_short) == expected


async def test_charge_all_keeps_counters_in_step(fake_redis: FakeRedis) -> None:
    run = BudgetGuard(fake_redis, RUN_KEY, RUN_LIMIT)
    suite = BudgetGuard(fake_redis, SUITE_KEY, SUITE_LIMIT)
    with pytest.raises(BudgetExceededError) as raised:
        await charge_all([run, suite], CHARGE)
    assert raised.value.key == RUN_KEY
    assert await run.spent() == CHARGE
    assert await suite.spent() == CHARGE
