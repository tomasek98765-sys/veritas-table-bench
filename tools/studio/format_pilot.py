"""Audit two authored questions and one preserved OCR control with the local toolchain."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from veritas.studio import formats, tables
from veritas.studio.contracts import check
from veritas.studio.sources import parse_csv, project

DATA = Path(__file__).resolve().parents[2] / "examples/studio"
CONTROL = "c6f9e8045819fbe9750429377e3deb13c04c4d229a616336499cdc2e4e0d91a4"


def measurements():
    rows = project(parse_csv((DATA/"prices.csv").read_bytes()))
    lookup = tables.task(rows, selector="label", match="Aloe", proof="one", exclude=["P1"])
    join = tables.task(rows, selector="join", op="sum", match="North", links=[
        dict(id="LA", key="A", label="North"), dict(id="LB", key="B", label="South")])
    control = (DATA/"ocr-first.png").read_bytes()
    check(sha256(control).hexdigest() == CONTROL, "OCR control file changed")
    old = formats.check_response(lookup, "png", {"facts.png": control},
                                 tables.response(lookup, tables.solution(lookup), "scripted"),
                                 known_hashes={"facts.png": CONTROL})
    first = old["extraction"]
    results = []
    for case in (lookup, join):
        audits = [formats.roundtrip(case, kind)[1] for kind in formats.KINDS]
        results.append(formats.summary(audits))
    return dict(control_sha256=CONTROL, control_stage=old["stage"], control_matched=first["matched"],
                control_expected=first["expected_cells"], control_differences=first["differences"],
                control_grade_withheld=old["result"] is None, toolchain=first["tools"],
                tasks=2, renderings=12, model_calls=0, results=results)


if __name__ == "__main__":
    report = measurements()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if all(row["comparable"] == row["formats"] for row in report["results"]) else 3)
