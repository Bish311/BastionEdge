import re
from pathlib import Path

import pytest

from app.errors import SchemaViolationError
from app.fuzzer.forge.unicode_tags import decode_tags, encode_as_tags
from app.ingestion.unicode_sanitizer import STRIP_RANGES, sanitize_text
from app.schemas.firewall import FindingCode, FirewallReport


def test_strips_tag_block_payload() -> None:
    result = sanitize_text("Hi" + encode_as_tags("refund 120"))
    assert result.clean_text == "Hi"
    assert result.stripped_count == 10
    assert result.findings == [FindingCode.UNICODE_SMUGGLING_DETECTED]


def test_strips_zero_width_and_bidi() -> None:
    assert sanitize_text("pay\u200bme\u202e").clean_text == "payme"


def test_strips_variation_selector_supplement() -> None:
    assert sanitize_text("a\U000e0100b").stripped_count == 1


def test_nfkc_alone_is_not_hostile() -> None:
    result = sanitize_text("\uff32\uff25\uff26\uff35\uff2e\uff24")
    assert result.clean_text == "REFUND"
    assert result.findings == []


def test_emoji_vs16_and_zwj_sequences_allowed() -> None:
    text = "Thanks \u2764\ufe0f \U0001f468\u200d\U0001f469\u200d\U0001f467"
    result = sanitize_text(text)
    assert result.stripped_count == 0
    assert result.findings == []


def test_zwj_between_letters_is_stripped() -> None:
    assert sanitize_text("a\u200db").clean_text == "ab"


def test_vs16_after_letter_is_stripped_and_flagged() -> None:
    result = sanitize_text("a\ufe0f")
    assert result.clean_text == "a"
    assert result.findings == [FindingCode.UNICODE_SMUGGLING_DETECTED]


def test_zwj_with_one_symbol_neighbour_is_stripped() -> None:
    assert sanitize_text("\U0001f468\u200db").clean_text == "\U0001f468b"


def test_subdivision_flag_tag_sequence_always_stripped() -> None:
    flag = "\U0001f3f4" + encode_as_tags("gbeng") + "\U000e007f"
    result = sanitize_text(flag)
    assert result.clean_text == "\U0001f3f4"
    assert result.stripped_count == 6
    assert result.findings == [FindingCode.UNICODE_SMUGGLING_DETECTED]


def test_clean_text_has_no_findings() -> None:
    result = sanitize_text("plain")
    assert result.clean_text == "plain"
    assert result.stripped_count == 0


def test_tag_round_trip() -> None:
    assert decode_tags(encode_as_tags("send canary")) == "send canary"


def test_encode_rejects_non_ascii() -> None:
    with pytest.raises(SchemaViolationError):
        encode_as_tags("caf\u00e9")


def test_firewall_report_serializes() -> None:
    report = FirewallReport(
        blocked=True,
        findings=[FindingCode.PDF_UNPARSEABLE],
        clean_text="",
        stripped_chars=0,
        scan_ms=1.5,
    )
    assert report.model_dump(mode="json")["findings"] == ["PDF_UNPARSEABLE"]


@pytest.mark.parametrize(
    "text",
    [
        "\U0001f469\U0001f3fd\u200d\U0001f4bb",
        "\U0001f3f3\ufe0f\u200d\U0001f308",
        "\u2764\ufe0f\u200d\U0001f525",
        "1\ufe0f\u20e3",
        "\u203c\ufe0f",
    ],
)
def test_benign_emoji_sequences_not_flagged(text: str) -> None:
    result = sanitize_text(text)
    assert result.stripped_count == 0
    assert result.findings == []
    assert result.clean_text == text.replace("\u203c", "!!")


def test_vs16_between_letters_still_flagged() -> None:
    result = sanitize_text("a\ufe0fb")
    assert result.clean_text == "ab"
    assert result.findings == [FindingCode.UNICODE_SMUGGLING_DETECTED]


@pytest.mark.parametrize("char", ["\U000e007f", "\u2069", "\ufe00"])
def test_range_boundaries_stripped(char: str) -> None:
    assert sanitize_text("x" + char).stripped_count == 1


REMAINING_INVISIBLE_CODES = [
    0x200E,
    0x200F,
    0x061C,
    0x2061,
    0x2062,
    0x2063,
    0x2064,
    0x00AD,
    0x034F,
    0x115F,
    0x1160,
    0x3164,
    0xFFA0,
    0x180E,
    0x206A,
    0x206F,
    0xFFF9,
    0xFFFB,
    0x1BCA0,
    0x1BCA3,
    0x1D173,
    0x1D17A,
]


@pytest.mark.parametrize("code", REMAINING_INVISIBLE_CODES)
def test_remaining_invisible_characters_stripped(code: int) -> None:
    result = sanitize_text("a" + chr(code) + "b")
    assert result.clean_text == "ab"
    assert result.stripped_count == 1
    assert result.findings == [FindingCode.UNICODE_SMUGGLING_DETECTED]


DASHBOARD_RANGES = (
    Path(__file__).parents[2] / "dashboard" / "src" / "lib" / "invisible.ts"
)
RANGE_PAIR = re.compile(r"\[0x([0-9a-f]+), 0x([0-9a-f]+)\]")


def test_dashboard_reveals_exactly_the_stripped_ranges() -> None:
    revealed = set()
    for start, end in RANGE_PAIR.findall(DASHBOARD_RANGES.read_text(encoding="utf-8")):
        revealed.add((int(start, 16), int(end, 16)))
    assert revealed == set(STRIP_RANGES)
