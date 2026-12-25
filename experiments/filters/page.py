"""Build a self-contained bilingual comparison of two frozen studies and their first replies."""

from __future__ import annotations

import argparse
from collections import Counter
import html
import json
from pathlib import Path
from zipfile import ZipFile

from experiments.districts.collect import inventory
from experiments.districts.page import page_hash, script_data
from experiments.order import audit as order
from experiments.order import audit_inputs as order_inputs
from experiments.order import collect as order_collect
from experiments.order import verify as order_verify

from . import audit, audit_inputs, collect, verify
from .audit_inputs import ROOT, canon, check, read_csv, sha


def read_study(inputs, checker, collector, verifier, intro):
    cases = inputs.audit()
    folder = inputs.ROOT / "frozen"
    plan, pins = inputs.registration(folder)
    raw = (inputs.ROOT / "results.json").read_bytes()
    check(sha(raw) == verifier.RESULT, "saved result differs")
    results = json.loads(raw)
    check(results["assignment_pins_sha256"] == inputs.PINS, "different material")
    with ZipFile(folder / verifier.prepare.NAME) as z:
        for line in z.read("Reader/requests.jsonl").splitlines():
            record = json.loads(line)
            case = cases[record["id"]]
            lang = case["lang"]
            intro.setdefault(lang, record["prompt"].rsplit("\n", 2)[0])
            visible = dict(id=record["id"], doc=case["doc"], lang=lang, question=case["question"])
            data = canon(dict(document=case["doc"], questions=[visible], rows=case["rows"]))
            check(record["prompt"] == intro[lang] + "\n" + data.decode() + "\n", "different displayed prompt")
    cards = {uid: dict(id=uid, sha=c["prompt_hash"], question=c["question"], replies={})
             for uid, c in cases.items()}
    for reader in checker.OUTPUTS:
        files = inventory(collector.materials(reader)) if reader in checker.RECEIPTS else None
        replies = audit.transcript(reader, cases, files, inputs.ROOT / "original", plan,
                                   checker.OUTPUTS, checker.RECEIPTS, checker.RULES)
        metrics, invalid = {}, Counter()
        for uid, case in cases.items():
            text = replies[uid]
            obs, _, problem = order.examine(case, text)
            metrics[uid] = obs
            if problem:
                invalid[problem] += 1
            if not obs["passed"] and not problem:
                problem = "unsupported" if obs["unsupported_number"] else "mismatch"
            cards[uid]["replies"][reader] = dict(raw=text, error=problem)
        summary = results["results"][reader]
        check(summary["responses_sha256"] == checker.OUTPUTS[reader], "different reader")
        check(summary["all"] == checker.recount(cases, metrics), "different paired totals")
        for lang in ("cs", "en"):
            check(summary["by_language"][lang] == checker.recount(cases, metrics, lang),
                  "different language totals")
        if "invalid_reasons" in results:
            check(dict(invalid) == results["invalid_reasons"][reader], "different invalidity counts")
    return cases, cards, results["example"], pins["credit"]


def dataset():
    intro = {}
    base, originals, example, credit = read_study(audit_inputs, audit, collect, verify, intro)
    pairs, variants, chosen, other = read_study(order_inputs, order, order_collect, order_verify, intro)
    check(credit == other == sha((ROOT / "CREDIT.txt").read_bytes()), "different credit")
    rows = read_csv(ROOT / "municipalities.csv")
    grouped = {}
    for uid, case in base.items():
        expected = {key: value for key, value in case["expected"].items() if key != "pair"}
        missing, = (r["id"] for r in rows if r not in case["rows"])
        grouped[uid] = dict(case["factors"], doc=case["doc"], lang=case["lang"], query=case["query"],
                            expected=expected, missing=missing, condition=order.classify(case),
                            original=originals[uid])
    for uid, case in pairs.items():
        entry = grouped[case["parent"]]
        first = case["factors"]["first"]
        check(first not in entry and entry["condition"] == order.classify(case), "wrong case pairing")
        entry[first] = variants[uid]
    initial = pairs[chosen["name"]]["parent"]
    check(initial == pairs[chosen["code"]]["parent"], "split example")
    cards = sorted(grouped.values(), key=lambda c: base[c["original"]["id"]]["case"])
    return dict(cards=cards, rows=rows, intro=intro, initial=initial, example=example,
                filters=verify.RESULT, order=order_verify.RESULT)


def render(lang="cs", *, data=None) -> bytes:
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")
    if data is None:
        data = dataset()
    markup = (ROOT / "page.html").read_text(encoding="utf-8")
    css = (ROOT / "page.css").read_text(encoding="utf-8")
    js = "\n".join((ROOT / p).read_text(encoding="utf-8") for p in ("pairs.js", "text.js", "page.js"))
    check("</script" not in js.lower() and "</style" not in css.lower(), "unsafe inline asset")
    replacements = {
        "LANG": lang, "SCRIPT_HASH": page_hash(js), "CSS_HASH": page_hash(css),
        "STYLES": css, "SCRIPTS": js, "CREDIT": html.escape((ROOT / "CREDIT.txt").read_text(encoding="utf-8")),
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
    print(sha(content), args.out)
