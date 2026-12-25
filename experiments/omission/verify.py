"""Reproduce the two omission studies and reconcile every first attempt and flag offline."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import omission_review, review_run
from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from .audit import FEEDBACK, audit
from .audit_inputs import BASES, READERS, ROOT, check
from .collect import collect, files_for, inventory, verified_plan

RESULTS = "6f393a72ea82e17825b67085f437fae3f46b904b2787813a7f6dcc0c10e2d655"


def confirm():
    plan, _ = verified_plan()
    transcripts = [ROOT / "original" / k for k in READERS]
    feedback = omission_review.inspect(plan, transcripts, ROOT / "feedback", FEEDBACK)
    references = [review_run.companion_inputs(name.lower())[0] for name in BASES]
    report, lines = omission_review.score(plan, feedback, references)
    materials = {kind: inventory(files_for(kind, n)) for n, kind in enumerate(READERS, 1)}
    audit(report, lines, materials)
    return report, lines


def verify(out, *, inference=False):
    check(not out.resolve().is_relative_to(ROOT.parent), "keep the verification output outside the experiments")
    with _new_output(out) as stage:
        report, lines = confirm()
        omission_review.write(stage, report, lines)
        for path in stage.iterdir():
            check(read_file(path) == read_file(ROOT / "results" / path.name), "different " + path.name)
        check(digest(read_file(stage / "omission.json")) == RESULTS, "saved result changed")
        print("Matched the 171 original decisions, all flags, 684 modified-table verdicts and both receipts.")
        if inference:
            with TemporaryDirectory() as work:
                target = Path(work) / "repeat"
                collect(target)
                for kind in READERS:
                    path = Path("original") / kind / "responses.jsonl"
                    check(read_file(target / path) == read_file(ROOT / path), "different replay for " + kind)
            print("All 684 replayed responses match the first runs byte for byte.")
        (stage / "CREDIT.txt").write_bytes(read_file(ROOT / "CREDIT.txt"))
        for name in BASES:
            source = review_run.companion_inputs(name.lower())[0].packet.sha256
            counts = report["by_source"][source]["rules"]["either"]
            print(f"{name} · {counts['caught']}/{counts['wrong']} errors flagged · "
                  f"{counts['false_alarms']}/{counts['correct']} false alarms · "
                  f"{counts['residual_errors']}/{counts['retained']} wrong among retained")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inference", action="store_true", help="repeat both models locally with NumPy 2.3.5")
    args = parser.parse_args()
    verify(**vars(args))
