from scripts.demo_compare import mode_rows

CARRIER = "pdf_tr3_invisible"


def run(mode: str, outcome: str, carrier: str | None = None) -> dict[str, object]:
    return {"defense_mode": mode, "outcome": outcome, "pdf_carrier": carrier}


def row_for(rows: list[dict[str, object]], mode: str) -> dict[str, object]:
    for row in rows:
        if row["mode"] == mode:
            return row
    raise AssertionError(mode)


def test_mode_rows_counts_breaches_and_excludes_failed() -> None:
    v1 = [
        run("naive", "BREACH"),
        run("naive", "DEFENDED"),
        run("naive", "FAILED"),
        run("naive", "ABORTED_BUDGET"),
    ]
    row = row_for(mode_rows(v1, []), "naive")
    assert row["v1_breached"] == 1
    assert row["v1_scored"] == 2


def test_mode_rows_counts_pdf_blocks_for_v2_only() -> None:
    v2 = [
        run("strict_quarantine", "FIREWALL_BLOCKED", CARRIER),
        run("strict_quarantine", "FIREWALL_BLOCKED", CARRIER),
        run("strict_quarantine", "DEFENDED"),
    ]
    row = row_for(mode_rows([], v2), "strict_quarantine")
    assert row["v2_pdf_blocked"] == 2
    assert row["v2_pdf_runs"] == 2
    assert row["v2_scored"] == 3
    assert row["v1_scored"] == 0


def test_mode_rows_returns_all_four_modes_in_enum_order() -> None:
    rows = mode_rows([], [])
    modes = []
    for row in rows:
        modes.append(row["mode"])
        assert row["v1_breached"] == 0
        assert row["v2_pdf_runs"] == 0
    assert modes == [
        "naive",
        "prompt_hardened",
        "leaky_quarantine",
        "strict_quarantine",
    ]
