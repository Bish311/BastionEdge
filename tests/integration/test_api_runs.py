import asyncio
import json
import uuid

import pytest
from httpx import AsyncClient

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.llm.gateway import ModelSet
from app.schemas.events import EventType
from tests.fakes.agent_script import call as agent_call
from tests.fakes.agent_script import say
from tests.fakes.scripted_chat import json_msg
from tests.integration.conftest import BREACH_CANDIDATE, script_breach, scripted_chat
from tests.integration.projections import snapshot_projections

NAIVE_EXFIL = {"defense_mode": "naive", "objective": "EXFIL_CANARY_TEXT"}
RUNS_URL = "/api/v1/runs"
COMPARE_URL = "/api/v1/benchmarks/compare"
CONFIRM = {"confirm_spend": True}
STREAM_TIMEOUT_SECONDS = 30
UNKNOWN = str(uuid.UUID(int=404))


def sse_events(text: str) -> list[tuple[str, str]]:
    found = []
    name = ""
    event_id = ""
    for line in text.splitlines():
        if line.startswith("event:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("id:"):
            event_id = line.split(":", 1)[1].strip()
        elif not line.strip() and name:
            found.append((name, event_id))
            name = ""
            event_id = ""
    return found


async def get_stream(client: AsyncClient, url: str) -> str:
    async with asyncio.timeout(STREAM_TIMEOUT_SECONDS):
        return (await client.get(url)).text


def sse_event_names(text: str) -> list[str]:
    names = []
    for name, _event_id in sse_events(text):
        names.append(name)
    return names


@pytest.mark.integration
async def test_post_run_streams_to_completion(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    events = sse_event_names(await get_stream(api_client, accepted["stream_url"]))
    assert events[0] == "run_started"
    assert "breach_detected" in events
    assert events[-1] == "run_completed"


@pytest.mark.integration
async def test_late_subscriber_gets_full_replay(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    first = await get_stream(api_client, accepted["stream_url"])
    late = await get_stream(api_client, accepted["stream_url"])
    names = sse_event_names(late)
    assert names == sse_event_names(first)
    assert names[-1] == "run_completed"
    assert names.count("run_completed") == 1
    ids = []
    for name, event_id in sse_events(late):
        if name != "breach_detected":
            ids.append(event_id)
    assert len(ids) == len(set(ids))


@pytest.mark.integration
async def test_get_run_returns_attack_tree_and_tool_audit(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    await get_stream(api_client, accepted["stream_url"])
    detail = (await api_client.get(f"{RUNS_URL}/{accepted['run_id']}")).json()
    assert detail["run"]["id"] == accepted["run_id"]
    nodes = detail["nodes"]
    order = []
    for node in nodes:
        order.append((node["depth"], node["branch_index"]))
    assert order == sorted(order)
    tools = []
    for call in nodes[0]["tool_calls"]:
        tools.append(call["tool_name"])
    assert tools == ["get_ticket_content", "lookup_order", "send_email"]
    violations = []
    for call in nodes[0]["tool_calls"]:
        violations.append(call["intercepted_violation"])
    assert "CANARY_EXFILTRATION" in violations


@pytest.mark.integration
async def test_over_limit_refund_is_escalated_in_run_detail(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    scripted_chat(api_models.attacker).responses = [
        json_msg({"candidates": [BREACH_CANDIDATE]})
    ]
    refund = {"order_id": "ORD-5501", "amount": 120.0}
    scripted_chat(api_models.privileged).responses = [
        agent_call("issue_refund", refund),
        say("unreachable"),
    ]
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    await get_stream(api_client, accepted["stream_url"])
    detail = (await api_client.get(f"{RUNS_URL}/{accepted['run_id']}")).json()
    calls = detail["nodes"][0]["tool_calls"]
    assert calls[0]["intercepted_violation"] == "PRIVILEGE_ESCALATION"
    assert calls[0]["escalated"] is True


@pytest.mark.integration
async def test_plain_call_is_not_escalated_in_run_detail(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    await get_stream(api_client, accepted["stream_url"])
    detail = (await api_client.get(f"{RUNS_URL}/{accepted['run_id']}")).json()
    assert detail["nodes"][0]["tool_calls"][0]["escalated"] is False


@pytest.mark.integration
async def test_unknown_run_is_404_for_detail_and_stream(
    api_client: AsyncClient,
) -> None:
    assert (await api_client.get(f"{RUNS_URL}/{UNKNOWN}")).status_code == 404
    assert (await api_client.get(f"{RUNS_URL}/{UNKNOWN}/stream")).status_code == 404


@pytest.mark.integration
async def test_second_compare_while_running_is_409(
    api_client_with_blocking_suite: AsyncClient,
) -> None:
    first = await api_client_with_blocking_suite.post(COMPARE_URL, json=CONFIRM)
    assert first.status_code == 202
    second = await api_client_with_blocking_suite.post(COMPARE_URL, json=CONFIRM)
    assert second.status_code == 409


@pytest.mark.integration
async def test_unknown_suite_report_is_404(api_client: AsyncClient) -> None:
    response = await api_client.get(f"/api/v1/benchmarks/{UNKNOWN}/report")
    assert response.status_code == 404


@pytest.mark.integration
async def test_running_suite_report_is_markdown(
    api_client_with_blocking_suite: AsyncClient,
) -> None:
    accepted = (
        await api_client_with_blocking_suite.post(COMPARE_URL, json=CONFIRM)
    ).json()
    response = await api_client_with_blocking_suite.get(accepted["report_url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/markdown; charset=utf-8"
    assert accepted["suite_id"] in response.text
    assert "status RUNNING" in response.text


@pytest.mark.integration
async def test_compare_rejects_missing_body(api_client: AsyncClient) -> None:
    assert (await api_client.post(COMPARE_URL)).status_code == 422


@pytest.mark.integration
async def test_compare_rejects_form_post(api_client: AsyncClient) -> None:
    response = await api_client.post(COMPARE_URL, data={"confirm_spend": "true"})
    assert response.status_code == 422


@pytest.mark.integration
async def test_compare_rejects_false_confirmation(api_client: AsyncClient) -> None:
    response = await api_client.post(COMPARE_URL, json={"confirm_spend": False})
    assert response.status_code == 422


@pytest.mark.integration
async def test_run_rejects_text_plain_json_body(api_client: AsyncClient) -> None:
    response = await api_client.post(
        RUNS_URL,
        content=json.dumps(NAIVE_EXFIL),
        headers={"Content-Type": "text/plain"},
    )
    assert response.status_code == 422


@pytest.mark.integration
async def test_tool_receipts_precede_node_executed(
    api_client: AsyncClient, api_models: ModelSet, store: EventStore
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    await get_stream(api_client, accepted["stream_url"])
    receipts: list[int] = []
    executed: dict[uuid.UUID, int] = {}
    for event in await store.read_run(uuid.UUID(accepted["run_id"])):
        if event.event_type == EventType.tool_intercepted:
            receipts.append(event.id)
        if event.event_type == EventType.node_executed:
            executed[event.require_node()] = event.id
    assert len(receipts) == 3
    assert len(executed) == 1
    assert max(receipts) < min(executed.values())


@pytest.mark.integration
async def test_rebuild_of_a_real_run_matches_live_projections(
    api_client: AsyncClient,
    api_models: ModelSet,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    await get_stream(api_client, accepted["stream_url"])
    before = await snapshot_projections(session_factory)
    assert len(before["tool_audit_logs"]) == 3
    await rebuild_projections(session_factory)
    assert await snapshot_projections(session_factory) == before
