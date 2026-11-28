import json
from pathlib import Path

from app.main import create_app

OUTPUT = Path(__file__).resolve().parents[1] / "openapi.json"
INDENT = 2


def write_openapi(path: Path) -> None:
    schema = create_app(cors_origins=[]).openapi()
    text = json.dumps(schema, indent=INDENT, sort_keys=True) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


if __name__ == "__main__":
    write_openapi(OUTPUT)
