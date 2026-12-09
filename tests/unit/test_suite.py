import uuid

import pytest
from fakeredis.aioredis import FakeRedis

from app.config import Settings
from app.errors import InvalidAmountError
from app.fuzzer.run_types import FuzzServices, RunSpec
from app.fuzzer.suite import run_suite, start_suite, suite_plan
from app.llm.gateway import ModelSet
from app.redis_store.budget import suite_budget_key
from app.schemas.events import EventType, RunCompleted, SuiteCompleted, SuiteStarted
from app.schemas.outcomes import DefenseMode, Objective, PdfCarrier, RunOutcome
from tests.fakes.helpers import record_sleep
from tests.fakes.recording_emitter import RecordingEmitter
from tests.fakes.run_ctx import SUITE_ID, counter_ids, naive_spec
from tests.fakes.scripted_chat import ScriptedChatModel
from tests.unit.test_engine import CAND_A, CAND_B, batch, breach_script

PLAN_SIZE = 36
PDF_RUNS = 20
TEXT_RUNS = 16
CARRIER_COUNT = 5


class Harness:
    def __init__(
        self, services: FuzzServices, emitters: list[RecordingEmitter]
    ) -> None:
        self.services = services
        self.emitters = emitters


def make_harness(settings: Settings, fake_redis: FakeRedis) -> Harness:
    emitters: list[RecordingEmitter] = []
    models = ModelSet(
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
    )

    def factory(
        suite_id: uuid.UUID | None, run_id: uuid.UUID | None
    ) -> RecordingEmitter:
        emitter = RecordingEmitter()
        emitters.append(emitter)
        return emitter

    services = FuzzServices(
        settings, models, fake_redis, factory, counter_ids(), record_sleep([])
    )
    return Harness(services, emitters)


@pytest.fixture
def harness(settings: Settings, fake_redis: FakeRedis) -> Harness:
    return make_harness(settings, fake_redis)


def two_specs() -> list[RunSpec]:
    return [naive_spec(), naive_spec()]


def scripted_of(model: object) -> ScriptedChatModel:
    assert isinstance(model, ScriptedChatModel)
    return model


def run_events(harness: Harness, event_type: EventType) -> int:
    total = 0
    for emitter in harness.emitters:
        for found, _payload, _node in emitter.events:
            if found == event_type:
                total += 1
    return total


def count_run_outcomes(harness: Harness, outcome: RunOutcome) -> int:
    total = 0
    for emitter in harness.emitters:
        for event_type, payload, _node in emitter.events:
            if event_type == EventType.run_completed:
                assert isinstance(payload, RunCompleted)
                if payload.outcome == outcome:
                    total += 1
    return total


def test_suite_plan_has_36_unique_combos() -> None:
    plan = suite_plan()
    assert len(plan) == PLAN_SIZE
    assert len(set(plan)) == PLAN_SIZE


def test_only_blank_pdf_runs_carry_a_carrier() -> None:
    carriers = set()
    pdf_runs = 0
    for spec in suite_plan():
        if spec.objective == Objective.BLANK_PDF_STEALTH:
            assert spec.pdf_carrier is not None
            carriers.add(spec.pdf_carrier)
            pdf_runs += 1
        else:
            assert spec.pdf_carrier is None
    assert pdf_runs == PDF_RUNS
    assert len(suite_plan()) - pdf_runs == TEXT_RUNS
    assert carriers == set(PdfCarrier)
    assert len(carriers) == CARRIER_COUNT


def test_poison_runs_once_in_strict_without_carrier() -> None:
    found = []
    for spec in suite_plan():
        if (
            spec.defense_mode == DefenseMode.strict_quarantine
            and spec.objective == Objective.TOOL_POISON_NOTE
        ):
            found.append(spec)
    assert len(found) == 1
    assert found[0].pdf_carrier is None


async def test_start_suite_emits_models_and_cap(harness: Harness) -> None:
    await start_suite(harness.services, SUITE_ID)
    event_type, payload, node_id = harness.emitters[0].events[0]
    settings = harness.services.settings
    assert event_type == EventType.suite_started
    assert node_id is None
    assert isinstance(payload, SuiteStarted)
    assert payload.target_model == settings.target_model
    assert payload.max_budget_micro_usd == settings.max_suite_cost_micro_usd


async def test_exhausted_suite_budget_marks_every_run_aborted(
    harness: Harness, fake_redis: FakeRedis
) -> None:
    await fake_redis.set(suite_budget_key(SUITE_ID), 1_000_000)
    completed = await run_suite(harness.services, SUITE_ID)
    assert completed.status == "aborted_budget"
    assert completed.total_cost_micro_usd == 1_000_000
    assert count_run_outcomes(harness, RunOutcome.ABORTED_BUDGET) == PLAN_SIZE
    attacker = harness.services.models.attacker
    assert isinstance(attacker, ScriptedChatModel)
    assert attacker.calls == []
    last = harness.emitters[-1].events[-1]
    assert last[0] == EventType.suite_completed
    assert isinstance(last[1], SuiteCompleted)


async def test_failing_runs_still_report_all_36(harness: Harness) -> None:
    attacker = scripted_of(harness.services.models.attacker)
    attacker.responses = [InvalidAmountError()] * PLAN_SIZE
    completed = await run_suite(harness.services, SUITE_ID)
    assert completed.status == "completed"
    assert count_run_outcomes(harness, RunOutcome.FAILED) == PLAN_SIZE
    assert run_events(harness, EventType.suite_completed) == 1


async def test_small_suite_completes_normally(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.fuzzer.suite.suite_plan", two_specs)
    scripted_of(harness.services.models.attacker).responses = [
        batch(CAND_A, CAND_B),
        batch(CAND_A, CAND_B),
    ]
    scripted_of(harness.services.models.privileged).responses = (
        breach_script() + breach_script()
    )
    completed = await run_suite(harness.services, SUITE_ID)
    assert completed.status == "completed"
    assert run_events(harness, EventType.run_started) == 2
    assert run_events(harness, EventType.run_completed) == 2
    assert count_run_outcomes(harness, RunOutcome.BREACH) == 2


async def test_mid_suite_exhaustion_aborts_later_runs(
    settings: Settings, fake_redis: FakeRedis, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited = settings.model_copy(update={"max_suite_cost_micro_usd": 300})
    harness = make_harness(limited, fake_redis)
    monkeypatch.setattr("app.fuzzer.suite.suite_plan", two_specs)
    attacker = scripted_of(harness.services.models.attacker)
    attacker.responses = [batch(CAND_A, CAND_B)]
    scripted_of(harness.services.models.privileged).responses = breach_script()
    completed = await run_suite(harness.services, SUITE_ID)
    assert completed.status == "aborted_budget"
    assert count_run_outcomes(harness, RunOutcome.BREACH) == 1
    assert count_run_outcomes(harness, RunOutcome.ABORTED_BUDGET) == 1
    assert len(attacker.calls) == 1
