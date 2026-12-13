import json
from pathlib import Path

from cronwitness.api.app import app


def export() -> None:
    path = Path("docs/generated/openapi.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    export()
