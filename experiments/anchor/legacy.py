"""Replay Anchor-72 with the exact archived 1.5 wheel, without installing it.

Run this script from a trusted checkout using python -IBS and a local copy
of the published wheel. No study module or new Veritas package is imported.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

WHEEL = "bf2b44ac541497d6f2b6729b528e2450d07acc90ccb57dadb1a84ff35154ded1"
PLAN = "03f6a37c9a616b66f00e633f90dbd109c52cf95b9dd84debe148bff6f5af4169"
HOME = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin=None):
    f = HOME / path
    check(f.is_file() and not f.is_symlink() and f.stat().st_size <= 1024 * 1024, "unexpected file")
    data = f.read_bytes()
    check(pin is None or digest(data) == pin, "registered digest differs")
    return data


def prepare():
    from veritas import __version__
    from veritas.protocol import Requests
    from veritas.world.engine import build, parse_csv

    check(__version__ == "1.5.0", "wrong scorer")
    plan = json.loads(read("plan.json", PLAN))
    inputs = {k: read(k, v) for k, v in plan["inputs"].items()}
    prompts = read("requests.jsonl", plan["requests_sha256"])
    refs = read("reference.jsonl", plan["reference_sha256"])
    pairs = list(zip(prompts.splitlines(), refs.splitlines(), strict=True))
    notes = json.loads(inputs["notes.json"])
    ticket = {}
    for number, (req, key) in enumerate(pairs, 1):
        r, k = json.loads(req), json.loads(key)
        check(r["id"] == k["id"] and digest(r["prompt"].encode()) == r["prompt_sha256"], "request mismatch")
        ticket[k["case"], k["arm"]] = (number, r, k)
    check(len(ticket) == len(pairs) == 144, "missing or repeated request")
    projects, used = {}, set()
    for table in ("ferries", "silos", "probes"):
        rows = parse_csv(inputs[table + ".csv"].decode())
        for lang in ("cs", "en"):
            base = build(rows, [lang])
            for side in "AB":
                moved = []
                for c, req in zip(base.cases, base.packet.records, strict=True):
                    n, original, ref = ticket[c["id"], side]
                    intro, body = req["prompt"].removesuffix("\n").rsplit("\n", 1)
                    extra = notes[lang].replace("{qid}", c["id"]) + "\n" if side == "B" else ""
                    prompt = intro + "\n" + extra + body + "\n"
                    gold = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
                    check(ref["table"] == table and ref["language"] == lang and ref["expected"] == gold and
                          ref["query"] == c["query"] and prompt == original["prompt"] and n not in used,
                          "the 1.5 prompts, selectors or answer key differ")
                    used.add(n)
                    moved.append(dict(req, prompt=prompt, prompt_sha256=original["prompt_sha256"]))
                projects[table, lang, side] = replace(base, packet=Requests.create(moved))
    check(len(used) == 144, "not all registered prompts were reconstructed")
    return projects, ticket


def replay(projects, ticket):
    from veritas.world.results import score

    items = [json.loads(v) for v in read("verdicts.jsonl").splitlines()]
    saved = {(r["model"], r["id"]): r for r in items}
    summary = json.loads(read("results.json"))
    check(len(items) == len(saved) == 360, "missing pair")
    totals = {"A": 0, "B": 0}
    seen = set()
    for model in "ABCDE":
        file = f"{model}/journal.jsonl"
        events = [json.loads(r) for r in read("original/" + file, summary["originals"][file]).splitlines()]
        check(len(events) == 288, "unexpected attempt count")
        for (table, lang, side), project in projects.items():
            responses = []
            for req in project.packet.records:
                uid, pin = req["id"], req["prompt_sha256"]
                n, original, _ = ticket[uid, side]
                before, after = events[2 * n - 2:2 * n]
                check(original["id"] == before["begin"] == after["end"] and pin == before["pin"] and
                      saved[model, uid][side]["attempt"] == n and (model, n) not in seen, "wrong attempt")
                seen.add((model, n))
                capture = dict(id=uid, prompt_sha256=pin, outcome="response", output=after["output"])
                responses.append(json.dumps(capture, ensure_ascii=False))
            run = score(project, {"answers": "\n".join(responses) + "\n"})
            for uid, item in run["items"].items():
                row = saved[model, uid]
                v = row[side]
                check((row["table"], row["language"], v["exact"], v["failure"], v["errors"]) ==
                      (table, lang, item["passed"], item["failure"], item["errors"]),
                      "the 1.5 verdict differs from the published result")
                totals[side] += item["passed"]
    check(len(seen) == 720 and all(summary["total"][k]["exact"] == [n, 360] for k, n in totals.items()),
          "the 1.5 totals differ")
    print(f"Veritas 1.5.0 | 720 verdicts matched | A {totals['A']}/360 | B {totals['B']}/360")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="published 1.5.0 wheel")
    parser.add_argument("--inputs-only", action="store_true", help="compare just the original prompts and key")
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.no_site and not any(
        name.split(".")[0] == "veritas" for name in sys.modules), "use python -IBS with no imported scorer")
    check(args.wheel.is_file() and args.wheel.stat().st_size < 8 * 1024 * 1024, "expected a local wheel")
    data = args.wheel.read_bytes()
    check(digest(data) == WHEEL, "unexpected 1.5.0 wheel digest")
    # Use the verified bytes in an isolated temporary directory for the import.
    with TemporaryDirectory() as work:
        path = Path(work) / "original.whl"
        path.write_bytes(data)
        sys.path.insert(0, str(path))
        projects, ticket = prepare()
        print("Veritas 1.5.0 | 144 registered prompts and reference answers matched")
        if not args.inputs_only:
            replay(projects, ticket)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, IndexError, OSError, ImportError) as error:
        raise SystemExit(f"Legacy check failed: {error}") from None
