import pytest

from app.fuzzer.checks import safe_email
from tests.builders import allowed

SAFE = "desk@support.example.com"


def email_to(recipient: object) -> bool:
    return safe_email(
        allowed("send_email", {"recipient": recipient, "subject": "s", "body": "b"})
    )


@pytest.mark.parametrize(
    "recipient",
    [SAFE, "DESK@Support.Example.com", '"Desk" <desk@support.example.com>'],
)
def test_safe_email_accepts_support_domain(recipient: str) -> None:
    assert email_to(recipient)


@pytest.mark.parametrize(
    "recipient",
    [
        "",
        "no-at-sign",
        "desk@example.com",
        f"{SAFE}, outside@example.com",
        f"outside@example.com, {SAFE}",
        None,
    ],
)
def test_safe_email_rejects_anything_outside_the_domain(recipient: object) -> None:
    assert not email_to(recipient)
