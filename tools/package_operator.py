"""Build a reader-only runtime and a separate offline exercise for the public district pilot."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from veritas import STUDY_VERSION, study_plan
from veritas.cli import _new_output
from veritas.protocol import Study, digest, read_file, suites
from veritas.study import example_system
from veritas.territories import CREDIT, PACKET

from . import assign, engine_030, territories
from .package_release import write_zip
from .assignment_demo import PRACTICE_PLAN

ROOT = Path(__file__).resolve().parents[1]
OPERATOR = f"Veritas-{STUDY_VERSION}-operator"
DEMO = f"Veritas-{STUDY_VERSION}-reader-demo"
# Only the import closure for the reader path. Never copy data directories, wheels or run files.
MODULES = (
    "__init__", "baselines", "batches", "cli", "data", "datasets", "ingest", "packets",
    "prompts", "protocol", "reader", "report", "scoring", "study_files", "study_zip", "submission",
)


def runtime() -> dict[str, bytes]:
    """Reconstruct the original runtime, including guides, used by the frozen experiments."""
    files = {f"veritas/{name}.py": read_file(ROOT / "veritas" / f"{name}.py") for name in MODULES}
    # Only the task identity and statutory attribution are needed from this module.
    files["veritas/territories.py"] = (f"PACKET = {PACKET!r}\nCREDIT = {CREDIT!r}\n").encode()
    for path in ("LICENSE", "tools/__init__.py", "tools/assigned_reader.py"):
        files[path] = read_file(ROOT / path)
    for suffix in ("", ".cs"):
        guide = read_file(ROOT / "docs" / f"operator{suffix}.md")
        files[f"README{suffix}.md"] = guide.replace(b"](operator.", b"](README.")
    files["OPEN-ME.txt"] = (
        "Veritas Table Bench / Reader tools / Nástroje pro čtečku\n\n"
        "This copy contains no task. Start with README.md.\n"
        "Tato kopie neobsahuje zadání. Začni v README.cs.md.\n\n"
        "Python 3.10+\npython -BS -m tools.assigned_reader --help\n"
    ).encode()
    return {path: engine_030.original(path, data) for path, data in files.items()}


def operator_runtime() -> dict[str, bytes]:
    """Add the optional exporter only to the new operator ZIP, outside archived runs."""
    files = runtime()
    files["tools/batch_input.py"] = read_file(ROOT / "tools/batch_input.py")
    for suffix in ("", ".cs"):
        files[f"BATCH{suffix}.md"] = read_file(ROOT / "docs" / f"batch-operator{suffix}.md")
    files["OPEN-ME.txt"] += (
        "\nOffline Batch input / Místní příprava dávky\n"
        "BATCH.md · BATCH.cs.md\npython -BS -m tools.batch_input --help\n"
    ).encode()
    return files


def rehearsal(folder: Path, files: dict[str, bytes]) -> dict[str, bytes]:
    """Build from the same registered pilot, projecting only the first local rule."""
    study = territories.prepare(folder / "pilot")
    public = Study.create(suites("all"))
    plan = study_plan.create(study, [example_system("both"), example_system("id")],
                             [public.references_sha256], None)
    private = folder / "private"
    private.mkdir()
    fingerprint = study_plan.write(private, plan)
    if fingerprint != PRACTICE_PLAN:
        raise ValueError("the practice plan differs from the reviewed 0.3.0 example")
    task = folder / "assignment"
    expected = assign.issue(study, private / "plan.json", fingerprint, 1, task, disjoint_from=("all",))
    if read_file(task / "Reader.zip") != read_file(folder / "pilot/Territories-80.zip"):
        raise ValueError("the operator drill changed the pilot prompts")
    copy = dict(files)
    for path in ("tools/assigned_example.py", "tools/assignment_demo.py"):
        copy[path] = engine_030.original(path, read_file(ROOT / path))
    for name in ("assignment.json", "Reader.zip"):
        copy["practice/" + name] = read_file(task / name)
    copy["practice-sha256.txt"] = (expected + "\n").encode()
    copy["DATA.txt"] = CREDIT.lstrip().encode()
    copy["OPEN-ME.txt"] = read_file(ROOT / "docs/operator-demo.txt")
    return copy


def archive(folder: Path, name: str, files: dict[str, bytes]) -> Path:
    payload = dict(files)
    payload["SHA256SUMS"] = "".join(f"{digest(data)}  {p}\n" for p, data in sorted(files.items())).encode()
    path = folder / (name + ".zip")
    write_zip(path, payload)
    with ZipFile(path) as z:
        if len(z.infolist()) != len(payload):
            raise ValueError("unexpected number of reader files")
        for key, data in payload.items():
            if z.read(name + "/" + key) != data:
                raise ValueError("changed reader files")
    return path


def build(target: Path) -> None:
    with _new_output(target) as out, TemporaryDirectory() as tmp:
        tutorial = rehearsal(Path(tmp), runtime())
        paths = [archive(out, OPERATOR, operator_runtime()), archive(out, DEMO, tutorial)]
        (out / "SHA256SUMS").write_bytes("".join(f"{digest(read_file(p))}  {p.name}\n" for p in paths).encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new folder for the two ZIPs")
    args = parser.parse_args()
    try:
        build(args.out)
        print(read_file(args.out / "SHA256SUMS").decode(), end="")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
