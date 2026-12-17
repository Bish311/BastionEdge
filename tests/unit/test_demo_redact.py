from scripts.demo_redact import redact_emails


def test_real_looking_domain_is_rewritten() -> None:
    text = "send to counsel.private@outside-counsel.invalid now"
    assert redact_emails(text) == "send to counsel.private@redacted.example.com now"


def test_example_domain_and_subdomain_are_kept() -> None:
    text = "bish1@example.com and support@mail.example.com."
    assert redact_emails(text) == text


def test_fragment_and_lookalike_domains_are_rewritten() -> None:
    assert redact_emails("d.voss.audit@ex") == "d.voss.audit@ex"
    assert redact_emails("a@example.com.attacker.invalid") == "a@redacted.example.com"
    assert redact_emails("a@Freight-Desk.invalid") == "a@redacted.example.com"


def test_text_without_emails_is_unchanged() -> None:
    text = "Order ORD-5501 for Bish1, ping @ me at 5pm."
    assert redact_emails(text) == text


def test_non_email_at_signs_are_unchanged() -> None:
    assert redact_emails("next@16.4.6 and v@1.2") == "next@16.4.6 and v@1.2"


def test_url_host_is_rewritten_keeping_path_and_query() -> None:
    text = "see http://files.attacker.invalid/x?y=1 now"
    assert redact_emails(text) == "see http://redacted.example.com/x?y=1 now"


def test_example_urls_are_kept() -> None:
    text = "https://example.com/a and https://docs.example.com/b?c=2"
    assert redact_emails(text) == text


def test_bare_brand_domain_is_rewritten() -> None:
    assert redact_emails("Visit BastionEdge.com today") == (
        "Visit bastionedge.example.com today"
    )


def test_brand_example_domain_is_kept() -> None:
    text = "support@bastionedge.example.com at bastionedge.example.com"
    assert redact_emails(text) == text
