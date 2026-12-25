"""Create the portable citation supplement, or replay and check an extracted copy."""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile, ZipInfo, ZIP_DEFLATED

from . import audit_citations as audit
from . import citation_review

ROOT = Path(__file__).resolve().parents[1]
NAME = "Veritas-0.3.0-citations"
ORIGINAL = "Veritas-0.3.0.zip"
SOURCES = (
    "LICENSE", "docs/citation-audit-plan.md", "docs/citations.md", "docs/citations.cs.md",
    "tools/__init__.py", "tools/audit_citations.py", "tools/citation_review.py",
    "tools/citation_review.html", "tools/citation_review.css", "tools/citation_review.js",
    "tools/package_citations.py", "tests/__init__.py", "tests/test_citation_audit.py", "tests/citation_review.cjs",
)
DIGESTS = {
    "summary.json": "81e950dcceb4f2d835c25c60cf8a66e741dfd5e8f793c45832b12f4e6702dba2",
    "cases.jsonl": "8a1734b3d9e9e13b8d7cecf61b1ceef8a663025bd967fb451b69e10cf2acd3cc",
    "wrong-evidence.jsonl": "fb23b8440e39b7b435e36124f7638a5e2bf315fa1471e5be642880efc8a36afe",
}
INTRO = """Veritas Table Bench 0.3.0   /   Citations   /   Citace

Open review.html in a browser. Everything runs offline.
Read docs/citations.md for both examples, results and limitations.
The complete benchmark is in Veritas-0.3.0.zip. Extract it and open index.html.
This supplement includes answer keys. Keep it away from blind readers.

Otevři review.html v prohlížeči a zvol Česky. Vše funguje bez internetu.
Obě ukázky, výsledky a omezení popisuje docs/citations.cs.md.
Celý benchmark je uvnitř Veritas-0.3.0.zip. Rozbal ho a otevři index.html.
Doplněk obsahuje řešení. Nepředávej ho čtečce při slepém měření.

Offline check in a trusted copy / Kontrola v důvěryhodné kopii
Python 3.10+
python -BS -m tools.package_citations --check

This reruns the analysis and compares files. It does not authenticate the author.
Příkaz zopakuje výpočet a porovná soubory. Nepotvrzuje totožnost autora.

Code / Kód                 LICENSE
Czech statistics / ČSÚ    DATA.txt
"""


def digest(data):
    return sha256(data).hexdigest()


def table_lines(summary):
    for run in summary["runs"]:
        c = run["counts"]
        yield [run["task"], audit.MODELS[run["reader"]],
               *(str(c[k]) for k in ("row_consistent", "answer_consistent", "exact")),
               audit.fraction(c["wrong_evidence"], c["answer_consistent"]),
               audit.fraction(c["numeric_matches_rejected"], c["numeric_matches"])]


def check_tables(content, summary):
    for path in ("docs/citations.md", "docs/citations.cs.md"):
        rows = [line[1:-1].strip().split(" | ") for line in content[path].decode().splitlines()
                if line.startswith("| ")][2:]
        audit.require(rows == list(table_lines(summary)), f"result table differs in {path}")


def artifacts(source):
    archive = audit.read(source)
    audit.require(digest(archive) == audit.RELEASE, f"wrong {ORIGINAL} digest")
    with ZipFile(BytesIO(archive)) as z:
        files = audit.collect(lambda path: z.read("Veritas-0.3.0/" + path))
    summary, cases = audit.audit(files)
    content = {name: audit.read(ROOT / name) for name in SOURCES}
    check_tables(content, summary)
    content[ORIGINAL] = archive
    content["README.txt"] = INTRO.encode()
    credit = files[audit.packet_root("Territories-80") + "TASK.txt"]
    content["DATA.txt"] = credit[credit.index(b"Data credit"):]
    content["review.html"] = citation_review.render(files, summary, cases)
    with TemporaryDirectory() as folder:
        folder = Path(folder) / "results"
        audit.write(folder, summary, cases)
        for name, expected in DIGESTS.items():
            data = audit.read(folder / name)
            audit.require(digest(data) == expected, f"unexpected result in {name}")
            content["results/" + name] = data
    content["CHECKS.txt"] = (
        "Veritas Table Bench 0.3.0 / Citation review\n"
        f"Original source commit  {audit.SOURCE}\n"
        f"Original archive        {audit.RELEASE}\n"
        f"Original 32 inputs      {audit.INPUTS}\n\n"
        "Recomputed 13,408 recorded first attempts from two local classifiers.\n"
        "All 864 Depots requests and first replies also appear under Wordings.\n"
        "No model calls. See docs/citations.md for the separate evaluator comparison.\n"
        "This supplement contains answers. Use single-task packets for readers.\n"
    ).encode()
    content["SHA256SUMS"] = "".join(
        f"{digest(data)}  {name}\n" for name, data in sorted(content.items())).encode()
    return content


def verify(root, content):
    for name, data in sorted(content.items()):
        file = root / name
        audit.require(file.resolve().is_relative_to(root.resolve()), "path leaves the supplement")
        audit.require(audit.read(file) == data, f"replay differs in {name}")


def build(source, target):
    audit.require(not target.exists() and not target.is_symlink(), "choose a new output folder")
    content = artifacts(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temporary:
        stage = Path(temporary) / "files"
        stage.mkdir()
        (stage / f"{NAME}.html").write_bytes(content["review.html"])
        path = stage / f"{NAME}.zip"
        with ZipFile(path, "x") as archive:
            for name, data in sorted(content.items()):
                info = ZipInfo(f"{NAME}/{name}")
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(path) as archive:
            audit.require(len(archive.namelist()) == len(content), "wrong member count")
            for name, data in content.items():
                audit.require(archive.read(f"{NAME}/{name}") == data, f"wrong archive bytes for {name}")
        audit.require(not target.exists() and not target.is_symlink(), "output folder appeared")
        stage.rename(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="run in an extracted, trusted supplement")
    mode.add_argument("--source", type=Path, help="the exact Veritas-0.3.0.zip")
    parser.add_argument("--out", type=Path, help="new folder for the review and ZIP")
    args = parser.parse_args()
    try:
        if args.check:
            audit.require(args.out is None, "--check does not take --out")
            content = artifacts(ROOT / ORIGINAL)
            verify(ROOT, content)
            print(f"Replayed 13,408 records. Verified {len(content)} expected files including SHA256SUMS.")
        else:
            audit.require(args.out is not None, "--source requires --out")
            build(args.source, args.out)
            for name in sorted(args.out.iterdir()):
                print(digest(name.read_bytes()), name.name)
    except (OSError, ValueError, BadZipFile, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
