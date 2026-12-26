"""One HTML file that works without a server and without the internet."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path

from flood_decision.film_data import film_data


def write_report(path: Path) -> Path:
    page = files("flood_decision").joinpath("page.html").read_text("utf-8")
    data = json.dumps(film_data(), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page.replace("/*DATA*/null", data), "utf-8")
    return path
