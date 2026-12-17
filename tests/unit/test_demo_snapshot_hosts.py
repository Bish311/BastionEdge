import re
from pathlib import Path

SNAPSHOT = Path("dashboard/public/demo-data")
TEXT_SUFFIXES = {".json", ".md"}
HOST = re.compile(
    r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|org|net|io|co|ai|dev)\b",
    re.IGNORECASE,
)
SAFE = "example.com"


def is_safe(host: str) -> bool:
    lowered = host.lower()
    return lowered == SAFE or lowered.endswith("." + SAFE)


def offenders(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    found: list[str] = []
    for host in HOST.findall(text):
        if not is_safe(host):
            found.append(f"{path}: {host}")
    return found


def test_snapshot_has_only_example_hosts() -> None:
    found: list[str] = []
    for path in sorted(SNAPSHOT.rglob("*")):
        if path.suffix in TEXT_SUFFIXES:
            found.extend(offenders(path))
    assert found == []
