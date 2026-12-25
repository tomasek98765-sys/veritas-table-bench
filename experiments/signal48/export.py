"""Create one offline research supplement from a clean checkout, leaving the release intact."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from tools.collection import manifest, source_snapshot
from tools.collection_verify import verify as verify_files
from tools.package_release import git, write_zip
from veritas.cli import _new_output
from veritas.protocol import digest
from . import audit, page, verify

NAME = "Veritas-Signal-48"
INTRO = """Veritas Table Bench 0.3.0 / Signal-48

Česky
Rozbal celou složku. Otevři index.cs.html pro 24 dvojic otázek a první odpovědi.
Pro filtrování jednotlivých chyb otevři review/review.html a zvol češtinu.
Příkazy pro zopakování spouštěj ve složce source.
Podrobnosti jsou v source/experiments/signal48/README.cs.md.

English
Extract the entire folder. Open index.html for 24 pairs and their first replies.
Open review/review.html to filter individual mistakes.
Run the verification commands from the source directory.
Read source/experiments/signal48/README.md for the study and its limitations.

cd source
python -BS -m experiments.signal48.verify --out runs/signal

Pouze zadání bez řešení / Task only, no answer key
source/experiments/signal48/frozen/Signal-48.zip

Pouze plán, bez výsledků Qwen3 či SmolLM3 / Plan only, no Qwen3 or SmolLM3 results
source/experiments/gguf/README.cs.md
source/experiments/gguf/README.md

Celý archiv obsahuje řešení. Pro další testy je sada veřejná.
The full archive includes solutions. Treat the task as public for future tests.
"""


def build(out: Path):
    commit, snapshot = source_snapshot()
    with _new_output(out) as staging, TemporaryDirectory() as temp:
        base = Path(temp)
        reports = base / "report"
        verify.verify(reports)
        files = {"source/" + name: content for name, content in snapshot.items()}
        files.update({"review/" + p.name: p.read_bytes() for p in reports.iterdir()})
        files["verify.py"] = snapshot["tools/collection_verify.py"]
        files["OPEN-ME.txt"] = INTRO.encode()
        files["index.cs.html"] = page.render("cs")
        files["index.html"] = page.render("en")
        files["CHECKPOINT.txt"] = (
            f"Study source commit  {commit}\n"
            f"Study source tree    {git('rev-parse', 'HEAD^{tree}').decode().strip()}\n"
            f"First study plan     {audit.PLAN}\n"
            f"Assignment pins      {verify.PINS}\n"
        ).encode()
        if source_snapshot() != (commit, snapshot):
            raise ValueError("checkout changed during verification")
        files["SHA256SUMS"] = manifest(files)
        path = staging / (NAME + ".zip")
        write_zip(path, files)
        with ZipFile(BytesIO(path.read_bytes())) as archive:
            if len(archive.infolist()) != len(files) or archive.testzip():
                raise ValueError("invalid research archive")
            for name, content in files.items():
                if archive.read(NAME + "/" + name) != content:
                    raise ValueError("changed member " + name)
            archive.extractall(base / "check")
        count = verify_files(base / "check" / NAME, digest(files["SHA256SUMS"]))
        print(count, "verified files and SHA256SUMS")
        print(digest(path.read_bytes()), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    build(parser.parse_args().out)
