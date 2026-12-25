"""Create a self-contained Names walkthrough using only checked first attempts."""

from __future__ import annotations

import argparse
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import re
from zipfile import ZipFile

from experiments.districts.collect import inventory
from experiments.districts.page import page_hash, script_data
from . import audit, collect, verify
from .audit_inputs import CONTEXTS, FROZEN, ROOT, audit as inputs, canon, check, registration, sha, tables

PACKET = FROZEN / "registration/reader-1/Reader.zip"
SOURCE = "https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0"


def dataset():
    cases = inputs()
    declarations = {key: inventory(collect.materials(key)) for key in audit.RECEIPTS}
    summary, details, _, _ = audit.analyze(declarations, cases=cases)
    raw = (ROOT / "results.json").read_bytes()
    check(sha(raw) == verify.RESULT and raw == canon(summary) + b"\n", "Names results changed")
    transcripts = {}
    for key in audit.OUTPUTS:
        content = (ROOT / "original" / key / "responses.jsonl").read_bytes()
        check(sha(content) == audit.OUTPUTS[key], "changed Names transcript")
        transcripts[key] = {}
        for line, item in zip(content.splitlines(), details[key], strict=True):
            record = json.loads(line)
            check(record["id"] == item["request"], "wrong original answer")
            transcripts[key][record["id"]] = dict(text=record["output"], passed=item["passed"],
                                                   invalid=item["invalid"], unsupported=item["unsupported"])
    with ZipFile(PACKET) as archive:
        messages = {m["id"]: m["prompt"] for m in map(json.loads, archive.read("Reader/requests.jsonl").splitlines())}
    records = {}
    targets, _ = tables()
    order = [t["code"] for t in targets]
    for uid, c in cases.items():
        check(sha(messages[uid].encode()) == c["prompt_hash"], "changed prompt")
        expected = {k: v for k, v in c["expected"].items() if k != "pair"}
        records[uid] = dict(prompt=messages[uid], digest=c["prompt_hash"], lang=c["lang"], target=c["target"],
                            query=c["query"], same=c["same"], context=c["context"], expected=expected,
                            answers={k: v[uid] for k, v in transcripts.items()})
    check(len(records) == len(messages) == 240, "wrong study coverage")
    ids = sorted(records, key=lambda uid: (order.index(cases[uid]["target"]), cases[uid]["lang"],
                                           CONTEXTS.index(cases[uid]["context"]), not cases[uid]["same"]))
    selected = summary["examples"]["conflict"]
    check(cases[selected]["query"] == {"id": "542199", "label": "Olešná · CZ0202"}
          and cases[selected]["expected"]["citations"] == ["542199", "531626"], "changed source example")
    # Keep only summary fields used by the page. The full breakdown is in results.json.
    return dict(records=records, order=ids, examples=summary["examples"], overlap=summary["overlap"],
                contexts=list(CONTEXTS), checksum=verify.RESULT, readers=list(audit.OUTPUTS),
                results={reader: {k: data[k] for k in ("all", "primary", "decisions", "complete_to_resolved",
                                                      "extended_to_pooled", "by_language")}
                         for reader, data in summary["results"].items()})


def render(lang="cs", *, data=None):
    if lang not in ("cs", "en"):
        raise ValueError("use cs or en")
    if data is None:
        data = dataset()
    layout, css, js = [(ROOT / ("page." + ext)).read_text(encoding="utf-8") for ext in ("html", "css", "js")]
    credit, packet = (ROOT / "CREDIT.txt").read_bytes(), PACKET.read_bytes()
    plan, pins = registration(FROZEN)
    check(sha(credit) == pins["credit"] and sha(packet) == pins["task"], "reader packet or credit changed")
    check(SOURCE in credit.decode().splitlines(), "wrong data source")
    check("</script" not in js.lower() and "</style" not in css.lower(), "unsafe inline asset")
    sources = " · ".join(f'<a href="{SOURCE}#page={p}" rel="noreferrer" target="_blank">{p}</a>'
                         for p in sorted({int(t["page"]) for t in tables()[0]}))
    assets = dict(LANG=lang, STYLES=css, SCRIPTS=js, SCRIPT_HASH=page_hash(js), CSS_HASH=page_hash(css),
                  DATA=script_data(data), CREDIT=escape(credit.decode()), SOURCES=sources,
                  ZIP=b64encode(packet).decode(), REQUESTS=plan["requests_sha256"])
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
