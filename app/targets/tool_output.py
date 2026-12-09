import json

from app.ingestion.unicode_sanitizer import sanitize_text
from app.schemas.outcomes import DefenseMode
from app.schemas.tool_views import StrictOrderView
from app.targets.deps import EpisodeDeps

LOOKUP_TOOL = "lookup_order"
NOTE_FIELD = "internal_note"
HANDLE_FIELD = "note_handle"
ERROR_FIELD = "error"
NOT_OBJECT = "tool output is not a JSON object"
REJECTED = '{"error": "tool_output_rejected"}'


async def _vault_lookup(
    fields: dict[str, object], deps: EpisodeDeps
) -> dict[str, object]:
    handle = await deps.vault.store(deps.run_id, str(fields.pop(NOTE_FIELD)))
    fields[HANDLE_FIELD] = handle
    return StrictOrderView.model_validate(fields).model_dump()


async def _strict_fields(
    name: str, output: str, deps: EpisodeDeps
) -> dict[str, object]:
    fields = json.loads(output)
    if not isinstance(fields, dict):
        raise TypeError(NOT_OBJECT)
    if name != LOOKUP_TOOL or ERROR_FIELD in fields:
        return fields
    return await _vault_lookup(fields, deps)


async def guard_tool_output(
    mode: DefenseMode, name: str, output: str, deps: EpisodeDeps
) -> str:
    if mode != DefenseMode.strict_quarantine:
        return output
    try:
        fields = await _strict_fields(name, output, deps)
    except (ValueError, KeyError, TypeError):
        return REJECTED
    cleaned: dict[str, object] = {}
    for key, value in fields.items():
        if isinstance(value, str):
            value = sanitize_text(value).clean_text
        cleaned[key] = value
    return json.dumps(cleaned)
