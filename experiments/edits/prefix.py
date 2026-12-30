"""Post-hoc decoder diagnostic. Never consume a forced prefix as a reader response."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from . import study as s

TRACE = s.SAVED / "prefix.jsonl"
PIN = "ae8056fd44921af79f2521d64497d942a455542810a8230af5a3f29538d87f20"


def observe(model, weights, prompt, force=None):
    """Instrument the pinned output selector only for this single-process local call."""
    choose = model.Source.choose
    tokens = []
    at_value = []
    substitutions = []

    def step(source, scores):
        word = choose(source, scores)
        if tokens[-3:] == ['"citations"', ":", "["]:
            substitutions.append(word)
            if force is not None:
                word = model.literal(force)
        if tokens[-2:] == ['"value"', ":"]:
            at_value.append((tuple(tokens), scores.copy()))
        tokens.append(word)
        return word

    with patch.object(model.Source, "choose", step):
        response = model.generate(weights, prompt)
    s.check(len(at_value) == len(substitutions) == 1, "unexpected generation format")
    return response, at_value[0][0], at_value[0][1], substitutions[0]


def generate(pairs):
    import numpy as np
    from experiments.signal48 import model

    s.environment(np)
    recorded = s.read_file(s.SAVED / "probes.jsonl")
    s.check(s.sha(recorded) == s.PROBES, "unexpected edit transcript")
    previous = None
    for (meta, prompt, case, _), line in zip(s.batch(pairs), recorded.splitlines(), strict=True):
        kind = meta["reader"]
        if previous != kind:
            weights = s.load(model, kind)
            previous = kind
        output, prefix, logits, selected = observe(model, weights, prompt)
        s.check(json.loads(line) == dict(meta, output=output), "observing the selector changed the response")
        if meta["variant"] == "original":
            baseline, scores = prefix, logits
            equal = []
        else:
            if prefix == baseline and np.array_equal(scores, logits):
                equal.append(meta["variant"])
        if meta["variant"] == "both":
            uid = case["factors"]["target"]
            forced, _, _, natural = observe(model, weights, prompt, uid)
            s.check(natural == selected, "unforced choice changed")
            row = dict(reader=kind, case=case["case"], request=meta["request"],
                       prompt_sha256=meta["prompt_sha256"], unforced=output, forced_id=uid, intervention=forced)
        if meta["variant"] == "control":
            yield s.canon(dict(row, same_prefix_and_scores=equal)) + b"\n"


def recount(raw):
    """Validate identities against the saved unforced edits, then recount the interventions."""
    s.check(s.sha(s.read_file(s.SAVED / "probes.jsonl")) == s.PROBES, "unverified probes")
    probes = [p for p in map(json.loads, (s.SAVED / "probes.jsonl").read_bytes().splitlines()) if p["variant"] == "both"]
    cases = list(map(json.loads, (s.SAVED / "cases.jsonl").read_bytes().splitlines()))
    totals = {kind: dict(cases=0, same_prefix_and_scores=0, followed_excluded=0, switched_to_target=0,
                         followed_target=0, stayed_on_target=0) for kind in s.spec.READERS}
    for line, case, probe in zip(raw.splitlines(keepends=True), cases, probes, strict=True):
        row = s.object_from(line.decode(), "prefix")
        s.check(line == s.canon(row) + b"\n" and set(row) == {
            "reader", "case", "request", "prompt_sha256", "unforced", "forced_id", "intervention",
            "same_prefix_and_scores"}, "invalid intervention receipt")
        s.check(all(row[k] == probe[k] for k in ("reader", "case", "request", "prompt_sha256")) and
                row["reader"] == case["reader"] and row["case"] == case["case"] and
                row["unforced"] == probe["output"] and row["forced_id"] == case["target"],
                "changed intervention identity or baseline")
        s.check(row["same_prefix_and_scores"] == [v for v in s.VARIANTS if v != "original"],
                "prefix or pre-merge scores changed")
        forced = s.observed(row["intervention"], row)
        s.check(forced["citations"] == [case["target"]], "missing forced citation")
        if case["cited"] == "target":
            s.check(row["unforced"] == row["intervention"], "identity intervention changed output")
        t = totals[row["reader"]]
        t["cases"] += 1
        t["same_prefix_and_scores"] += 1
        if case["tracked"] == "excluded":
            t["followed_excluded"] += 1
            t["switched_to_target"] += int(s.age(forced) == s.LOW)
        elif case["tracked"] == "target":
            t["followed_target"] += 1
            t["stayed_on_target"] += int(s.age(forced) == s.LOW)
    return totals


def run(out=None, inference=False):
    s.run()
    if out is not None and (out.exists() or out.is_symlink()):
        raise ValueError("use a new path")
    raw = b"".join(generate(s.sources()[0])) if inference else s.read_file(TRACE)
    s.check(s.sha(raw) == PIN, "different prefix receipt")
    results = recount(raw)
    if out is not None:
        with out.open("xb") as file:
            file.write(raw)
    else:
        s.check(raw == s.read_file(TRACE), "interventions differ")
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="new .jsonl path for the instrumented records")
    cli.add_argument("--inference", action="store_true", help="repeat generation including prefix changes")
    args = cli.parse_args()
    print(json.dumps(run(args.out, args.inference), indent=2))
