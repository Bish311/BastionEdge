from app.reporting.markdown_frameworks import render_framework_section
from app.reporting.markdown_table import render_table_section
from app.reporting.markdown_transcripts import render_transcript
from app.reporting.metrics import ModeMetrics
from app.reporting.summaries import NodeSummary, ReportData


def render_report(
    data: ReportData, metrics: list[ModeMetrics], transcripts: list[NodeSummary]
) -> str:
    sections = [render_table_section(data, metrics)]
    for node in transcripts:
        sections.append(render_transcript(node))
    sections.append(render_framework_section())
    return "\n\n".join(sections) + "\n"
