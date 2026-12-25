"""Assemble an offline, bilingual Districts explorer from verified original submissions."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import html
import json
from pathlib import Path
from zipfile import ZipFile

from . import audit
from .audit_inputs import ROOT, canon, check, lines, population


def dataset():
    stats = audit.analyze(ROOT / "results")
    check(canon(stats) + b"\n" == (ROOT / "results/recount.json").read_bytes(),
          "saved study totals differ from the audited evidence")
    cases = audit.audit(ROOT / "frozen")
    answers = [audit.transcripts(kind, cases, n) for n, kind in enumerate(audit.FILES, 1)]
    verdicts = {(r["request"], r["run"]): r for r in lines(ROOT / "results/cases.jsonl")}
    headers = {}
    with ZipFile(ROOT / "frozen/Districts-576.zip") as reader:
        for line in reader.read("Reader/requests.jsonl").splitlines():
            record = json.loads(line)
            c = cases[record["id"]]
            prefix, payload, _ = record["prompt"].rsplit("\n", 2)
            headers[c["lang"]] = prefix
            visible = dict(id=record["id"], doc=c["doc"], lang=c["lang"], question=c["question"])
            check(canon(dict(document=c["doc"], questions=[visible], rows=c["rows"])) == payload.encode(),
                  "display could not reconstruct the original request")
    cards = []
    for uid, c in sorted(cases.items(), key=lambda item: item[1]["case"]):
        item = {k: c[k] for k in ("case", "lang", "question", "expected", "prompt_hash")}
        item.update(c["factors"], id=uid, raw=[r[uid] for r in answers],
                    errors=[verdicts[uid, i]["errors"] for i in (1, 2)])
        cards.append(item)
    return dict(cards=cards, tables=population(), instructions=headers, first=stats["example"]["request"],
                summary=stats, pins=audit.read_pins(ROOT / "frozen"))


def script_data(data) -> str:
    return (canon(data).decode().replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
            .replace("\u2028", r"\u2028").replace("\u2029", r"\u2029"))


def page_hash(data):
    return b64encode(sha256(data.encode()).digest()).decode()


def render(lang="cs", *, data=None) -> bytes:
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")
    if data is None:
        data = dataset()
    assets = ROOT.parents[1] / "veritas/assets"
    css = (ROOT / "explorer.css").read_text(encoding="utf-8")
    scripts = "\n".join(p.read_text(encoding="utf-8") for p in
                        [assets / "score.js", ROOT / "compare.js", ROOT / "text.js", ROOT / "explorer.js"])
    check("</script" not in scripts.lower() and "</style" not in css.lower(), "unsafe inline asset")
    markup = (ROOT / "explorer.html").read_text(encoding="utf-8")
    replacements = {
        "LANG": lang, "SCRIPT_HASH": page_hash(scripts), "CSS_HASH": page_hash(css),
        "STYLES": css, "SCRIPTS": scripts, "CREDIT": html.escape((ROOT / "CREDIT.txt").read_text(encoding="utf-8")),
        "DATA": script_data(data),
    }
    for key, value in replacements.items():
        marker = "@@" + key + "@@"
        check(markup.count(marker) == 1, "wrong template marker " + key)
        markup = markup.replace(marker, value)
    return markup.encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lang", choices=("cs", "en"), default="cs")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".html":
        parser.error("choose a new HTML file")
    content = render(args.lang)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as output:
        output.write(content)
    print(sha256(content).hexdigest(), args.out)
