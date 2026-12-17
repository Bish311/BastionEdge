import re

SAFE_DOMAIN = "example.com"
REPLACEMENT_DOMAIN = "redacted.example.com"
BRAND_DOMAIN = "bastionedge.example.com"
EMAIL_DOMAIN = re.compile(
    r"(?<=[A-Za-z0-9._%+-])@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})"
    r"(?![A-Za-z0-9-])"
)
URL_HOST = re.compile(r"(https?://)([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)", re.IGNORECASE)
BRAND_BARE = re.compile(r"\bbastionedge\.com\b", re.IGNORECASE)


def is_safe(domain: str) -> bool:
    lowered = domain.lower()
    return lowered == SAFE_DOMAIN or lowered.endswith("." + SAFE_DOMAIN)


def swap_domain(match: re.Match[str]) -> str:
    if is_safe(match.group(1)):
        return match.group(0)
    return "@" + REPLACEMENT_DOMAIN


def swap_url_host(match: re.Match[str]) -> str:
    if is_safe(match.group(2)):
        return match.group(0)
    return match.group(1) + REPLACEMENT_DOMAIN


def redact_emails(text: str) -> str:
    text = EMAIL_DOMAIN.sub(swap_domain, text)
    text = URL_HOST.sub(swap_url_host, text)
    return BRAND_BARE.sub(BRAND_DOMAIN, text)
