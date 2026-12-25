"""Cross each public depot request with all six original instruction styles."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.author import COLUMNS, create_authored
from veritas.cli import _new_output
from veritas.data import load_suite, read_jsonl
from veritas.ingest import document_names
from veritas.protocol import Study, check_separation, digest, encoded, suites
from . import holdout

ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT / "examples/study/depots"
RECORD = ROOT / "examples/study/wording"
NAMES = tuple(style[0] for style in holdout.STYLES)


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _rewrite(source: Path, destination: Path, documents: dict) -> int:
    """Copy the original recipe. Only the question column varies across blocks."""
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    _require(len(rows) == 576, "unexpected source recipe size")
    docs = document_names(12)
    with destination.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for style, cs, en in holdout.STYLES:
            for index, row in enumerate(rows):
                # Each source row has four recipe lines, two per language.
                position = index // 4 % 12
                table = documents[docs[int(row["table"]) - 1]]
                withdrawn = table[(position + 4) % 12]
                form = cs if row["lang"] == "cs" else en
                text = (form.replace("$code", withdrawn["id"]).replace("$name", withdrawn["label"])
                        .replace("$value", withdrawn["value"]).replace("$unit", withdrawn["unit"]))
                if NAMES[position % len(NAMES)] == style:
                    _require(text == row["question"], "original wording or distractor changed")
                writer.writerow(dict(row, question=text))
    return len(rows)


def _kind(question: dict, answer: dict, documents: dict) -> str:
    if answer["status"] != "unknown":
        return answer["status"]
    table = documents[question["doc"]]
    query = question["query"]
    if all(query["id"] != row["id"] for row in table):
        return "missing_id"
    if any(query["label"] == row["label"] + " C" for row in table):
        return "missing_suffix_name"
    return "missing_other_name"


def _index(study: Study) -> dict:
    suite = study.collection["custom"]
    return {q["id"]: (q, g) for q, g in zip(suite.questions, suite.gold, strict=True)}


def _match(first: Study, expanded: Study, block: int) -> list[dict]:
    """Bind by recipe line and expected decision, then verify every semantic field."""
    source, target = _index(first), _index(expanded)
    initial = first.collection["custom"]
    result = expanded.collection["custom"]
    _require(result.documents == initial.documents, "source documents changed")
    original = {(e["row"], e["status"]): e["id"] for e in read_jsonl(initial.root / "case-map.jsonl")}
    _require(len(original) == len(source) == 864, "unexpected number of original cases")
    groups = {}
    for uid, (q, g) in source.items():
        groups[uid] = {"case": uid, "request": first.ids["custom", uid], "lang": q["lang"],
                       "status": g["status"], "kind": _kind(q, g, initial.documents), "forms": {}}
    seen, pairs = set(), {}
    for entry in read_jsonl(result.root / "case-map.jsonl"):
        i, offset = divmod(entry["row"] - 2, block)
        uid = original.get((offset + 2, entry["status"]))
        _require(0 <= i < len(NAMES) and uid in source, "unmatched recipe line")
        name, cid = NAMES[i], entry["id"]
        group = groups[uid]
        _require(cid in target and cid not in seen and name not in group["forms"], "repeated or absent form")
        seen.add(cid)
        q, g = target[cid]
        q0, g0 = source[uid]
        _require(all(q[field] == q0[field] for field in ("doc", "lang", "query")), "active query changed")
        _require(all(g[field] == g0[field] for field in ("status", "value", "unit", "citations")),
                 "reference changed")
        if g0["pair"]:
            _require(g["pair"] and pairs.setdefault((name, g0["pair"]), g["pair"]) == g["pair"],
                     "minimal pair changed")
        else:
            _require(g["pair"] is None, "unexpected pair on a missing term")
        group["forms"][name] = {"case": cid, "request": expanded.ids["custom", cid]}
    _require(len(set(pairs.values())) == len(pairs) == 288 * len(NAMES), "wrong pair count")
    _require(len(seen) == len(target) == 864 * len(NAMES), "incorrect number of variants")
    for group in groups.values():
        forms = group["forms"]
        _require(set(forms) == set(NAMES) and sum(v["request"] == group["request"] for v in forms.values()) == 1,
                 "expected each original request exactly once in six forms")
    return [groups[uid] for uid in sorted(groups)]


def prepare(target: Path) -> dict:
    """Prepare a public replication with a separately shareable packet subfolder."""
    archived = json.loads((FIRST / "draw.json").read_bytes())
    with TemporaryDirectory() as tmp, _new_output(target) as folder:
        base = Path(tmp) / "original"
        _require(holdout.generate(base, archived["seed"]) == archived, "original draw changed")
        first = holdout.audit(base / "suite")
        documents = first.collection["custom"].documents
        recipe = folder / "recipe.csv"
        block = _rewrite(base / "recipe.csv", recipe, documents)
        suite = folder / "suite"
        suite.mkdir()
        create_authored(suite, documents, recipe)
        study = Study.create({"custom": load_suite(suite)})
        check_separation(study.collection, suites("all"))
        groups = _match(first, study, block)
        packet = folder / "packet"
        packet.mkdir()
        study.packet.write(packet)
        study.verify(packet)
        links = b"".join(encoded(g) + b"\n" for g in groups)
        (folder / "groups.jsonl").write_bytes(links)
        meta = {
            "schema": "veritas-wording-draw-v1", "exposure": "public", "styles": list(NAMES),
            "questions": len(study.ids), "groups": len(groups), "kinds": dict(Counter(g["kind"] for g in groups)),
            "original_requests_sha256": first.packet.sha256,
            "recipe_sha256": digest(recipe.read_bytes()), "groups_sha256": digest(links),
            "requests_sha256": study.packet.sha256, "references_sha256": study.references_sha256,
        }
        if (RECORD / "draw.json").exists():
            _require(meta == json.loads((RECORD / "draw.json").read_bytes()), "wording draw changed")
        (folder / "draw.json").write_bytes(encoded(meta) + b"\n")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new folder, only packet/ goes to a reader")
    args = parser.parse_args()
    try:
        print(encoded(prepare(args.out)).decode())
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
