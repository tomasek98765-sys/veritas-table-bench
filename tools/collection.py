"""Assemble the 0.3.0 benchmark, supplementary checks and operator tools in a single offline ZIP."""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from veritas import __version__, study_plan, wordings
from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from veritas.study_metrics import score
from veritas.world import LANGUAGES as WORKSPACE_LANGUAGES
from veritas.study_review import write_review
from veritas.submission import Submission
from . import audit_citations, engine_030, package_citations, package_operator, review_run
from .package_release import git, write_zip

ROOT = Path(__file__).resolve().parents[1]
NAME = "Veritas-0.3.0-complete"
WHEEL = "veritas_table_bench-0.3.0-py3-none-any.whl"
WHEEL_SHA = "bea74e49e29ba543f7c4a4da4035e20f0f09d9876e04e5b73c628c54c61777ef"
REPLAY_PLAN = "1c369c6e5f00e1bef56fa72a3f3520d2728e015aab2123427e51624ab8ac5aed"
WORDINGS_SHA = "e5cd2c1a3d44b58d2db13352094934d9ee6b44435c88637f918ee0ed876998ec"
PAGES = ("index.html", "STUDY.html", "TABLES.html", "TERRITORIES.html", "CS-EN.html", "START.html", "Veritas.html")
TASKS = ("Public-500", "Depots-864", "Wordings-5184", "Tables-576", "Territories-80")


def wording_review(tmp: Path) -> bytes:
    """Recreate a retrospective replay under the same conditions, using only stored first replies."""
    study, checked, _ = review_run._trusted_task("wordings-5184", tmp)
    source = ROOT / "examples/study/wording"
    runs = [Submission.load(study.packet, source / key) for key in ("bayes", "tree")]
    plan = study_plan.create(study, [record.system for record in runs], checked, 6)
    fingerprint = study_plan.write(tmp, plan)
    if fingerprint != REPLAY_PLAN:
        raise ValueError("unexpected replay plan")
    receipt, checks = study_plan.verify(tmp / "plan.json", REPLAY_PLAN, study, checked, 6, runs)
    summary, cases = score(study, runs)
    summary.update(plan=receipt, checked_development_sha256=checks)
    groups = wordings.group_requests(study, 6)
    analysis = wordings.analyze(study, runs, cases, groups)
    write_review(tmp, study, runs, summary, cases, groups, analysis)
    page = read_file(tmp / "review.html")
    if digest(page) != WORDINGS_SHA:
        raise ValueError("the six-wording report differs from the verified replay")
    return page


def source_snapshot():
    if __version__ != "1.9.0" or git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("build from a clean 1.9.0 checkout")
    commit = git("rev-parse", "HEAD").decode().strip()
    with ZipFile(BytesIO(git("-c", "core.autocrlf=false", "archive", "--format=zip", commit))) as archive:
        files = {entry.filename: archive.read(entry) for entry in archive.infolist() if not entry.is_dir()}
    return commit, files


# These additions are built and verified separately from the original scorer.
ADDITIONS = {"veritas/evidence.py", "veritas/evidence_rules.py", "veritas/evidence_examples.py"} | frozenset("veritas/review/" + name for name in (
    "__init__.py", "__main__.py", "visible_rules.py", "excluded_phrases.py", "excluded_rows.py",
    "excluded_rows.json", "queue_rules.py", "review_queue.py", "packet_overlap.py", "packet_signatures.py",
)) | {"examples/value-exercise.csv", "examples/review/places.csv"} | frozenset(
    f"veritas/world/{module}.py" for module in (
        "__init__", "__main__", "catalog", "cli", "engine", "results", "guided", "columns", "gate", "robust", "indicators",
        "reminders", "diagnostics", "trial", "trial_cli", "local", "local_run", "decision", "review",
    )
) | frozenset(f"veritas/world/languages/{code}.json" for code in WORKSPACE_LANGUAGES)


def reports(original: bytes, source: dict[str, bytes]) -> dict[str, bytes]:
    if digest(original) != audit_citations.RELEASE:
        raise ValueError("incorrect original ZIP")
    if not ADDITIONS <= source.keys():
        raise ValueError("incomplete toolkit additions")
    paths = list(PAGES) + [f"reader-tasks/{task}.zip" for task in TASKS]
    with ZipFile(BytesIO(original)) as frozen:
        prefix = "Veritas-0.3.0/"
        # Keep every package and evidence file byte-identical to the frozen benchmark.
        for folder in ("veritas/", "benchmark/", "reference/", "challenge/", "stress/", "examples/"):
            expected = {p.removeprefix(prefix): frozen.read(p) for p in frozen.namelist()
                        if p.startswith(prefix + folder) and not p.endswith("/")}
            actual = {p: engine_030.original(p, data) for p, data in source.items() if p.startswith(folder) and p not in ADDITIONS}
            if not expected or actual != expected:
                raise ValueError(f"changed stable files under {folder}")
        return {path: frozen.read(prefix + path) for path in paths}


def manifest(files):
    return "".join(f"{digest(content)}  {name}\n" for name, content in sorted(files.items())).encode()


def put(files, prefix, contents):
    for key, content in contents.items():
        name = prefix + "/" + key
        if name in files or "\\" in name or ":" in name or set(name.split("/")) & {"", ".", ".."}:
            raise ValueError(f"invalid or repeated collection member {name}")
        files[name] = content


def assemble(release: Path, commit: str, source: dict[str, bytes], tmp: Path):
    from . import collection_guides as guides
    from . import collection_page as start

    wheel = read_file(release / WHEEL)
    if digest(wheel) != WHEEL_SHA:
        raise ValueError("expected the unchanged 0.3.0 wheel")
    audit = package_citations.artifacts(release / package_citations.ORIGINAL)
    original = audit[package_citations.ORIGINAL]
    pages = reports(original, source)
    pages["WORDINGS.html"] = wording_review(tmp)
    checked = start.review_content(audit["review.html"])
    files = {
        "index.html": start.render("en", checked, WHEEL),
        "index.cs.html": start.render("cs", checked, WHEEL),
        "OPEN-ME.txt": source["docs/collection-start.txt"],
        "verify.py": source["tools/collection_verify.py"],
    }
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        for name in guides.GUIDES:
            guide = source[f"docs/{name}{suffix}.md"]
            files[f"guides/{name}{suffix}.html"] = guides.render(name, lang, guide)
    put(files, "developer", source)
    put(files, "audit", audit)
    put(files, "explore", pages)

    kits = tmp / "kits"
    package_operator.build(kits)
    share = {WHEEL: wheel}
    for name in (package_operator.OPERATOR, package_operator.DEMO):
        share[name + ".zip"] = read_file(kits / (name + ".zip"))
    share["SHA256SUMS"] = manifest(share)
    put(files, "share", share)
    prefix = package_operator.DEMO + "/"
    with ZipFile(BytesIO(share[package_operator.DEMO + ".zip"])) as demo:
        contents = {p.removeprefix(prefix): demo.read(p) for p in demo.namelist() if p.startswith(prefix)}
        if len(contents) != len(demo.infolist()):
            raise ValueError("unexpected reader demo contents")
    put(files, "reader-demo", contents)
    files["BUILD.txt"] = (
        f"Veritas Table Bench 0.3.0 / Complete offline collection\n\n"
        f"Companion source commit   {commit}\n"
        f"Original benchmark commit {audit_citations.SOURCE}\n"
        f"Original ZIP SHA-256      {audit_citations.RELEASE}\n"
        f"Original wheel SHA-256    {WHEEL_SHA}\n"
        f"Wordings replay plan      {REPLAY_PLAN}\n"
        f"Wordings HTML SHA-256     {WORDINGS_SHA}\n\n"
        "The developer folder contains the 1.9.0 toolkit. The study engine remains at 0.3.0.\n"
        "The original data, training artifacts and recorded studies are byte-identical.\n"
        "The Wordings report uses a retrospective plan to check the recorded first replies.\n"
        "It does not establish prospective registration of any historical result.\n\n"
        "Složka developer obsahuje nástroje 1.9.0 s původním hodnoticím postupem 0.3.0.\n"
        "Původní data, soubory z trénování a studie se po bajtech shodují. U přehledu šesti\n"
        "formulací byl plán pro kontrolu prvních odpovědí vytvořen zpětně.\n"
    ).encode()
    files["SHA256SUMS"] = manifest(files)
    return files


def build(release: Path, out: Path) -> None:
    from .collection_links import check

    commit, source = source_snapshot()
    with _new_output(out) as directory, TemporaryDirectory() as temp:
        files = assemble(release, commit, source, Path(temp))
        count, links, anchors, tasks = check(files)
        if count != 17 or tasks != 7:
            raise ValueError("missing local reports or reader downloads")
        if source_snapshot()[0] != commit:
            raise ValueError("source changed during the build")
        archive = directory / (NAME + ".zip")
        write_zip(archive, files)
        with ZipFile(archive) as bundle:
            if len(bundle.infolist()) != len(files):
                raise ValueError("incorrect number of collection files")
            for name, data in files.items():
                if bundle.read(f"{NAME}/{name}") != data:
                    raise ValueError(f"incorrect archive member {name}")
        (directory / "SHA256SUMS").write_bytes(manifest({archive.name: read_file(archive)}))
        print(f"{count} pages, {links} local links, {anchors} fragments, {tasks} embedded task ZIPs.")
        print(f"{len(files)} files including SHA256SUMS. Manifest SHA-256 {digest(files['SHA256SUMS'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="directory containing the original ZIP and wheel")
    parser.add_argument("--out", type=Path, required=True, help="new collection build folder")
    args = parser.parse_args()
    try:
        build(args.release, args.out)
        print(read_file(args.out / "SHA256SUMS").decode(), end="")
    except (ValueError, OSError, BadZipFile, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
