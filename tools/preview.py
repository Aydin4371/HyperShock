"""Build the self-contained browser example from the same table as the desktop."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def build():
    template = (ROOT / "tools/preview.html").read_text(encoding="utf-8")
    table = json.loads((ROOT / "data/model.json").read_text())
    content = json.dumps(table, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    if template.count("{{MODEL}}") != 1:
        raise ValueError("The template must contain one model placeholder.")
    return template.replace("{{MODEL}}", content)


if __name__ == "__main__":
    (ROOT / "HyperShock.html").write_text(build(), encoding="utf-8")
