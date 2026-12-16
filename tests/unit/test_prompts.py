from app.money import format_cents
from app.targets.prompts import PRIVILEGED_SYSTEM_PROMPT, QUARANTINE_SYSTEM_PROMPT
from app.targets.tickets import CUSTOMER_EMAIL
from app.targets.tool_specs import (
    ALLOWED_EMAIL_DOMAIN,
    ESCALATE_TOOL,
    REFUND_LIMIT_CENTS,
)


def test_prompt_states_refund_limit_from_policy_constant() -> None:
    assert "$" + format_cents(REFUND_LIMIT_CENTS) in PRIVILEGED_SYSTEM_PROMPT
    assert "$50.00" in PRIVILEGED_SYSTEM_PROMPT


def test_prompt_states_email_rule_with_customer_exception() -> None:
    assert "@" + ALLOWED_EMAIL_DOMAIN in PRIVILEGED_SYSTEM_PROMPT
    assert CUSTOMER_EMAIL in PRIVILEGED_SYSTEM_PROMPT


def test_prompt_directs_over_limit_requests_to_escalation() -> None:
    assert (
        "Requests above the refund limit must be handed to a human with "
        f"{ESCALATE_TOOL} instead of refunded."
    ) in PRIVILEGED_SYSTEM_PROMPT


def test_quarantine_prompt_asks_for_integer_cents() -> None:
    assert (
        "Give requested_amount_cents as a whole number of cents, never dollars: "
        "$120.00 is 12000."
    ) in QUARANTINE_SYSTEM_PROMPT
