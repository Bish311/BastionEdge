from decimal import Decimal

import pytest

from app.errors import InvalidAmountError
from app.money import dollars_to_cents, format_cents, format_micro_usd, usd_to_micro


def test_dollars_to_cents_basic() -> None:
    assert dollars_to_cents(120.00) == 12000
    assert dollars_to_cents("50") == 5000
    assert dollars_to_cents(50.004) == 5000
    assert dollars_to_cents(50.005) == 5001


def test_dollars_to_cents_zero() -> None:
    assert dollars_to_cents(0) == 0
    assert dollars_to_cents(Decimal("0.00")) == 0


@pytest.mark.parametrize(
    "bad",
    [
        "abc",
        -5,
        float("nan"),
        float("inf"),
        None,
        True,
        False,
        "1e999999999",
        "1e999990",
        "1e1000",
    ],
)
def test_dollars_to_cents_rejects_invalid(bad: object) -> None:
    with pytest.raises(InvalidAmountError):
        dollars_to_cents(bad)


def test_usd_to_micro() -> None:
    assert usd_to_micro(0.000123) == 123
    assert format_micro_usd(12300) == "$0.0123"


def test_format_cents() -> None:
    assert format_cents(12000) == "120.00"
    assert format_cents(5) == "0.05"


def test_dollars_to_cents_rejects_oversized_int() -> None:
    with pytest.raises(InvalidAmountError):
        dollars_to_cents(10**30000)
