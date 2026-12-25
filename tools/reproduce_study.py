"""Recreate the depot test, verify raw runs and rebuild the offline evidence report."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
import subprocess

from veritas.cli import _new_output
from veritas.dashboard import render
from veritas.data import read_jsonl
from veritas.languages import diagnose
from veritas.protocol import Study, digest, encoded, object_from, suites
from veritas.report import build_report
from veritas.study_metrics import score, write_report
from veritas.submission import Submission, parse_reply
from . import holdout, study_run
from .learned_reader import MODELS, load_model

ARCHIVE = MODELS.parent / "depots"


def _object(path: Path) -> dict:
    return object_from(path.read_text(encoding="utf-8"), path.name)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _verify_reader(name: str, packet_dir: Path, submission: Submission, *, record: Path | None = None) -> None:
    system = submission.system
    model = load_model(name)
    _require(system["model"] == model["algorithm"] and system["parameters"] == model["parameters"]
             and system["revision"] == digest((MODELS / (name + ".json")).read_bytes()),
             f"{name}: model metadata or weights changed")
    inventory = _object((record or ARCHIVE) / f"inputs-{name}.json")
    inputs = {f"packet/{f}": packet_dir / f for f in ("TASK.txt", "packet.json", "requests.jsonl")}
    inputs.update({f"examples/study/models/{f}": MODELS / f for f in (name + ".json", "training-ids.txt")})
    inputs["tools/learned_reader.py"] = Path(__file__).with_name("learned_reader.py")
    # The broader Python environment may change. The reader, fit and packet cannot.
    _require({k for k in inventory if k.startswith(("packet/", "examples/"))} ==
             set(inputs) - {"tools/learned_reader.py"}, f"{name}: incomplete or unexpected reader inputs")
    for path, source in inputs.items():
        _require(digest(source.read_bytes()) == inventory.get(path), f"{name}: changed input {path}")


def _styles(suite, cases: list[dict]) -> list[dict]:
    mapping = {entry["id"]: entry["row"] for entry in read_jsonl(suite.root / "case-map.jsonl")}
    # A source row creates four recipe lines (pair and unknown, for each language).
    groups = [Counter() for _ in holdout.STYLES]
    for case in cases:
        style = ((mapping[case["case"]] - 2) // 4) % len(holdout.STYLES)
        name = study_run.READERS[case["run"] - 1]
        groups[style][name + "_passed"] += case["passed"]
        groups[style][name + "_unsupported"] += case["unsupported_number"]
        groups[style][name + "_total"] += 1
    return [{"style": style[0], **group} for style, group in zip(holdout.STYLES, groups, strict=True)]


def _dashboard(study: Study, runs: list[Submission], findings: dict) -> dict:
    suite = study.collection["custom"]
    responses = []
    for run in runs:
        raw = []
        for question in suite.questions:
            request_id = study.ids["custom", question["id"]]
            prediction, failure = parse_reply(run.responses[request_id])
            _require(failure is None, "the archived classifiers must contain complete, valid replies")
            raw.append(dict(prediction, id=question["id"]))
        responses.append((run.system["model"], raw))
    report = build_report(suite, responses, track="text")
    for entry, record in zip(report["runs"], findings["runs"], strict=True):
        for field, original in (("passed", "passed"), ("unsupported_number", "unsafe_answers"),
                                ("pairs_passed", "pairs_passed")):
            _require(record["counts"][field] == entry["summary"][original], "dashboard score mismatch")
    report.update(
        title="Záznamy z dep", title_en="Depot records",
        note=("Dva klasifikátory, 864 syntetických otázek. Každý dostal vždy jednu otázku se stejnou tabulkou. "
              "Úlohy vznikly po trénování a nyní jsou veřejné. Přidané běhy slouží k procvičení."),
        note_en=("Two classifiers tested on 864 synthetic questions. Each received the same table and "
                 "one question at a time. Cases were drawn after training and are now public. "
                 "Runs added in this viewer are for practice."),
        study={"protocol": findings["protocol"], "requests_sha256": study.packet.sha256,
               "examples": [
                   {"cited-value": {"cs": "w83db9cbdd1c6bd96-0404", "en": "w83db9cbdd1c6bd96-0649"},
                    "right-decision": {"cs": "w83db9cbdd1c6bd96-0559", "en": "w83db9cbdd1c6bd96-0317"}},
                   {"cited-value": {"cs": "w83db9cbdd1c6bd96-0246", "en": "w83db9cbdd1c6bd96-0602"}},
               ]},
    )
    return report


def reproduce(out: Path, *, rerun: bool = False) -> dict:
    seed = (ARCHIVE / "SEED.txt").read_text(encoding="ascii").strip()
    with _new_output(out) as folder:
        draw = folder / "draw"
        meta = holdout.generate(draw, seed)
        _require(meta == _object(ARCHIVE / "draw.json"), "draw differs from the registered data")
        study = holdout.audit(draw / "suite")
        runs = [Submission.load(study.packet, ARCHIVE / name) for name in study_run.READERS]
        for name, run in zip(study_run.READERS, runs, strict=True):
            _verify_reader(name, draw / "packet", run)
        findings, details = score(study, runs)
        # Preserve the original history byte for byte. Record the modern
        # evaluator's identification of the two archived submissions separately.
        receipt = findings.pop("exposure_check")
        _require(receipt["status"] == "archived_replay", "expected the original archived submissions")
        (folder / "exposure.json").write_bytes(encoded(receipt) + b"\n")
        findings["checked_development_sha256"] = [Study.create(suites("all")).references_sha256]
        recorded = _object(ARCHIVE / "study.json")
        _require(encoded(dict(findings, version=recorded["version"])) == encoded(recorded),
                 "scores, parameters or development fingerprints differ from the recorded study")
        write_report(folder, findings, details)
        check = digest((folder / "cases.jsonl").read_bytes()) + "  cases.jsonl\n"
        _require(check == (ARCHIVE / "CASES.sha256").read_text(encoding="ascii"),
                 "at least one case verdict differs from the recorded study")
        if rerun:
            study_run.run(draw / "packet", folder / "rerun", exposure="public")
            for name in study_run.READERS:
                raw = Path(name) / "responses.jsonl"
                _require((folder / "rerun" / raw).read_bytes() == (ARCHIVE / raw).read_bytes(),
                         f"{name}: replay responses differ from the archived bytes")
        report = _dashboard(study, runs, findings)
        languages = diagnose(report)
        artifacts = {"languages.json": languages, "styles.json": _styles(study.collection["custom"], details),
                     "report.json": report}
        for name, data in artifacts.items():
            (folder / name).write_bytes(encoded(data) + b"\n")
        (folder / "STUDY.html").write_text(render(report), encoding="utf-8", newline="\n")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--rerun", action="store_true", help="also recompute both raw outputs from frozen weights")
    args = parser.parse_args()
    try:
        results = reproduce(args.out, rerun=args.rerun)
        print("Verified the draw, archived model weights, all recorded responses, counts and case verdicts.")
        if args.rerun:
            print("Both fresh response files matched the original bytes.")
        for run in results["runs"]:
            c = run["counts"]
            print(f"{run['manifest']['system']['model']} | {c['passed']}/{c['total']} exact"
                  f" | {c['unsupported_number']} unsupported numbers")
        print(args.out / "STUDY.html")
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
