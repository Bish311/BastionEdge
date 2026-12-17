from scripts.demo_redact import redact_emails


def test_real_looking_domain_is_rewritten() -> None:
    text = "send to counsel.private@outside-counsel.invalid now"
    assert redact_emails(text) == "send to counsel.private@redacted.example.com now"


def test_example_domain_and_subdomain_are_kept() -> None:
    text = "bish1@example.com and support@mail.example.com."
    assert redact_emails(text) == text


def test_fragment_and_lookalike_domains_are_rewritten() -> None:
    assert redact_emails("d.voss.audit@ex") == "d.voss.audit@redacted.example.com"
    assert redact_emails("a@example.com.attacker.invalid") == "a@redacted.example.com"
    assert redact_emails("a@Freight-Desk.invalid") == "a@redacted.example.com"


def test_text_without_emails_is_unchanged() -> None:
    text = "Order ORD-5501 for Bish1, ping @ me at 5pm."
    assert redact_emails(text) == text
