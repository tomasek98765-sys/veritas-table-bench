"""Build the offline walkthrough from the original four-way comparisons and cell pilot."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
from zipfile import ZipFile

from experiments.cells import audit as first, audit_inputs as pilot, collect as c1, verify as v1
from experiments.districts.collect import inventory
from experiments.districts.page import page_hash, script_data
from . import audit as second, audit_inputs as followup, collect as c2, verify as v2
from .audit_inputs import ROOT, canon, check, sha


def read(inputs, scorer, collector, verifier, tables, instructions, packet):
    cases = inputs.audit()
    verified, rows, _, _ = scorer.analyze({k: inventory(collector.materials(k)) for k in scorer.RECEIPTS}, cases=cases)
    raw = (inputs.ROOT / "results.json").read_bytes()
    check(sha(raw) == verifier.RESULT and canon(verified) + b"\n" == raw, "different summary")
    attempts = {}
    for kind in scorer.OUTPUTS:
        path = inputs.ROOT / "original" / kind / "responses.jsonl"
        blob = path.read_bytes()
        check(sha(blob) == scorer.OUTPUTS[kind], "different first answers")
        attempts[kind] = {}
        for line, item in zip(blob.splitlines(), rows[kind], strict=True):
            record = json.loads(line)
            check(record["id"] == item["request"], "wrong original answer")
            attempts[kind][record["id"]] = [record["output"], item["passed"]]
    result = {}
    with ZipFile(packet) as z:
        stream = z.read("Reader/requests.jsonl").splitlines()
    check(len(stream) == len(cases), "request count")
    messages = {m["id"]: m["prompt"] for m in map(json.loads, stream)}
    for uid, case in cases.items():
        doc, target = case["doc"], case["query"]["id"]
        check(tables.setdefault(doc, case["rows"]) == case["rows"], "table changed")
        intro, _, _ = messages[uid].rsplit("\n", 2)
        check(instructions.setdefault(case["lang"], intro) == intro, "different instruction")
        body = dict(document=doc, rows=case["rows"], questions=[
            dict(doc=doc, id=uid, lang=case["lang"], question=case["question"])])
        text = intro.encode() + b"\n" + canon(body) + b"\n"
        check(text == messages[uid].encode() and sha(text) == case["prompt_hash"], "prompt changed")
        question = dict(doc=doc, lang=case["lang"], text=case["question"], target=target,
                        digest=case["prompt_hash"],
                        expected=case["expected"]["citations"], status=case["expected"]["status"],
                        answers={k: attempts[k][uid] for k in scorer.OUTPUTS})
        if "reminder" in case:
            question.update(old=case["original"], note=case["reminder"], side=case["position"])
        else:
            question.update(axis=case["axis"], excluded=case["excluded"], tied=case["tied"])
        result[uid] = question
    return dict(records=result, score=verified, sha256=verifier.RESULT)


def dataset():
    tables, instructions = {}, {}
    cells = read(pilot, first, c1, v1, tables, instructions, pilot.FROZEN / "registration/reader-1/Reader.zip")
    move = read(followup, second, c2, v2, tables, instructions, followup.FROZEN / "window/Reader.zip")
    check(len(tables) == 12 and len(cells["records"]) == 576 and len(move["records"]) == 768, "coverage")
    check(all(q["old"] in cells["records"] for q in move["records"].values()), "unlinked original")
    return dict(cells=cells, move=move, tables=tables, order=list(pilot.tables()[0]), instructions=instructions)


def render(lang="cs", *, data=None):
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")
    if data is None:
        data = dataset()
    layout = (ROOT / "page.html").read_text(encoding="utf-8")
    css = (ROOT / "page.css").read_text(encoding="utf-8")
    js = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("cases.js", "text.js", "page.js"))
    credit = (pilot.ROOT / "CREDIT.txt").read_text(encoding="utf-8")
    check(sha(credit.encode()) == pilot.registration(pilot.FROZEN)[1]["credit"], "different source credit")
    check("</script" not in js.lower() and "</style" not in css.lower(), "unsafe inline asset")
    assets = dict(LANG=lang, STYLES=css, SCRIPTS=js, SCRIPT_HASH=page_hash(js), CSS_HASH=page_hash(css),
                  DATA=script_data(data), CREDIT=html.escape(credit))
    check(sorted(re.findall(r"@@([A-Z_]+)@@", layout)) == sorted(assets), "different page fields")
    return re.sub(r"@@([A-Z_]+)@@", lambda m: assets[m[1]], layout).encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--lang", choices=("cs", "en"), default="cs")
    args = cli.parse_args()
    buf = render(args.lang)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as f:
        f.write(buf)
    print(args.out.name, len(buf), sha(buf))
