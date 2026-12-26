"""Build the small source-only Python review application from an explicit module list."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from veritas.territories import PACKET, CREDIT

ROOT = Path(__file__).resolve().parents[1]
VERITAS = ("__init__", "data", "scoring", "batches", "ingest", "datasets", "baselines", "prompts", "packets",
           "protocol", "study_files", "submission", "report", "cli", "study_zip")
REVIEW = ("__init__", "visible_rules", "excluded_phrases", "excluded_rows", "queue_rules", "review_queue")
PROGRAM = "Veritas-Queue.pyz"


def notice():
    return (f"PACKET = {PACKET!r}\nCREDIT = {CREDIT!r}\n").encode()


def parts():
    files = {f"{folder}/{name}.py": read_file(ROOT / folder / (name+".py"))
             for folder, library in (("veritas/review", REVIEW), ("veritas", VERITAS)) for name in library}
    # This public packet requires a data notice. No hidden reference digest, answer data or index is needed.
    files["veritas/territories.py"] = notice()
    files["__main__.py"] = b"from veritas.review.review_queue import main\nraise SystemExit(main())\n"
    files["LICENSE"] = read_file(ROOT / "LICENSE")
    return files


def archive(members):
    """Uncompressed members avoid variation between versions of zlib and allow direct source inspection."""
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, body in sorted(members.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, body, compress_type=ZIP_STORED)
    return buf.getvalue()


def build():
    return archive(parts())


def write(out):
    data = build()
    with _new_output(out) as staged:
        (staged / PROGRAM).write_bytes(data)
        (staged / "SHA256SUMS").write_bytes((digest(data) + "  " + PROGRAM + "\n").encode())
    print(digest(data), len(data), PROGRAM)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, required=True)
    write(cli.parse_args().out)
