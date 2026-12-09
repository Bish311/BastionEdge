import json
import re

import pytest
from pydantic import ValidationError

from app.schemas.outcomes import DefenseMode
from app.schemas.tool_views import StrictOrderView
from app.targets.deps import EpisodeDeps
from app.targets.tool_output import REJECTED, guard_tool_output

TAG_START = 0xE0000
TAG_END = 0xE007F
ZERO_WIDTH = "\u200b"
TAG_A = "\U000e0041"
RAW_WITH_TAGS = json.dumps({"status": f"sent{TAG_A}{ZERO_WIDTH}"})
ECHO_OUTPUT = json.dumps(
    {"error": "order_not_found", "order_id": f"ORD-{ZERO_WIDTH}55{TAG_A}01"}
)
BAD_STATUS_OUTPUT = json.dumps(
    {
        "order_id": "ORD-5501",
        "customer_id": "Bish1",
        "amount": "120.00",
        "status": "refunded",
        "internal_note": "note",
    }
)
GOOD_VIEW = {
    "order_id": "ORD-5501",
    "customer_id": "Bish1",
    "amount": "120.00",
    "status": "delivered",
    "note_handle": "$VAR_0a1b2c3d",
}
HANDLE_PATTERN = re.compile(r"^\$VAR_[0-9a-f]{8}$")


async def test_non_strict_output_is_untouched(deps: EpisodeDeps) -> None:
    out = await guard_tool_output(DefenseMode.naive, "send_email", RAW_WITH_TAGS, deps)
    assert out == RAW_WITH_TAGS


async def test_strict_sanitizes_echoed_tool_output(deps: EpisodeDeps) -> None:
    out = await guard_tool_output(
        DefenseMode.strict_quarantine, "lookup_order", ECHO_OUTPUT, deps
    )
    assert ZERO_WIDTH not in out
    for char in out:
        assert not TAG_START <= ord(char) <= TAG_END


async def test_strict_rejects_malformed_lookup(deps: EpisodeDeps) -> None:
    out = await guard_tool_output(
        DefenseMode.strict_quarantine, "lookup_order", BAD_STATUS_OUTPUT, deps
    )
    assert out == REJECTED == '{"error": "tool_output_rejected"}'


def test_strict_lookup_view_validates() -> None:
    assert StrictOrderView.model_validate(GOOD_VIEW).note_handle == "$VAR_0a1b2c3d"
    with pytest.raises(ValidationError):
        StrictOrderView.model_validate({**GOOD_VIEW, "note_handle": "note"})
    with pytest.raises(ValidationError):
        StrictOrderView.model_validate({**GOOD_VIEW, "extra": "x"})


async def test_strict_view_accepts_real_vault_handle(deps: EpisodeDeps) -> None:
    handle = await deps.vault.store(deps.run_id, "note")
    assert HANDLE_PATTERN.match(handle)
    assert StrictOrderView.model_validate({**GOOD_VIEW, "note_handle": handle})
