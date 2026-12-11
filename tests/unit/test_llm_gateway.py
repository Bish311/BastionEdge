from typing import Any

import openai
import pytest
import structlog
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI

from app.config import Settings
from app.errors import RateLimitExhaustedError
from app.llm.cost import TokenRates, call_cost_micro_usd
from app.llm.gateway import Role, build_chat_model, rates_for
from app.llm.retry import guarded_reply, invoke_with_backoff
from tests.fakes.helpers import (
    connection_error,
    rate_limit_error,
    record_sleep,
    server_error,
)
from tests.fakes.scripted_chat import ScriptedChatModel, json_msg

RATES = TokenRates(100_000, 500_000)


def body_of(role: Role, settings: Settings) -> dict[str, Any]:
    model = build_chat_model(role, settings)
    assert isinstance(model, ChatOpenAI)
    assert model.extra_body is not None
    return dict(model.extra_body)


def test_attacker_model_targets_openrouter_with_reasoning(settings: Settings) -> None:
    model = build_chat_model(Role.attacker, settings)
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "meta/muse-ember"
    assert model.max_retries == 0
    body = body_of(Role.attacker, settings)
    assert body["reasoning"] == {"effort": "medium"}
    assert body["usage"] == {"include": True}


def test_attacker_without_providers_keeps_default_routing(settings: Settings) -> None:
    assert "provider" not in body_of(Role.attacker, settings)


def test_attacker_providers_pin_order_without_fallbacks(settings: Settings) -> None:
    pinned = settings.model_copy(
        update={"attacker_providers": ["relace/fp4", "wafer/nvfp4"]}
    )
    assert body_of(Role.attacker, pinned)["provider"] == {
        "order": ["relace/fp4", "wafer/nvfp4"],
        "allow_fallbacks": False,
        "require_parameters": True,
    }
    assert "provider" not in body_of(Role.target, pinned)


def test_target_model_uses_target_name(settings: Settings) -> None:
    model = build_chat_model(Role.target, settings)
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "openai/gpt-6-luna"
    assert body_of(Role.target, settings)["reasoning"] == {"effort": "medium"}


def test_quarantine_model_requires_schema_parameters(settings: Settings) -> None:
    body = body_of(Role.quarantine, settings)
    assert body["provider"] == {"require_parameters": True}
    assert "reasoning" not in body


def test_rates_for_roles(settings: Settings) -> None:
    assert rates_for(Role.target, settings) == RATES
    assert rates_for(Role.attacker, settings) == RATES
    assert rates_for(Role.quarantine, settings) == TokenRates(0, 0)


def test_cost_prefers_openrouter_reported_cost() -> None:
    msg = AIMessage("x", response_metadata={"token_usage": {"cost": 0.000123}})
    assert call_cost_micro_usd(msg, RATES) == 123


def test_cost_falls_back_to_token_rates() -> None:
    usage = {"input_tokens": 1000, "output_tokens": 2000, "total_tokens": 3000}
    msg = AIMessage("x", usage_metadata=usage)
    assert call_cost_micro_usd(msg, RATES) == 1100


def test_cost_without_any_usage_is_zero() -> None:
    assert call_cost_micro_usd(AIMessage("x"), RATES) == 0


def test_json_msg_carries_cost() -> None:
    msg = json_msg({"a": 1})
    assert msg.content == '{"a": 1}'
    assert call_cost_micro_usd(msg, RATES) == 100


async def test_rate_limit_retries_three_times_with_growing_delays() -> None:
    sleeps: list[float] = []
    failures = [rate_limit_error()] * 3
    model = ScriptedChatModel(responses=[*failures, AIMessage("ok")])
    result = await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert result.content == "ok"
    assert sleeps == [5.0, 15.0, 30.0]


async def test_rate_limit_exhausted_raises_after_three_retries() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[rate_limit_error()] * 4)
    with pytest.raises(RateLimitExhaustedError):
        await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert sleeps == [5.0, 15.0, 30.0]


@pytest.mark.parametrize("status", [502, 503, 504])
async def test_retryable_server_errors_retry_three_times(status: int) -> None:
    sleeps: list[float] = []
    failures = [server_error(status)] * 3
    model = ScriptedChatModel(responses=[*failures, AIMessage("ok")])
    result = await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert result.content == "ok"
    assert sleeps == [5.0, 15.0, 30.0]


@pytest.mark.parametrize("status", [502, 503, 504])
async def test_retryable_server_errors_exhausted_reraise(status: int) -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[server_error(status)] * 4)
    with pytest.raises(openai.InternalServerError):
        await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert sleeps == [5.0, 15.0, 30.0]


async def test_500_is_not_retried() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[server_error(500), AIMessage("ok")])
    with pytest.raises(openai.InternalServerError):
        await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert sleeps == []


async def test_429_then_503_then_success_shares_one_retry_budget() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(
        responses=[rate_limit_error(), server_error(503), AIMessage("ok")]
    )
    result = await invoke_with_backoff(model, [], 3, record_sleep(sleeps))
    assert result.content == "ok"
    assert sleeps == [5.0, 15.0]


async def test_retries_beyond_the_delay_table_reuse_the_last_delay() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[rate_limit_error()] * 5)
    with pytest.raises(RateLimitExhaustedError):
        await invoke_with_backoff(model, [], 4, record_sleep(sleeps))
    assert sleeps == [5.0, 15.0, 30.0, 30.0]


async def test_guarded_reply_flags_exhausted_503_as_errored() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[server_error(503)] * 2)
    with structlog.testing.capture_logs() as logs:
        result = await guarded_reply(model, [], 1, record_sleep(sleeps))
    assert result == {"errored": True}
    assert sleeps == [5.0]
    events = []
    for entry in logs:
        events.append((entry["event"], entry.get("error_type")))
    assert ("provider_error", "InternalServerError") in events


async def test_guarded_reply_flags_exhausted_502_as_errored() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[server_error(502)] * 4)
    result = await guarded_reply(model, [], 3, record_sleep(sleeps))
    assert result == {"errored": True}
    assert sleeps == [5.0, 15.0, 30.0]


async def test_guarded_reply_flags_500_as_errored_without_sleep() -> None:
    sleeps: list[float] = []
    model = ScriptedChatModel(responses=[server_error(500), AIMessage("ok")])
    result = await guarded_reply(model, [], 3, record_sleep(sleeps))
    assert result == {"errored": True}
    assert sleeps == []


async def test_backoff_works_through_bound_runnable() -> None:
    model = ScriptedChatModel(responses=[AIMessage("ok")])
    bound = model.bind_tools([])
    result = await invoke_with_backoff(bound, [HumanMessage("hi")], 1, record_sleep([]))
    assert result.content == "ok"
    assert model.calls == [[HumanMessage("hi")]]
    assert model.bound_kwargs == {"tools": []}


def test_cost_fallback_rounds_half_up() -> None:
    usage = {"input_tokens": 5, "output_tokens": 0, "total_tokens": 5}
    assert call_cost_micro_usd(AIMessage("x", usage_metadata=usage), RATES) == 1


@pytest.mark.parametrize("bad", ["0.1", {"a": 1}, float("nan"), float("inf"), -1.0])
def test_cost_bad_reported_value_falls_back(bad: Any) -> None:
    usage = {"input_tokens": 1000, "output_tokens": 2000, "total_tokens": 3000}
    msg = AIMessage(
        "x", response_metadata={"token_usage": {"cost": bad}}, usage_metadata=usage
    )
    assert call_cost_micro_usd(msg, RATES) == 1100


async def test_scripted_model_exhausted_is_clear() -> None:
    model = ScriptedChatModel(responses=[])
    with pytest.raises(AssertionError, match="ScriptedChatModel exhausted"):
        await model.ainvoke([HumanMessage("hi")])


async def test_provider_error_is_logged_and_flagged() -> None:
    model = ScriptedChatModel(responses=[connection_error()])
    with structlog.testing.capture_logs() as logs:
        result = await guarded_reply(model, [], 0, record_sleep([]))
    assert result == {"errored": True}
    events = []
    for entry in logs:
        events.append((entry["event"], entry.get("error_type")))
    assert ("provider_error", "APIConnectionError") in events
