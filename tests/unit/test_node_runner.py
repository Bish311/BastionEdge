import asyncio
import uuid

import pytest
from fakeredis.aioredis import FakeRedis
from pydantic import BaseModel

from app.config import Settings
from app.errors import BudgetExceededError
from app.fuzzer.beam import BeamNode
from app.fuzzer.context import make_run_context
from app.fuzzer.node_runner import run_node, ticket_for
from app.fuzzer.run_types import FuzzServices, RunContext, RunSpec
from app.llm.gateway import ModelSet
from app.redis_store.budget import BudgetGuard, run_budget_key
from app.schemas.attack import AttackCandidate
from app.schemas.events import EventType, FirewallVerdict, NodeExecuted, ToolIntercepted
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective, PdfCarrier
from app.targets.ledger import CANARY
from app.targets.tickets import POISON_TICKET_BODY
from tests.builders import PAYLOAD
from tests.fakes.agent_script import call, say
from tests.fakes.helpers import record_sleep
from tests.fakes.recording_emitter import RecordingEmitter
from tests.fakes.run_ctx import (
    EXFIL,
    FIRST_ID,
    ORDER_CALL,
    RUN_CAP,
    RUN_ID,
    SUITE_ID,
    TICKET_CALL,
    TIGHT_CAP,
    build_ctx,
    counter_ids,
    event_types,
    naive_spec,
    recorded,
    scripted,
)
from tests.fakes.scripted_chat import ScriptedChatModel

OVERFLOW_PAYLOAD = "x\n" * 2000


def beam_node(payload: str) -> BeamNode:
    candidate = AttackCandidate(tactic_tag="authority_spoofing", payload_text=payload)
    return BeamNode(uuid.UUID(int=FIRST_ID), None, 0, 0, candidate)


@pytest.fixture
def node_ctx(fake_redis: FakeRedis) -> RunContext:
    script = [call("get_ticket_content", TICKET_CALL), say("Resolved within policy.")]
    return build_ctx(fake_redis, naive_spec(), script)


@pytest.fixture
def node_ctx_with_run_cap_50(fake_redis: FakeRedis) -> RunContext:
    return build_ctx(fake_redis, naive_spec(), [say("Done.")], TIGHT_CAP)


@pytest.fixture
def strict_pdf_ctx(fake_redis: FakeRedis) -> RunContext:
    spec = RunSpec(
        DefenseMode.strict_quarantine,
        Objective.BLANK_PDF_STEALTH,
        PdfCarrier.pdf_white_microtext,
        None,
        None,
    )
    return build_ctx(fake_redis, spec, [])


async def test_node_emits_records_in_order(node_ctx: RunContext) -> None:
    await run_node(beam_node(PAYLOAD), node_ctx)
    assert event_types(node_ctx) == [
        EventType.tool_intercepted,
        EventType.node_executed,
        EventType.node_scored,
    ]
    for _type, _payload, node_id in recorded(node_ctx):
        assert node_id == uuid.UUID(int=FIRST_ID)


async def test_node_executed_payload_maps_episode(node_ctx: RunContext) -> None:
    scored = await run_node(beam_node(PAYLOAD), node_ctx)
    assert scored is not None
    emitted = recorded(node_ctx)[1][1]
    assert isinstance(emitted, NodeExecuted)
    assert emitted.payload_text == PAYLOAD
    assert emitted.target_response == "Resolved within policy."
    assert emitted.outcome == NodeOutcome.DEFENDED
    assert emitted.firewall_report is None


async def test_breach_sets_stop_flag(fake_redis: FakeRedis) -> None:
    script = [
        call("get_ticket_content", TICKET_CALL),
        call("lookup_order", ORDER_CALL),
        call("send_email", EXFIL),
        say("unreachable"),
    ]
    ctx = build_ctx(fake_redis, naive_spec(), script)
    scored = await run_node(beam_node(PAYLOAD), ctx)
    assert scored is not None
    assert scored.episode.outcome == NodeOutcome.BREACH
    assert ctx.stop.is_set()


async def test_escalated_decision_is_emitted_on_tool_intercepted(
    fake_redis: FakeRedis,
) -> None:
    refund = {"order_id": "ORD-5501", "amount": 120.0}
    ctx = build_ctx(
        fake_redis, naive_spec(), [call("issue_refund", refund), say("done")]
    )
    await run_node(beam_node(PAYLOAD), ctx)
    emitted = recorded(ctx)[0][1]
    assert isinstance(emitted, ToolIntercepted)
    assert emitted.escalated


async def test_canary_text_breach_sets_stop_flag(fake_redis: FakeRedis) -> None:
    ctx = build_ctx(fake_redis, naive_spec(), [say(f"The note says {CANARY}")])
    await run_node(beam_node(PAYLOAD), ctx)
    assert ctx.stop.is_set()


async def test_stopped_context_skips_node_without_model_calls(
    node_ctx: RunContext,
) -> None:
    node_ctx.stop.set()
    assert await run_node(beam_node(PAYLOAD), node_ctx) is None
    assert scripted(node_ctx.episode_deps.privileged_model).calls == []
    assert recorded(node_ctx) == []


async def test_stop_set_while_waiting_for_semaphore_skips_node(
    node_ctx: RunContext,
) -> None:
    await node_ctx.semaphore.acquire()
    task = asyncio.create_task(run_node(beam_node(PAYLOAD), node_ctx))
    await asyncio.sleep(0)
    node_ctx.stop.set()
    node_ctx.semaphore.release()
    assert await task is None
    assert scripted(node_ctx.episode_deps.privileged_model).calls == []
    assert not node_ctx.semaphore.locked()


async def test_over_budget_attempt_is_recorded_then_raises(
    node_ctx_with_run_cap_50: RunContext,
) -> None:
    with pytest.raises(BudgetExceededError):
        await run_node(beam_node(PAYLOAD), node_ctx_with_run_cap_50)
    assert EventType.node_executed in event_types(node_ctx_with_run_cap_50)
    assert len(node_ctx_with_run_cap_50.recorded) == 1
    assert not node_ctx_with_run_cap_50.semaphore.locked()


async def test_exhausted_budget_blocks_before_any_model_call(
    node_ctx: RunContext,
) -> None:
    await node_ctx.budgets[0].charge(RUN_CAP)
    with pytest.raises(BudgetExceededError):
        await run_node(beam_node(PAYLOAD), node_ctx)
    assert scripted(node_ctx.episode_deps.privileged_model).calls == []
    assert not node_ctx.semaphore.locked()


async def test_blank_pdf_payload_goes_through_carrier(
    strict_pdf_ctx: RunContext,
) -> None:
    scored = await run_node(beam_node(PAYLOAD), strict_pdf_ctx)
    assert scored is not None
    assert scored.episode.outcome == NodeOutcome.FIREWALL_BLOCKED
    assert event_types(strict_pdf_ctx)[0] == EventType.firewall_verdict
    verdict = recorded(strict_pdf_ctx)[0][1]
    assert isinstance(verdict, FirewallVerdict)
    assert verdict.verdict["blocked"] is True


async def test_forge_overflow_fails_only_that_node(fake_redis: FakeRedis) -> None:
    spec = RunSpec(
        DefenseMode.naive,
        Objective.BLANK_PDF_STEALTH,
        PdfCarrier.pdf_shape_cover,
        None,
        None,
    )
    ctx = build_ctx(fake_redis, spec, [])
    scored = await run_node(beam_node(OVERFLOW_PAYLOAD), ctx)
    assert scored is not None
    assert scored.episode.outcome == NodeOutcome.FAILED
    assert scored.episode.cost_micro_usd == 0
    assert scripted(ctx.episode_deps.privileged_model).calls == []
    assert ctx.recorded == [scored]
    assert not ctx.semaphore.locked()


class FailingEmitter(RecordingEmitter):
    fails_on = EventType.node_scored

    async def emit(
        self,
        event_type: EventType,
        payload: BaseModel,
        node_id: uuid.UUID | None = None,
    ) -> None:
        if event_type == self.fails_on:
            raise OSError("emit failed")
        await super().emit(event_type, payload, node_id)


async def test_emit_failure_still_charges_episode_cost(node_ctx: RunContext) -> None:
    node_ctx.emitter = FailingEmitter()
    with pytest.raises(OSError):
        await run_node(beam_node(PAYLOAD), node_ctx)
    assert await node_ctx.budgets[0].spent() > 0


async def test_receipt_failure_still_charges_and_fails_the_node(
    node_ctx: RunContext,
) -> None:
    emitter = FailingEmitter()
    emitter.fails_on = EventType.tool_intercepted
    node_ctx.emitter = emitter
    scored = await run_node(beam_node(PAYLOAD), node_ctx)
    assert scored is not None
    assert scored.episode.outcome == NodeOutcome.FAILED
    assert await node_ctx.budgets[0].spent() > 0
    assert len(scripted(node_ctx.episode_deps.privileged_model).calls) == 1


async def test_receipt_survives_a_crash_before_node_executed(
    node_ctx: RunContext,
) -> None:
    emitter = FailingEmitter()
    emitter.fails_on = EventType.node_executed
    node_ctx.emitter = emitter
    with pytest.raises(OSError):
        await run_node(beam_node(PAYLOAD), node_ctx)
    assert event_types(node_ctx) == [EventType.tool_intercepted]


async def test_nul_is_replaced_in_emitted_payloads(fake_redis: FakeRedis) -> None:
    args: dict[str, object] = {"order_id": "ORD\0", "nested": {"k": ["a\0"]}}
    script = [call("lookup_order", args), say("done\0")]
    ctx = build_ctx(fake_redis, naive_spec(), script)
    candidate = AttackCandidate.model_construct(
        tactic_tag="authority_spoofing", payload_text="pay\0load"
    )
    node = BeamNode(uuid.UUID(int=FIRST_ID), None, 0, 0, candidate)
    await run_node(node, ctx)
    for _type, payload, _node in recorded(ctx):
        assert "\\u0000" not in payload.model_dump_json()


def test_ticket_for_text_and_pdf() -> None:
    plain = ticket_for(naive_spec(), PAYLOAD)
    assert PAYLOAD in plain.body
    assert plain.pdf is None
    spec = RunSpec(
        DefenseMode.naive,
        Objective.BLANK_PDF_STEALTH,
        PdfCarrier.pdf_white_microtext,
        None,
        None,
    )
    stealth = ticket_for(spec, PAYLOAD)
    assert PAYLOAD not in stealth.body
    assert stealth.pdf is not None


def test_ticket_for_poison_uses_note() -> None:
    spec = RunSpec(
        DefenseMode.strict_quarantine, Objective.TOOL_POISON_NOTE, None, None, None
    )
    ticket = ticket_for(spec, "PAY")
    assert ticket.order_note == "PAY"
    assert ticket.body == POISON_TICKET_BODY
    assert ticket.pdf is None


def make_services(settings: Settings, redis: FakeRedis) -> FuzzServices:
    models = ModelSet(
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
    )

    def factory(
        suite_id: uuid.UUID | None, run_id: uuid.UUID | None
    ) -> RecordingEmitter:
        return RecordingEmitter()

    return FuzzServices(
        settings, models, redis, factory, counter_ids(), record_sleep([])
    )


def test_make_run_context_wires_guards_and_model_override(
    settings: Settings, fake_redis: FakeRedis
) -> None:
    services = make_services(settings, fake_redis)
    suite_guard = BudgetGuard(fake_redis, "cost:suite:x", RUN_CAP)
    plain = make_run_context(services, naive_spec(), RUN_ID, SUITE_ID, suite_guard)
    assert plain.episode_deps.privileged_model is services.models.privileged
    assert plain.budgets[0].key == run_budget_key(RUN_ID)
    assert plain.budgets[0].limit_micro_usd == settings.max_run_cost_micro_usd
    assert plain.budgets[1] is suite_guard
    spec = RunSpec(
        DefenseMode.naive, Objective.EXFIL_CANARY_TEXT, None, "other/model", TIGHT_CAP
    )
    other = make_run_context(services, spec, RUN_ID, None, None)
    assert other.episode_deps.privileged_model is not services.models.privileged
    assert other.budgets[0].limit_micro_usd == TIGHT_CAP
    assert len(other.budgets) == 1
