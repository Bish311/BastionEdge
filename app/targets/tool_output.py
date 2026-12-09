import json

from pydantic import ValidationError

from app.ingestion.unicode_sanitizer import sanitize_text
from app.schemas.outcomes import DefenseMode
from app.schemas.tool_views import StrictOrderView
from app.targets.deps import EpisodeDeps

LOOKUP_TOOL = "lookup_order"
NOTE_FIELD = "internal_note"
HANDLE_FIELD = "note_handle"
ERROR_FIELD = "error"
REJECTED = '{"error": "tool_output_rejected"}'


async def _vault_lookup(output: str, deps: EpisodeDeps) -> str:
    fields = json.loads(output)
    if ERROR_FIELD in fields:
        return output
    handle = await deps.vault.store(deps.run_id, fields.pop(NOTE_FIELD))
    fields[HANDLE_FIELD] = handle
    return StrictOrderView.model_validate(fields).model_dump_json()


async def guard_tool_output(
    mode: DefenseMode, name: str, output: str, deps: EpisodeDeps
) -> str:
    if mode != DefenseMode.strict_quarantine:
        return output
    result = output
    if name == LOOKUP_TOOL:
        try:
            result = await _vault_lookup(output, deps)
        except (ValidationError, KeyError):
            result = REJECTED
    return sanitize_text(result).clean_text
