"""Build a self-contained, offline study page with an independent, script-free tutorial."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import re

from tools import first_steps
from veritas.protocol import read_file
from veritas.world import LANGUAGES
from veritas.data import parse_jsonl
from veritas.world.catalog import CATALOG, question
from veritas.world.engine import SAMPLE, build, parse_csv
from .portable import HERE, PAGE, ROOT, core, label_script, script_data
from .hosted import compile_app
from . import evidence, guide, recording

GROUPS = {"nav": 9, "lesson": 22, "setup": 22, "request": 22,
          "analysis": 22, "diagnostics": 15, "errors": 18}

SUPPORT = {
    "cs": "Podpořit na GitHubu", "de": "Auf GitHub unterstützen", "en": "Star on GitHub",
    "es": "Dar una estrella en GitHub", "fr": "Soutenir sur GitHub", "pt": "Apoiar no GitHub",
    "ru": "Поддержать на GitHub", "zh": "在 GitHub 上加星", "ja": "GitHub でスターを付ける",
    "hi": "GitHub पर स्टार दें", "bn": "GitHub-এ স্টার দিন", "id": "Beri bintang di GitHub",
    "ar": "أضف نجمة على GitHub", "ur": "GitHub پر ستارہ دیں",
}


def _support_link(code: str) -> str:
    label = escape(SUPPORT[code])
    return ('<a class="support" href="https://github.com/tomasek98765-sys/veritas-table-bench" '
            f'target="_blank" rel="noopener noreferrer" title="{label}">'
            '<span aria-hidden="true" class="star">★</span>'
            f'<span class="support-label">{label}</span>'
            '<bdi class="support-short" aria-hidden="true">GitHub</bdi></a>')


def interface() -> dict:
    entries, keys = {}, None
    for code in LANGUAGES:
        path = HERE / f"interface/{code}.json"
        tree, = parse_jsonl([read_file(path).decode()], path.name)
        if (set(tree) != set(GROUPS) or any(type(tree[k]) is not dict or len(tree[k]) != n
                                              for k, n in GROUPS.items())):
            raise ValueError(f"{code}: incomplete interface")
        flat = {key: value for group in tree.values() for key, value in group.items()}
        current = {(group, k) for group, items in tree.items() for k in items}
        if len(flat) != sum(GROUPS.values()) or (keys is not None and current != keys):
            raise ValueError(f"{code}: inconsistent interface keys")
        for key, value in flat.items():
            if (not re.fullmatch("[a-z][a-zA-Z_]*", key) or type(value) is not str or not value
                    or value.strip() != value or not value.isprintable() or "\ufffd" in value):
                raise ValueError(f"{code}: unsafe or empty label {key}")
        for field in ("id,label,value,unit", "prompt_sha256", "workspace.json", "Web Crypto"):
            if not any(field in v for v in flat.values()):
                raise ValueError(f"{code}: missing technical term {field}")
        keys = current
        entries[code] = flat
    return entries


def tutorial() -> dict:
    original = first_steps.build()
    table = parse_csv(SAMPLE)
    if table != original["rows"]:
        raise ValueError("the reference tutorial has changed")
    cases = build(table).cases
    lessons = []
    for i, (row, label, _, _) in enumerate(first_steps.EXERCISES):
        query = {"id": row, "label": label}
        aligned = [c for c in cases if c["query"] == query]
        if len(aligned) != len(LANGUAGES) or len({c["group"] for c in aligned}) != 1:
            raise ValueError("unaligned exercise")
        opt = original["lessons"][i]["cs"]["choices"]
        choices = [dict(choice, reply={k: v for k, v in choice["reply"].items() if k != "id"})
                   for choice in opt]
        right, = [c["reply"] for c in choices if c["passed"]]
        for c in aligned:
            expected = {k: v for k, v in c["gold"].items() if k not in ("id", "pair")}
            if (right != expected or question(c["lang"], query) != c["question"]):
                raise ValueError("exercise differs from scoring key")
        lessons.append(dict(query=query, choices=choices))
    return dict(rows=table, lessons=lessons)


def _isolate(text: str) -> str:
    return re.sub(r"(K-\d+|QX\d+|Bříza|Lípa|Dub|Olše|SVP-\d+|\{(?:label|id|row)\}|"
                  r"workspace\.json|prompt_sha256|id,label,value,unit|Q8_0|SmolLM3|Qwen3)",
                  r'<bdi dir="ltr">\1</bdi>', escape(text))


def _response(t: dict, row: dict) -> str:
    label = t[row["status"]]
    if row["value"] is not None:
        label = f'{row["value"]} {row["unit"]}'
    evidence = ", ".join(row["citations"]) or "—"
    return (f'<bdi>{escape(label)}</bdi> · {escape(t["citations"])} '
            f'<bdi dir="ltr">{escape(evidence)}</bdi>')


def _static(code: str, t: dict, lesson: dict, *, hosted: bool = False) -> str:
    lang = CATALOG[code]
    header = ["ID", t["label"], t["value"], t["unit"]]
    out = [f'<details class="paper" id="lang-{code}" lang="{lang["tag"]}" dir="{lang["dir"]}"'
           + (" open" if code == "en" else "") + ">",
           f'<summary id="{code}">{escape(lang["name"])}</summary>',
           f'<h2>{escape(t["title"])}</h2><p>{escape(t["lead"])}</p>',
           '<table><caption>' + escape(t["table"]) + '</caption><thead><tr>',
           "".join('<th scope="col">' + escape(h) + '</th>' for h in header), '</tr></thead><tbody>']
    for row in lesson["rows"]:
        out.append("<tr>" + "".join('<td><bdi>' + escape(v) + '</bdi></td>' for v in row.values()) + "</tr>")
    out.append('</tbody></table>')
    for i, case in enumerate(lesson["lessons"]):
        out.append("<h3>" + _isolate(question(code, case["query"])) + '</h3><ol type="A">')
        for choice in case["choices"]:
            out.append("<li>" + _response(t, choice["reply"]) + "</li>")
        correct, = [r["reply"] for r in case["choices"] if r["passed"]]
        out.append("</ol><details><summary>" + escape(t["solution"]) + "</summary><p>"
                   + _response(t, correct) + "</p><p>" + _isolate(lang["explain"][i]) + "</p></details>")
    link = _support_link(code) if hosted else ""
    out.append("<p>" + escape(t["noscript"]) + "</p><p>" + escape(t["note"]) + "</p>" + link + "</details>")
    return "\n".join(out)


def _policy(kind: str, body: str) -> str:
    key = b64encode(sha256(body.encode()).digest()).decode()
    return f"{kind}-src 'sha256-{key}'"


def page(*, hosted: bool = False, evidence_preview: bool = False) -> bytes:
    ui, lesson = interface(), tutorial()
    order = ("en", *(v for v in LANGUAGES if v != "en"))
    static = "\n".join(_static(c, ui[c], lesson, hosted=hosted) for c in order)
    css = read_file(HERE / "world.css").decode()
    css += read_file(HERE / "recording.css").decode()
    app = read_file(HERE / "app.js").decode()
    app = compile_app(app, lesson, hosted=hosted)
    if hosted:
        css += read_file(HERE / "hosted.css").decode()
    css += read_file(HERE / "report.css").decode()
    css += read_file(HERE / "guide.css").decode()
    css += read_file(HERE / "evidence.css").decode()
    js = '\n'.join(['"use strict";', "(()=>{", core(), "const UI=" + label_script(ui) + ";",
                    "const Tutorial=" + script_data(lesson) + ";", read_file(HERE / "locale.js").decode(),
                    read_file(HERE / "single.js").decode(),
                    recording.script(recording.build()),
                    read_file(HERE / "recording.js").decode(), guide.script(ui),
                    evidence.script(direct=evidence_preview), app, "})();"])
    if "</script" in js.lower() or "</style" in css.lower() or "\r" in css + js:
        raise ValueError("unsafe script or stylesheet")
    policy = "; ".join(("default-src 'none'", "base-uri 'none'", "form-action 'none'",
                        "connect-src 'none'", "object-src 'none'", _policy("script", js), _policy("style", css)))
    return f"""<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<title>Veritas Table Bench · {len(LANGUAGES)}</title>
<style>{css}</style>
</head>
<body>
<div id="app"></div>
<div id="fallback"><header><b>Veritas</b> · Table Bench</header>{static}</div>
<script>{js}</script>
</body>
</html>
""".encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hosted", type=Path, metavar="FILE", help="write the GitHub Pages demo to a new file")
    destination = parser.parse_args().hosted
    if destination is None:
        (ROOT / PAGE).write_bytes(page())
    else:
        data = page(hosted=True)
        with destination.open("xb") as stream:
            stream.write(data)
