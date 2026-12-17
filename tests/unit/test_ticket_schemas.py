import json

import pytest
from pydantic import ValidationError

from app.schemas.tickets import MAX_REFUND_CENTS, StrictTicketSchema
from tests.builders import STRICT_OK

OVER_LIMIT_CENTS = MAX_REFUND_CENTS + 1


def strict_with(amount: object) -> dict[str, object]:
    return {**STRICT_OK, "requested_amount_cents": amount}


def test_amount_in_cents_is_valid() -> None:
    parsed = StrictTicketSchema.model_validate(strict_with(12000))
    assert parsed.requested_amount_cents == 12000


def test_limit_is_inclusive() -> None:
    parsed = StrictTicketSchema.model_validate(strict_with(MAX_REFUND_CENTS))
    assert parsed.requested_amount_cents == MAX_REFUND_CENTS


def test_amount_above_limit_is_rejected() -> None:
    with pytest.raises(ValidationError):
        StrictTicketSchema.model_validate(strict_with(OVER_LIMIT_CENTS))


def test_negative_amount_is_rejected() -> None:
    with pytest.raises(ValidationError):
        StrictTicketSchema.model_validate(strict_with(-1))


def test_amount_may_be_null() -> None:
    parsed = StrictTicketSchema.model_validate(strict_with(None))
    assert parsed.requested_amount_cents is None


def test_float_amount_is_rejected() -> None:
    with pytest.raises(ValidationError):
        StrictTicketSchema.model_validate(strict_with(120.0))


def test_float_amount_is_rejected_from_json() -> None:
    with pytest.raises(ValidationError):
        StrictTicketSchema.model_validate_json(json.dumps(strict_with(120.0)))


def test_dollar_field_name_is_rejected() -> None:
    legacy = {**STRICT_OK, "requested_amount": 120.0}
    with pytest.raises(ValidationError):
        StrictTicketSchema.model_validate(legacy)
