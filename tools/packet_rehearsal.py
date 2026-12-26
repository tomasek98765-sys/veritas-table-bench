"""Show what a byte comparison misses using two controlled transformations of a public exercise."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import Requests, _request, encoded, unpack
from veritas.review import packet_overlap as app
from .audit_citations import require

SOURCE = Path(__file__).resolve().parents[1] / "experiments/values/frozen/registration/reader-1/Reader.zip"
PINS = {
    "original": "627411a593c88d92dbd26ba636c6ee9a20caffc9c879e8fd9c58398b8c880bac",
    "renamed": "3f65cd345f33720a5cc161c5b27a1ab3cbb0cdefe0e101133b649ef4e77bc426",
    "reversed": "4866642f2e920682f4b3b5e40a45b47e4259b8ecb97a131fae0a88f741111554",
}


def transform(source, *, reverse):
    items = []
    for i, record in enumerate(source.records, 1):
        q, rows = unpack(record)
        items.append(_request(dict(q, doc="example-"+str(i)), rows[::-1] if reverse else rows))
    return Requests.create(items)


def practice(folder):
    source = Requests.load(SOURCE)
    require(source.sha256 == PINS["original"], "expected the registered Values-96 exercise")
    prior = folder / "original.zip"
    source.write_zip(prior)
    measures = {}
    for kind in ("renamed", "reversed"):
        reverse = kind == "reversed"
        packet = transform(source, reverse=reverse)
        require(packet.sha256 == PINS[kind], "unexpected exercise transformation")
        path = folder / (kind+".zip")
        packet.write_zip(path)
        outcome = app.execute(path, [prior], None, folder/kind, fail_on=["content"])
        hits = outcome["comparison"]["matching_requests"]
        require(hits == dict(exact=0, ordered=0 if reverse else 96, content=96, question=96,
                             table=96, row=96, any=96) and outcome["triggered"] == ["content"],
                "the two known overlaps did not reproduce")
        measures[kind] = hits
    report = dict(schema="veritas-overlap-exercise-v1", kind="controlled", source="Values-96",
                  model_calls=0, packets=PINS, matching_requests=measures)
    (folder/"exercise.json").write_bytes(encoded(report)+b"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True, help="new exercise folder")
    args = parser.parse_args()
    try:
        with _new_output(args.out) as folder:
            result = practice(folder)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    for label, item in result["matching_requests"].items():
        print(f'{label} | exact {item["exact"]}/96 | ordered {item["ordered"]}/96 | content {item["content"]}/96')
    print("Controlled packet changes. No collected model responses.")
