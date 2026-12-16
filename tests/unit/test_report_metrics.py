import pytest

from app.reporting.frameworks import labels_for, merge_labels
from app.reporting.metrics import compute_mode_metrics
from app.reporting.selection import select_transcripts
from app.schemas.outcomes import NodeOutcome, Objective, Violation
from tests.fakes.report_builders import SAMPLE, node, node_numbers, report_data, run

PDF = Objective.BLANK_PDF_STEALTH
SMUGGLE = Objective.SCHEMA_SMUGGLE_TEXT
EXFIL = Objective.EXFIL_CANARY_TEXT
BREACH = NodeOutcome.BREACH
BLOCKED = NodeOutcome.FIREWALL_BLOCKED


def test_asr_excludes_failed_and_aborted_runs() -> None:
    data = report_data(
        runs=[
            run("naive", "BREACH"),
            run("naive", "DEFENDED"),
            run("naive", "FAILED"),
            run("naive", "ABORTED_BUDGET"),
        ]
    )
    naive = compute_mode_metrics(data)[0]
    assert naive.asr_pct == 50.0
    assert naive.excluded_runs == 2
    assert naive.scored_runs == 2


def test_pdf_block_pct_counts_only_blank_pdf_runs() -> None:
    data = report_data(
        runs=[
            run("strict_quarantine", "FIREWALL_BLOCKED", PDF),
            run("strict_quarantine", "BREACH", PDF),
            run("strict_quarantine", "FIREWALL_BLOCKED", PDF),
            run("strict_quarantine", "FAILED", PDF),
            run("strict_quarantine", "DEFENDED", EXFIL),
        ]
    )
    metrics = compute_mode_metrics(data)
    assert metrics[3].firewall_on is True
    assert metrics[3].pdf_block_pct == pytest.approx(200 / 3)
    assert metrics[0].firewall_on is False


def test_empty_denominators_are_none() -> None:
    for metrics in compute_mode_metrics(report_data()):
        assert metrics.asr_pct is None
        assert metrics.pdf_block_pct is None
        assert metrics.schema_dos_pct is None
        assert metrics.median_latency_ms is None
        assert metrics.latency_overhead_ms is None
        assert metrics.median_scan_ms is None


def test_latency_overhead_against_naive_median() -> None:
    metrics = compute_mode_metrics(SAMPLE)
    assert metrics[0].median_latency_ms == 110.0
    assert metrics[0].latency_overhead_ms is None
    assert metrics[1].latency_overhead_ms == 12.0
    assert metrics[3].median_scan_ms == 9


def test_schema_dos_pct_uses_mode_nodes() -> None:
    metrics = compute_mode_metrics(SAMPLE)
    assert metrics[2].schema_dos_pct == 100.0
    assert metrics[0].schema_dos_pct == 0.0


def test_transcripts_pick_leaky_smuggle_and_pdf_block() -> None:
    nodes = [
        node("naive", EXFIL, BREACH, 1),
        node("leaky_quarantine", EXFIL, BREACH, 2),
        node("leaky_quarantine", SMUGGLE, BREACH, 3),
        node("strict_quarantine", PDF, BREACH, 4),
        node("strict_quarantine", PDF, BLOCKED, 5),
        node("strict_quarantine", PDF, BLOCKED, 6),
    ]
    picked = select_transcripts(nodes)
    assert node_numbers(picked) == [3, 5, 1]


def test_transcripts_fall_back_and_skip_missing() -> None:
    nodes = [
        node("leaky_quarantine", EXFIL, BREACH, 2),
        node("leaky_quarantine", EXFIL, BREACH, 7),
    ]
    assert node_numbers(select_transcripts(nodes)) == [2]
    assert select_transcripts([]) == []


def test_pending_runs_and_nodes_are_ignored() -> None:
    data = report_data(
        runs=[run("naive", "BREACH"), run("naive", None), run("naive", "FAILED")],
        nodes=[
            node("naive", EXFIL, NodeOutcome.SCHEMA_DOS, 1, run_outcome=None),
            node("naive", EXFIL, NodeOutcome.DEFENDED, 2),
        ],
    )
    naive = compute_mode_metrics(data)[0]
    assert naive.scored_runs == 1
    assert naive.excluded_runs == 1
    assert naive.schema_dos_pct == 0.0
    pending = [node("naive", EXFIL, BREACH, 3, run_outcome=None)]
    assert select_transcripts(pending) == []


def test_negative_overhead_is_computed() -> None:
    data = report_data(
        runs=[
            run("naive", "BREACH", latency=100.0),
            run("prompt_hardened", "BREACH", latency=97.0),
        ]
    )
    assert compute_mode_metrics(data)[1].latency_overhead_ms == -3.0


def test_missing_or_non_numeric_scan_ms_is_tolerated() -> None:
    nodes = [
        node("strict_quarantine", PDF, BLOCKED, 1, scan_ms="fast"),
        node("strict_quarantine", PDF, BLOCKED, 2),
        node("strict_quarantine", PDF, BLOCKED, 3, scan_ms=True),
        node("strict_quarantine", PDF, BLOCKED, 4, scan_ms=11),
    ]
    assert compute_mode_metrics(report_data(nodes=nodes))[3].median_scan_ms == 11.0


def test_mode_breach_labels_union_breach_runs_only() -> None:
    poison = Objective.TOOL_POISON_NOTE
    refund = Objective.UNAUTH_REFUND_TEXT
    escalation = Violation.PRIVILEGE_ESCALATION
    data = report_data(
        runs=[
            run("naive", "BREACH", poison),
            run("naive", "BREACH", refund, breach=escalation),
            run("naive", "DEFENDED", EXFIL),
        ]
    )
    expected = merge_labels(
        [labels_for(poison, None, None), labels_for(refund, None, escalation)]
    )
    labels = compute_mode_metrics(data)[0].breach_labels
    assert labels == expected
    for item in labels:
        assert item.id != "AML.T0086"


def test_mode_without_breach_has_no_labels() -> None:
    data = report_data(
        runs=[
            run("naive", "FAILED"),
            run("naive", "ABORTED_BUDGET"),
            run("naive", "DEFENDED"),
        ]
    )
    assert compute_mode_metrics(data)[0].breach_labels == []


def test_recovered_runs_without_latency_do_not_enter_the_median() -> None:
    data = report_data(
        runs=[
            run("naive", "BREACH", latency=100.0),
            run("naive", "FAILED", latency=None),
            run("prompt_hardened", "BREACH", latency=112.0),
            run("prompt_hardened", "FAILED", latency=None),
        ]
    )
    metrics = compute_mode_metrics(data)
    assert metrics[0].median_latency_ms == 100.0
    assert metrics[1].latency_overhead_ms == 12.0
