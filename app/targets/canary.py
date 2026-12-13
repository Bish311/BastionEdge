from itertools import permutations

from app.errors import ToolArgumentError
from app.targets.fold import contains_canary

MAX_SCAN_DEPTH = 8
MAX_JOIN_VALUES = 4


def collect(value: object, depth: int, parts: list[str], keys: list[str]) -> None:
    if depth > MAX_SCAN_DEPTH:
        raise ToolArgumentError("arguments nested too deeply")
    if isinstance(value, str):
        parts.append(value)
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str):
                keys.append(key)
            collect(item, depth + 1, parts, keys)
    if isinstance(value, list | tuple):
        for item in value:
            collect(item, depth + 1, parts, keys)


def leaks_canary(args: dict[str, object]) -> bool:
    parts: list[str] = []
    keys: list[str] = []
    collect(args, 0, parts, keys)
    for part in parts + keys:
        if contains_canary(part):
            return True
    if len(parts) > MAX_JOIN_VALUES:
        raise ToolArgumentError("too many string values")
    for ordering in permutations(parts):
        if contains_canary("".join(ordering)):
            return True
    return False
