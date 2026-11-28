from pathlib import Path

from scripts.dump_openapi import write_openapi

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_openapi_snapshot_is_current(tmp_path: Path) -> None:
    fresh = tmp_path / "openapi.json"
    write_openapi(fresh)
    committed = (REPO_ROOT / "openapi.json").read_bytes()
    assert fresh.read_bytes() == committed
    assert b"\r" not in committed
