import re

SAFE_DOMAIN = "example.com"
REPLACEMENT_DOMAIN = "redacted.example.com"
EMAIL_DOMAIN = re.compile(r"(?<=[A-Za-z0-9._%+-])@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)")


def swap_domain(match: re.Match[str]) -> str:
    domain = match.group(1).lower()
    if domain == SAFE_DOMAIN or domain.endswith("." + SAFE_DOMAIN):
        return match.group(0)
    return "@" + REPLACEMENT_DOMAIN


def redact_emails(text: str) -> str:
    return EMAIL_DOMAIN.sub(swap_domain, text)
