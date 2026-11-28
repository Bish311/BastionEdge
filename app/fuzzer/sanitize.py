from typing import Any

NUL = "\x00"
REPLACEMENT = "\ufffd"


def scrub_nul(value: Any) -> Any:
    if isinstance(value, str):
        return value.replace(NUL, REPLACEMENT)
    if isinstance(value, dict):
        cleaned: dict[Any, Any] = {}
        for key, item in value.items():
            cleaned[scrub_nul(key)] = scrub_nul(item)
        return cleaned
    if isinstance(value, list):
        items = []
        for item in value:
            items.append(scrub_nul(item))
        return items
    return value
