import argparse
import shutil
from datetime import UTC, datetime
from operator import itemgetter
from pathlib import Path
from typing import Any

import httpx

from scripts.demo_compare import mode_rows
from scripts.demo_scans import write_json, write_scans, write_text

OUT_DIR = Path(__file__).resolve().parents[1] / "dashboard" / "public" / "demo-data"
LIST_LIMIT = 200


def get(
    client: httpx.Client, path: str, params: dict[str, Any] | None = None
) -> httpx.Response:
    response = client.get(path, params=params)
    response.raise_for_status()
    return response


def keep_suites(client: httpx.Client, wanted: list[str]) -> list[dict[str, Any]]:
    kept = []
    for suite in get(client, "/api/v1/benchmarks").json():
        if suite["id"] in wanted:
            kept.append(suite)
    return kept


def fetch_runs(client: httpx.Client, suite_ids: list[str]) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for suite_id in suite_ids:
        params = {"suite_id": suite_id, "limit": LIST_LIMIT}
        runs.extend(get(client, "/api/v1/runs", params).json())
    return runs


def write_reports(client: httpx.Client, out_dir: Path, suite_ids: list[str]) -> None:
    for suite_id in suite_ids:
        base = f"/api/v1/benchmarks/{suite_id}/report"
        write_json(
            out_dir / "reports" / f"{suite_id}.json", get(client, base + ".json").json()
        )
        write_text(out_dir / "reports" / f"{suite_id}.md", get(client, base).text)


def export(
    client: httpx.Client,
    out_dir: Path,
    v1_ids: list[str],
    v2_ids: list[str],
    now: datetime,
) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    suite_ids = v1_ids + v2_ids
    write_json(out_dir / "suites.json", keep_suites(client, suite_ids))
    write_reports(client, out_dir, suite_ids)
    v1_runs = fetch_runs(client, v1_ids)
    v2_runs = fetch_runs(client, v2_ids)
    runs = sorted(v1_runs + v2_runs, key=itemgetter("created_at"), reverse=True)
    write_json(out_dir / "runs.json", runs)
    for item in runs:
        detail = get(client, f"/api/v1/runs/{item['id']}").json()
        write_json(out_dir / "runs" / f"{item['id']}.json", detail)
    write_scans(client, out_dir)
    write_json(out_dir / "compare.json", mode_rows(v1_runs, v2_runs))
    manifest = {
        "exported_at": now.isoformat(),
        "v1_suite_ids": v1_ids,
        "v2_suite_ids": v2_ids,
    }
    write_json(out_dir / "manifest.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--v1", required=True)
    parser.add_argument("--v2", required=True)
    args = parser.parse_args()
    with httpx.Client(base_url=args.api, timeout=60) as client:
        export(
            client, OUT_DIR, args.v1.split(","), args.v2.split(","), datetime.now(UTC)
        )


if __name__ == "__main__":
    main()
