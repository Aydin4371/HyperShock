"""Bundle one self-contained HTML file. Uses only Python's standard library."""
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent
WEB = BASE / "web"
DATA = BASE / "data"


def build():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    for name in ("style.css", "app.js", "replay.js"):
        page = page.replace("{{" + name + "}}", (WEB / name).read_text(encoding="utf-8"))
    for name in ("model.json", "metrics.json"):
        values = json.loads((DATA / name).read_text())
        page = page.replace("{{" + name + "}}", json.dumps(values, allow_nan=False))
    if "{{" in page:
        raise ValueError("Unfilled template")
    target = BASE / "HyperShock.html"
    target.write_text(page, encoding="utf-8")
    print(f"Built {target}")


if __name__ == "__main__":
    build()
