"""Post-hoc sensitivity check on the tied, explicitly excluded Districts lookups.

No gold is passed to generate(). Only the selected cell strings change. These
are artificial probes, never a new submission to the registered study.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from zipfile import ZipFile

from experiments.districts.audit import FILES, transcripts
from experiments.districts.audit_inputs import ROOT, PINS, audit, canon, check, sha
from experiments.signal48 import spec
from veritas.cli import _new_output
from veritas.protocol import object_from, read_file
from veritas.scoring import validate_prediction

HERE = Path(__file__).resolve().parent
SAVED = HERE / "results"
PROBES = "cb9fe801c72f4b0925524134d5397a0313ca25e259b05938cff00faca84e9782"
LOW, HIGH = "41.7", "44.5"
VARIANTS = ("original", "target", "excluded", "both", "swap", "control")


def edits(case):
    target = case["factors"]["target"]
    excluded = case["factors"]["competitor"]
    ids = [r["id"] for r in case["rows"]]
    other = next(uid for uid in ids if uid not in (target, excluded))
    check(not {LOW, HIGH}.intersection(r["value"] for r in case["rows"]), "replacement already present")
    return dict(original={}, target={target: LOW}, excluded={excluded: HIGH},
                both={target: LOW, excluded: HIGH}, swap={target: HIGH, excluded: LOW}, control={other: LOW})


def alter(prompt, changes):
    """Keep instructions, question, IDs, table order and untouched values byte-identical."""
    prefix, data, tail = prompt.encode().rsplit(b"\n", 2)
    body = json.loads(data)
    check(not tail and canon(body) == data, "unexpected prompt serialization")
    rows = {r["id"]: r for r in body["rows"]}
    check(len(rows) == len(body["rows"]) and changes.keys() <= rows.keys(), "missing or repeated row")
    for uid, value in changes.items():
        check(value != rows[uid]["value"], "ineffective edit")
        rows[uid]["value"] = value
    return (prefix + b"\n" + canon(body) + b"\n").decode()


def sources():
    cases = audit(ROOT / "frozen")
    answers = {k: transcripts(k, cases, n) for n, k in enumerate(spec.READERS, 1)}
    with ZipFile(ROOT / "frozen/Districts-576.zip") as packet:
        prompts = {r["id"]: r["prompt"] for r in map(json.loads, packet.read("Reader/requests.jsonl").splitlines())}
    lookups = [c for c in cases.values() if c["factors"]["style"] == "excluded"
               and c["expected"]["status"] == "answer"]
    paired = {(c["factors"]["target"], c["lang"], c["factors"]["tied"]): c for c in lookups}
    check(len(paired) == len(lookups) == 96, "incomplete year pairing")
    pairs = []
    for c in sorted(lookups, key=lambda x: x["case"]):
        f = c["factors"]
        if not f["tied"]:
            continue
        other = paired[f["target"], c["lang"], False]
        check(other["factors"]["year"] != f["year"] and other["factors"]["competitor"] == f["competitor"],
              "different matched pair")
        pairs.append((c, other, prompts[c["request"]]))
    check(len(pairs) == 48, "incomplete tie slice")
    return pairs, answers


def batch(pairs):
    for kind in spec.READERS:
        for case, other, original in pairs:
            for name, changes in edits(case).items():
                prompt = alter(original, changes)
                meta = dict(reader=kind, case=case["case"], request=case["request"], variant=name,
                            changes=changes, prompt_sha256=sha(prompt.encode()))
                yield meta, prompt, case, other


def environment(np):
    check(np.__version__ == "2.3.5", "use NumPy 2.3.5")
    check(all(os.getenv(k) == "1" for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")),
          "set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS to 1")


def load(model, kind):
    blob = read_file(ROOT.parent / "signal48/weights" / (kind + ".npz"))
    spec.check(kind, read_file(ROOT.parent / "signal48/model.py"), blob)
    return model.load_weights(blob, kind)


def generate(pairs):
    import numpy as np
    from experiments.signal48 import model
    environment(np)
    previous = None
    for meta, prompt, _, _ in batch(pairs):
        kind = meta["reader"]
        if previous != kind:
            w = load(model, kind)
            previous = kind
        yield canon(dict(meta, output=model.generate(w, prompt))) + b"\n"


def observed(raw, case):
    reply = object_from(raw, case["case"])
    validate_prediction(reply, case["case"])
    check(reply["id"] == case["request"], "wrong request ID")
    return reply


def follows(values, left, right):
    """No decision on partial matches, missing answers or repeated preferred numbers."""
    if values == left and values != right:
        return "target"
    if values == right and values != left:
        return "excluded"
    return "neither"


def age(p):
    return p["value"] if p["status"] == "answer" and p["unit"] == "years" else None


def classify(case, other, original, replies):
    f = case["factors"]
    base = replies["original"]
    check(base == original[case["request"]], "fresh unedited reply differs from archive")
    output = {k: observed(v, case) for k, v in replies.items()}
    cite = output["original"]["citations"]
    start = follows(cite, [f["target"]], [f["competitor"]])
    value = {k: age(p) for k, p in output.items()}
    both = follows((value["both"], value["swap"]), (LOW, HIGH), (HIGH, LOW))
    tied = case["expected"]["value"]
    single = follows((value["target"], value["excluded"]), (LOW, tied), (tied, HIGH))
    matched = age(observed(original[other["request"]], other))
    cells = {r["id"]: r["value"] for r in other["rows"]}
    natural = follows(matched, cells[f["target"]], cells[f["competitor"]])
    return dict(case=case["case"], lang=case["lang"], year=f["year"], target=f["target"],
                excluded=f["competitor"], cited=start, tracked=both, single=single,
                matched=natural, matched_case=other["case"], values=value,
                citations_unchanged=all(p["citations"] == cite for p in output.values()),
                control_unchanged=base == replies["control"])


def summarize(rows):
    by_citation = {}
    for source in ("target", "excluded", "neither"):
        counts = Counter(r["tracked"] for r in rows if r["cited"] == source)
        by_citation[source] = {k: counts[k] for k in ("target", "excluded", "neither")}
    return dict(cases=len(rows), by_citation=by_citation,
                unchanged_citations=sum(r["citations_unchanged"] for r in rows),
                unchanged_controls=sum(r["control_unchanged"] for r in rows),
                singles_agree=sum(r["tracked"] != "neither" and r["tracked"] == r["single"] for r in rows),
                matched_year_agrees=sum(r["tracked"] != "neither" and r["tracked"] == r["matched"] for r in rows))


def analyze(raw, pairs, answers):
    results = {reader: [] for reader in spec.READERS}
    replies = {}
    for (meta, _, case, other), line in zip(batch(pairs), raw.splitlines(keepends=True), strict=True):
        obj = object_from(line.decode(), case["case"])
        text = obj.pop("output", None)
        check(isinstance(text, str) and obj == meta and line == canon(dict(meta, output=text)) + b"\n",
              "changed prompt, edit, output format or row order")
        replies[meta["variant"]] = text
        if meta["variant"] == VARIANTS[-1]:
            kind = meta["reader"]
            results[kind].append(classify(case, other, answers[kind], replies))
            replies = {}
    check(not replies and all(len(r) == 48 for r in results.values()), "incomplete probes")
    summary = dict(schema="veritas-district-edits-v1", post_hoc=True, registration=PINS,
                   source=spec.SOURCE, weights=spec.WEIGHTS, numpy="2.3.5",
                   original={k: v[0] for k, v in FILES.items()}, probes_sha256=sha(raw),
                   readers={k: summarize(rows) for k, rows in results.items()})
    return {"probes.jsonl": raw, "summary.json": canon(summary) + b"\n",
            "cases.jsonl": b"".join(canon(dict(reader=k, **r)) + b"\n" for k in results for r in results[k])}


def run(out=None, inference=False):
    if out is not None and (out.exists() or out.is_symlink()):
        raise ValueError("use a new directory")
    pairs, answers = sources()
    raw = b"".join(generate(pairs)) if inference else read_file(SAVED / "probes.jsonl")
    check(sha(raw) == PROBES, "unexpected probe transcript digest")
    parts = analyze(raw, pairs, answers)
    if out is not None:
        with _new_output(out) as stage:
            for name, data in parts.items():
                (stage / name).write_bytes(data)
    else:
        for name, data in parts.items():
            check(data == read_file(SAVED / name), "different " + name)
    return json.loads(parts["summary.json"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write a new directory instead of comparing saved bytes")
    parser.add_argument("--inference", action="store_true", help="repeat generation with both pinned readers")
    args = parser.parse_args()
    print(json.dumps(run(args.out, args.inference), indent=2))
