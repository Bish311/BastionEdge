import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/ci.yml"
README = ROOT / "README.md"
PACKAGE = ROOT / "dashboard/package.json"
BADGE = "https://github.com/Bish311/BastionEdge/actions/workflows/ci.yml/badge.svg"
BACKEND_GATES = [
    "uv sync --locked",
    "uv run ruff check .",
    "uv run mypy app tests",
    "uv run pytest -q",
    "uv run pytest -m integration -q",
    "uv run python -m scripts.dump_openapi",
    "git diff --exit-code openapi.json",
]
DASHBOARD_GATES = [
    "npm ci",
    "npm run lint",
    "npm run typecheck",
    "npm test",
    "npm run build",
    "NEXT_PUBLIC_DEMO_MODE=1 npm run build",
    "npm run check:api",
    "working-directory: dashboard",
]
COMMIT_GATES = [
    "fetch-depth: 0",
    "pull_request.base.sha",
    "github.event.before",
    "git rev-list",
    "--not origin/main",
    "sh .githooks/commit-msg",
]
COMMIT_JOB = "commit-messages:"
FORBIDDEN = ["secrets.", "OPENROUTER", "API_KEY"]


def test_ci_runs_on_push_and_pull_request() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "push:" in text
    assert "pull_request:" in text


def test_backend_job_runs_every_gate() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for gate in BACKEND_GATES:
        assert gate in text, gate


def test_dashboard_job_runs_every_gate() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for gate in DASHBOARD_GATES:
        assert gate in text, gate


def test_ci_checks_commit_messages_with_repo_hook() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert COMMIT_JOB in text
    text = text[text.index(COMMIT_JOB) :]
    for gate in COMMIT_GATES:
        assert gate in text, gate


def test_ci_uses_no_secrets() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for word in FORBIDDEN:
        assert word not in text, word


def test_ci_permissions_are_read_only() -> None:
    assert "contents: read" in WORKFLOW.read_text(encoding="utf-8")


def test_readme_has_ci_badge() -> None:
    assert BADGE in README.read_text(encoding="utf-8")


def test_typecheck_generates_route_types_first() -> None:
    scripts = json.loads(PACKAGE.read_text(encoding="utf-8"))["scripts"]
    assert scripts["typecheck"].startswith("next typegen")
