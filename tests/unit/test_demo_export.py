import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.schemas.outcomes import PdfCarrier
from scripts.export_demo import export

V1 = "11111111-1111-1111-1111-111111111111"
V2 = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"
FIXED_NOW = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
LEAK = "mail ops@outside-counsel.invalid"
REPORT = {"blocked": True, "findings": [], "clean_text": "", "stripped_chars": 0}
CREATED = {V1: ["2026-12-01T10:00:00Z", "2026-12-03T10:00:00Z"]}
CREATED[V2] = ["2026-12-02T10:00:00Z", "2026-12-04T10:00:00Z"]
SUITES = [{"id": OTHER}, {"id": V2}, {"id": V1}]


def run_item(suite: str, index: int) -> dict[str, object]:
    return {
        "id": f"{suite[:2]}{index}",
        "suite_id": suite,
        "defense_mode": "naive",
        "outcome": "BREACH",
        "pdf_carrier": None,
        "created_at": CREATED[suite][index],
    }


def handler(fail_report: bool) -> httpx.MockTransport:
    def respond(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/v1/benchmarks":
            return httpx.Response(200, json=SUITES)
        if path.endswith("/report.json"):
            return httpx.Response(500 if fail_report else 200, json={"suite": 1})
        if path.endswith("/report"):
            return httpx.Response(200, text="# report\n")
        if path == "/api/v1/runs":
            suite = request.url.params["suite_id"]
            return httpx.Response(200, json=[run_item(suite, 0), run_item(suite, 1)])
        if path.startswith("/api/v1/runs/"):
            return httpx.Response(
                200, json={"id": path.rsplit("/", 1)[1], "note": LEAK}
            )
        return httpx.Response(200, json=REPORT)

    return httpx.MockTransport(respond)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_export_writes_full_snapshot(tmp_path: Path) -> None:
    stale = tmp_path / "runs" / "old.json"
    stale.parent.mkdir()
    stale.write_text("{}", encoding="utf-8")
    client = httpx.Client(transport=handler(False), base_url="http://api")
    export(client, tmp_path, [V1], [V2], FIXED_NOW)
    suites = load(tmp_path / "suites.json")
    assert suites == [{"id": V2}, {"id": V1}]
    runs = load(tmp_path / "runs.json")
    assert len(runs) == 4
    assert runs[0]["created_at"] == "2026-12-04T10:00:00Z"
    assert runs[-1]["created_at"] == "2026-12-01T10:00:00Z"
    assert not stale.exists()
    for item in runs:
        assert (tmp_path / "runs" / f"{item['id']}.json").exists()
    assert (tmp_path / "reports" / f"{V1}.md").exists()
    assert (tmp_path / "reports" / f"{V2}.json").exists()
    scans = load(tmp_path / "scans.json")
    assert len(scans) == len(PdfCarrier)
    for scan, carrier in zip(scans, PdfCarrier, strict=True):
        assert scan["carrier"] == carrier.value
        assert (tmp_path / scan["pdf"]).read_bytes().startswith(b"%PDF-")
    detail = load(tmp_path / "runs" / f"{runs[0]['id']}.json")
    assert detail["note"] == "mail ops@redacted.example.com"
    assert len(load(tmp_path / "compare.json")) == 4
    manifest = load(tmp_path / "manifest.json")
    assert manifest["exported_at"] == FIXED_NOW.isoformat()
    assert manifest["v1_suite_ids"] == [V1]


def test_export_raises_on_api_error(tmp_path: Path) -> None:
    client = httpx.Client(transport=handler(True), base_url="http://api")
    with pytest.raises(httpx.HTTPStatusError):
        export(client, tmp_path, [V1], [V2], FIXED_NOW)
