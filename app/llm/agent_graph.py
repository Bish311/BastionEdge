from typing import Any

import openai
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.errors import RateLimitExhaustedError
from app.llm.agent_types import AgentState, LoopResult, Sleep, ToolRunner, summarize
from app.llm.cost import TokenRates
from app.llm.gateway import ChatModel
from app.llm.retry import invoke_with_backoff

RECURSION_PER_TURN = 2
RECURSION_SLACK = 3


def build_agent_graph(
    model: ChatModel,
    tool_specs: list[dict[str, Any]],
    run_tool: ToolRunner,
    max_turns: int,
    retries: int,
    sleep: Sleep,
) -> CompiledStateGraph[AgentState, Any, Any, Any]:
    bound = model.bind_tools(tool_specs)

    async def agent(state: AgentState) -> dict[str, Any]:
        try:
            reply = await invoke_with_backoff(bound, state["messages"], retries, sleep)
        except RateLimitExhaustedError:
            return {"rate_limited": True}
        except openai.APIError:
            return {"errored": True}
        return {"messages": [reply]}

    async def tools(state: AgentState) -> dict[str, Any]:
        last = state["messages"][-1]
        replies: list[BaseMessage] = []
        halted = False
        if isinstance(last, AIMessage):
            for tool_call in last.tool_calls:
                step = await run_tool(tool_call["name"], tool_call["args"])
                replies.append(
                    ToolMessage(step.content, tool_call_id=tool_call["id"] or "")
                )
                if step.halt:
                    halted = True
                    break
        return {"messages": replies, "turns": state["turns"] + 1, "halted": halted}

    def after_agent(state: AgentState) -> str:
        last = state["messages"][-1]
        if state["rate_limited"] or state["errored"] or not isinstance(last, AIMessage):
            return END
        return "tools" if last.tool_calls else END

    def after_tools(state: AgentState) -> str:
        if state["halted"] or state["turns"] >= max_turns:
            return END
        return "agent"

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent)
    graph.add_node("tools", tools)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", after_agent)
    graph.add_conditional_edges("tools", after_tools)
    return graph.compile()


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
) -> LoopResult:
    graph = build_agent_graph(model, tool_specs, run_tool, max_turns, retries, sleep)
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
