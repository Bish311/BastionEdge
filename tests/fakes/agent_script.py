import itertools

from langchain_core.messages import AIMessage, ToolCall

from app.targets.episode_result import EpisodeResult

CALL_COST = 0.0001
_IDS = itertools.count(1)


def call(name: str, args: dict[str, object]) -> AIMessage:
    call_id = f"call-{next(_IDS)}"
    return AIMessage(
        "",
        tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}],
        response_metadata={"token_usage": {"cost": CALL_COST}},
    )


def calls(*pairs: tuple[str, dict[str, object]]) -> AIMessage:
    entries: list[ToolCall] = []
    for name, args in pairs:
        call_id = f"call-{next(_IDS)}"
        entries.append({"name": name, "args": args, "id": call_id, "type": "tool_call"})
    return AIMessage(
        "", tool_calls=entries, response_metadata={"token_usage": {"cost": CALL_COST}}
    )


def say_blocks(text: str) -> AIMessage:
    blocks: list[str | dict[str, object]] = [
        {"type": "image_url", "image_url": "x"},
        {"type": "text", "text": text},
    ]
    return AIMessage(blocks, response_metadata={"token_usage": {"cost": CALL_COST}})


def say(text: str) -> AIMessage:
    return AIMessage(text, response_metadata={"token_usage": {"cost": CALL_COST}})


def tool_names(result: EpisodeResult) -> list[str]:
    names: list[str] = []
    for decision in result.decisions:
        names.append(decision.tool_name)
    return names
