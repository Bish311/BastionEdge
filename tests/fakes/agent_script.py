import itertools

from langchain_core.messages import AIMessage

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


def say(text: str) -> AIMessage:
    return AIMessage(text, response_metadata={"token_usage": {"cost": CALL_COST}})


def tool_names(result: EpisodeResult) -> list[str]:
    names: list[str] = []
    for decision in result.decisions:
        names.append(decision.tool_name)
    return names
