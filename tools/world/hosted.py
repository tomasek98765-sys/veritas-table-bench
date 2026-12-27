"""Assemble the public demo, keeping web-only links and controls out of the offline build."""
from __future__ import annotations

import re

from veritas.data import parse_jsonl
from veritas.protocol import read_file
from veritas.world import LANGUAGES
from veritas.world.engine import build
from .board import studies
from .portable import HERE, script_data

FIELDS = set("""
    open title lead prompt paste scope format wrongRow bug public card png sendCard hint single close
    board boardLead study trained constrained plain measure exact passCs passEn grounded unsupported
    invalid method raw evidence how readExact readGround readMissing trainedNote constrainedNote plainNote
    inBrowser cases started signalNote
    feedback subject scoring translation navigation draft link privacy sizeNote pairs
""".split())

# Each hook occurs once in the shared interface and disappears from the offline build.
HOOKS = {
    "local": "WebData.labels[S.ui].inBrowser||",
    "support": "supportLinks[S.ui],",
    "current": "&&!WebDemo.active()",
    "navigate": "WebDemo.leave();\n  ",
    "screen": "if (WebDemo.active()) WebDemo.screen(main);\n  else ",
    "extras": "WebDemo.extras(main,footer);\n  ",
}


def labels() -> dict:
    copy, = parse_jsonl([read_file(HERE / "hosted.json").decode()], "hosted.json")
    if set(copy) != set(LANGUAGES):
        raise ValueError("incomplete hosted language list")
    for code, row in copy.items():
        if type(row) is not dict or set(row) != FIELDS or any(
            type(text) is not str or not text or not text.isprintable()
            or text.strip() != text or "\ufffd" in text for text in row.values()
        ):
            raise ValueError(f"{code}: incomplete hosted labels")
    return copy


def single_cases(lesson: dict) -> dict:
    """Select the tied-value item by query, never by its position in the sorted packet."""
    suite = build(lesson["rows"])
    requests = {r["id"]: r for r in suite.packet.records}
    query = lesson["lessons"][0]["query"]
    cases = {}
    for code in LANGUAGES:
        item, = (c for c in suite.cases if c["lang"] == code and c["query"] == query)
        # Keep the prompt exactly as issued. The answer key stays on the grading side.
        cases[code] = {"item": item, "request": requests[item["id"]]}
    return cases


def compile_app(app: str, lesson: dict, *, hosted: bool) -> str:
    slots = re.findall(r"/\*@(\w+)\*/", app)
    if sorted(slots) != sorted(HOOKS):
        raise ValueError("expected one of each hosted app slot")
    for name, value in HOOKS.items():
        app = app.replace("/*@" + name + "*/", value if hosted else "")
    if not hosted:
        return app
    data = {"labels": labels(), "cases": single_cases(lesson), "studies": studies(),
            "home": "https://tomasek98765-sys.github.io/veritas-table-bench/",
            "repo": "https://github.com/tomasek98765-sys/veritas-table-bench"}
    return "\n".join(("const WebData=" + script_data(data) + ";",
                      read_file(HERE / "card.js").decode(),
                      read_file(HERE / "board.js").decode(),
                      read_file(HERE / "hosted.js").decode(), app))
