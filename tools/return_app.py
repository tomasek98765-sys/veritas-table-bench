"""Build the assignment return checker with no answer files, tasks, receipts or model outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from . import queue_app

PROGRAM = "Veritas-Return.pyz"


def parts():
    names = {f"veritas/{name}.py" for name in (*queue_app.VERITAS, "reader")}
    names.update({"tools/__init__.py", "tools/assigned_reader.py", "tools/return_check.py", "LICENSE"})
    files = {name: read_file(queue_app.ROOT / name) for name in names}
    files["veritas/territories.py"] = queue_app.notice()
    files["__main__.py"] = b"from tools.return_check import main\nraise SystemExit(main())\n"
    return files


def build():
    return queue_app.archive(parts())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with _new_output(args.out) as folder:
        raw = build()
        (folder / PROGRAM).write_bytes(raw)
        (folder / "SHA256SUMS").write_bytes((digest(raw)+"  "+PROGRAM+"\n").encode())
    print(digest(raw), len(raw), PROGRAM)
