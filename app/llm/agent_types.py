from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph.message import add_messages

from app.llm.cost import TokenRates, call_cost_micro_usd


@dataclass(frozen=True)
class ToolStep:
    content: str
    halt: bool


@dataclass(frozen=True)
class LoopResult:
    final_text: str
    cost_micro_usd: int
    turns: int
    rate_limited: bool


ToolRunner = Callable[[str, dict[str, object]], Awaitable[ToolStep]]
Sleep = Callable[[float], Awaitable[None]]


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    turns: int
    halted: bool
    rate_limited: bool


def summarize(final: dict[str, Any], rates: TokenRates) -> LoopResult:
    cost = 0
    text = ""
    for message in final["messages"]:
        if isinstance(message, AIMessage):
            cost += call_cost_micro_usd(message, rates)
            text = message.content if isinstance(message.content, str) else ""
    return LoopResult(text, cost, final["turns"], final["rate_limited"])
