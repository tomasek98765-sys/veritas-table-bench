"""Build the portable overlap checker without loading any answer keys or original submissions."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from . import queue_app

PROGRAM = "Veritas-Overlap.pyz"
REVIEW = ("__init__", "packet_overlap", "packet_signatures")


def parts():
    files = {f"veritas/{name}.py": read_file(queue_app.ROOT / "veritas" / (name+".py"))
             for name in queue_app.VERITAS}
    for name in REVIEW:
        files["veritas/review/"+name+".py"] = read_file(queue_app.ROOT / "veritas" / "review" / (name+".py"))
    files["veritas/territories.py"] = queue_app.notice()
    files["__main__.py"] = b"from veritas.review.packet_overlap import main\nraise SystemExit(main())\n"
    files["LICENSE"] = read_file(queue_app.ROOT/"LICENSE")
    return files


def build():
    return queue_app.archive(parts())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    with _new_output(args.out) as folder:
        raw = build()
        (folder / PROGRAM).write_bytes(raw)
        (folder / "SHA256SUMS").write_bytes((digest(raw)+"  "+PROGRAM+"\n").encode())
    print(digest(raw), len(raw), PROGRAM)
