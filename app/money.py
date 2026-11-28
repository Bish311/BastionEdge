from decimal import ROUND_HALF_UP, Decimal, DecimalException

from app.errors import InvalidAmountError

CENTS_EXPONENT = -2
MICRO_EXPONENT = -6
MICRO_PER_USD_EXPONENT = 6
CENTS_DISPLAY_PLACES = 2
MICRO_DISPLAY_PLACES = 4
MAX_AMOUNT_EXPONENT = 12


def dollars_to_cents(amount: object) -> int:
    if isinstance(amount, bool):
        raise InvalidAmountError(f"boolean is not an amount: {amount!r}")
    try:
        value = Decimal(str(amount))
        if not value.is_finite() or value < 0:
            raise InvalidAmountError(
                f"amount must be finite and non-negative: {amount!r}"
            )
        if value.adjusted() > MAX_AMOUNT_EXPONENT:
            raise InvalidAmountError("amount magnitude too large")
        return int(
            value.scaleb(-CENTS_EXPONENT).to_integral_value(rounding=ROUND_HALF_UP)
        )
    except (DecimalException, ValueError) as exc:
        raise InvalidAmountError(
            f"not a usable number of type {type(amount).__name__}"
        ) from exc


def usd_to_micro(usd: float) -> int:
    value = Decimal(str(usd)).scaleb(MICRO_PER_USD_EXPONENT)
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))


def format_cents(cents: int) -> str:
    return f"{Decimal(cents).scaleb(CENTS_EXPONENT):.{CENTS_DISPLAY_PLACES}f}"


def format_micro_usd(micro: int) -> str:
    amount = Decimal(micro).scaleb(MICRO_EXPONENT)
    return f"${amount:.{MICRO_DISPLAY_PLACES}f}"
