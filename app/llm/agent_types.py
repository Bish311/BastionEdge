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
    errored: bool


ToolRunner = Callable[[str, dict[str, object]], Awaitable[ToolStep]]
Sleep = Callable[[float], Awaitable[None]]
ReplyHook = Callable[[str], None]


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    turns: int
    halted: bool
    rate_limited: bool
    errored: bool


def message_text(message: AIMessage) -> str:
    if isinstance(message.content, str):
        return message.content
    parts: list[str] = []
    for block in message.content:
        if isinstance(block, str):
            parts.append(block)
        elif block.get("type") == "text":
            parts.append(str(block.get("text", "")))
    return "".join(parts)


def summarize(final: dict[str, Any], rates: TokenRates) -> LoopResult:
    cost = 0
    texts: list[str] = []
    for message in final["messages"]:
        if isinstance(message, AIMessage):
            cost += call_cost_micro_usd(message, rates)
            texts.append(message_text(message))
    last = texts[-1] if texts else ""
    return LoopResult(
        last, cost, final["turns"], final["rate_limited"], final["errored"]
    )
