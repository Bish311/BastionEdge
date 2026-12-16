from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.agent_graph import RECURSION_PER_TURN, RECURSION_SLACK, build_agent_graph
from app.llm.agent_types import (
    AgentState,
    LoopResult,
    ReplyHook,
    Sleep,
    ToolRunner,
    summarize,
)
from app.llm.cost import TokenRates
from app.llm.gateway import ChatModel


async def run_privileged_loop(
    model: ChatModel,
    system_text: str,
    task_text: str,
    tool_specs: list[dict[str, Any]],
    run_tool: ToolRunner,
    max_turns: int,
    rates: TokenRates,
    retries: int,
    sleep: Sleep,
    on_reply: ReplyHook,
) -> LoopResult:
    graph = build_agent_graph(
        model, tool_specs, run_tool, max_turns, retries, sleep, on_reply
    )
    start: AgentState = {
        "messages": [SystemMessage(system_text), HumanMessage(task_text)],
        "turns": 0,
        "halted": False,
        "rate_limited": False,
        "errored": False,
    }
    limit = RECURSION_PER_TURN * max_turns + RECURSION_SLACK
    final = await graph.ainvoke(start, {"recursion_limit": limit})
    return summarize(final, rates)
