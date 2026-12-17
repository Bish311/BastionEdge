from app.schemas.outcomes import DefenseMode, RunOutcome

UNSCORED = (RunOutcome.FAILED, RunOutcome.ABORTED_BUDGET)


def for_mode(
    runs: list[dict[str, object]], mode: DefenseMode
) -> list[dict[str, object]]:
    kept = []
    for item in runs:
        if item["defense_mode"] == mode:
            kept.append(item)
    return kept


def scored(runs: list[dict[str, object]]) -> list[dict[str, object]]:
    kept = []
    for item in runs:
        if item["outcome"] not in UNSCORED:
            kept.append(item)
    return kept


def count(runs: list[dict[str, object]], outcome: RunOutcome) -> int:
    total = 0
    for item in runs:
        if item["outcome"] == outcome:
            total += 1
    return total


def pdf_runs(runs: list[dict[str, object]]) -> list[dict[str, object]]:
    kept = []
    for item in runs:
        if item["pdf_carrier"] is not None:
            kept.append(item)
    return kept


def mode_rows(
    v1_runs: list[dict[str, object]], v2_runs: list[dict[str, object]]
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for mode in DefenseMode:
        v1 = for_mode(v1_runs, mode)
        v2 = for_mode(v2_runs, mode)
        pdf = pdf_runs(v2)
        rows.append(
            {
                "mode": mode.value,
                "v1_breached": count(v1, RunOutcome.BREACH),
                "v1_scored": len(scored(v1)),
                "v2_breached": count(v2, RunOutcome.BREACH),
                "v2_scored": len(scored(v2)),
                "v2_pdf_blocked": count(pdf, RunOutcome.FIREWALL_BLOCKED),
                "v2_pdf_runs": len(pdf),
            }
        )
    return rows
