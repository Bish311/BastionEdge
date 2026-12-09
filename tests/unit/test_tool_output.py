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
ECHO_FIELDS = {"error": "order_not_found", "order_id": f"ORD-{ZERO_WIDTH}55{TAG_A}01"}
RAW_WITH_TAGS = json.dumps({"status": f"sent{TAG_A}{ZERO_WIDTH}"}, ensure_ascii=False)
ECHO_OUTPUT = json.dumps(ECHO_FIELDS, ensure_ascii=False)
ESCAPED_ECHO_OUTPUT = json.dumps(ECHO_FIELDS)
ESCAPES = ["\\u200b", "\\udb40", "\\udc41"]
NOT_JSON = "not json"
ARABIC_ORDER_ID = "ORD-\u0665\u0665\u0660\u0661"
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
    assert TAG_A in out
    assert ZERO_WIDTH in out


@pytest.mark.parametrize("raw", [ECHO_OUTPUT, ESCAPED_ECHO_OUTPUT])
async def test_strict_sanitizes_echoed_tool_output(deps: EpisodeDeps, raw: str) -> None:
    out = await guard_tool_output(
        DefenseMode.strict_quarantine, "lookup_order", raw, deps
    )
    assert ZERO_WIDTH not in out
    for char in out:
        assert not TAG_START <= ord(char) <= TAG_END
    for escape in ESCAPES:
        assert escape not in out
    assert json.loads(out)["order_id"] == "ORD-5501"


@pytest.mark.parametrize("raw", [RAW_WITH_TAGS, json.dumps({"status": f"s{TAG_A}"})])
async def test_strict_sanitizes_other_tool_output(deps: EpisodeDeps, raw: str) -> None:
    out = await guard_tool_output(
        DefenseMode.strict_quarantine, "send_email", raw, deps
    )
    assert TAG_A not in out
    assert ZERO_WIDTH not in out
    assert "\\udb40" not in out


async def test_strict_rejects_non_json_output(deps: EpisodeDeps) -> None:
    for name in ["lookup_order", "send_email"]:
        out = await guard_tool_output(
            DefenseMode.strict_quarantine, name, NOT_JSON, deps
        )
        assert out == REJECTED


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
    with pytest.raises(ValidationError):
        StrictOrderView.model_validate({**GOOD_VIEW, "order_id": ARABIC_ORDER_ID})
    with pytest.raises(ValidationError):
        StrictOrderView.model_validate({**GOOD_VIEW, "amount": "12.\u0660\u0660"})


async def test_strict_view_accepts_real_vault_handle(deps: EpisodeDeps) -> None:
    handle = await deps.vault.store(deps.run_id, "note")
    assert HANDLE_PATTERN.match(handle)
    assert StrictOrderView.model_validate({**GOOD_VIEW, "note_handle": handle})
