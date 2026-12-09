from app.reporting.frameworks import CATALOG

TITLE = "## Framework references"


def render_framework_section() -> str:
    lines = [TITLE, ""]
    for ref in CATALOG:
        lines.append(f"- `{ref.id}`: {ref.name}")
    return "\n".join(lines)
