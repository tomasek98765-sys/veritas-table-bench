"""Build complete and single-page downloads and an installable wheel without network access."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from veritas import CLASSIC_VERSION
from veritas.cli import _new_output
from veritas.protocol import digest, read_file
from . import collection, package_release, queue_demo, research, verify_release
from .audit_citations import require

BASE = "Veritas-" + CLASSIC_VERSION
WHEEL = f"veritas_table_bench-{CLASSIC_VERSION}-py3-none-any.whl"
LANGUAGE_ZIP = f"Veritas-Languages-{CLASSIC_VERSION}.zip"


def integrate(files, core: Path, commit: str):
    """Use one snapshot for the source, interactive reports, CLI and evidence."""
    root = BASE + "/"
    classic = verify_release.contents(read_file(core / (BASE + ".zip")), root)
    actual = {name.removeprefix("developer/"): data for name, data in files.items()
              if name.startswith("developer/")}
    for name, data in actual.items():
        require(classic.get(name) == data, "different release source " + name)
    for name in collection.PAGES:
        files["explore/" + name] = classic[name]
    for task in collection.TASKS:
        packet = "reader-tasks/" + task + ".zip"
        require(classic[packet] == files["explore/" + packet], "the original reader packet changed")

    require(classic["BUILD.txt"] == f"Veritas Table Bench {CLASSIC_VERSION}\nGit commit {commit}\n".encode(),
            "inconsistent toolkit commit")
    _, queues = queue_demo.review()
    collection.put(files, "review", queues)
    files["STUDIES.txt"] = files["BUILD.txt"]
    files["BUILD.txt"] = classic["BUILD.txt"]
    files["share/" + WHEEL] = read_file(core / WHEEL)
    files["share/SHA256SUMS"] = collection.manifest({
        name.removeprefix("share/"): data for name, data in files.items()
        if name.startswith("share/") and name != "share/SHA256SUMS"
    })
    for lang, suffix in research.LANGUAGES:
        key = "index" + suffix + ".html"
        anchor = b'<a href="developer/docs/submissions.md">'
        require(files[key].count(anchor) == 1, "missing contributor link")
        label = "Install the Python toolkit" if lang == "en" else "Instalace nástrojů pro Python"
        link = f'<a href="share/{WHEEL}" download>{label} · {CLASSIC_VERSION} · wheel</a>'
        tool = "Review tool" if lang == "en" else "Kontrola odpovědí"
        link += f'\n    <a href="review/Veritas-Queue.pyz" download>{tool} · Python</a>'
        files[key] = files[key].replace(anchor, link.encode() + b"\n    " + anchor)
    files["SHA256SUMS"] = collection.manifest({k: v for k, v in files.items() if k != "SHA256SUMS"})


def build(baseline: Path, out: Path, *, archive_only: bool = False) -> str:
    """Stage atomically. Never overwrite an earlier release or include local work files."""
    commit, source = collection.source_snapshot()
    with TemporaryDirectory() as work, _new_output(out.resolve()) as stage:
        tmp = Path(work)
        core = tmp / "core"
        if archive_only:
            print("Local preview using archived responses. Fresh classifier checks are deferred.")
        require(package_release.build(core, archive_only=archive_only) == commit,
                "checkout changed during package build")
        files = research.assemble(baseline.resolve(), commit, source, tmp)
        integrate(files, core, commit)
        checked = research.navigation(files)
        print("Pages, local links, fragments and embedded tasks", *checked)
        path = stage / (BASE + ".zip")
        package_release.write_zip(path, files)
        count = research.verify_archive(path, files, tmp / "inspection")
        print(count, "verified files and SHA256SUMS")
        for name in (BASE + ".html", WHEEL, LANGUAGE_ZIP):
            (stage / name).write_bytes(read_file(core / name))
        downloads = {item.name: read_file(item) for item in stage.iterdir()}
        (stage / "SHA256SUMS").write_bytes(collection.manifest(downloads))
        result = verify_release.verify(stage, commit=commit)
        require(collection.source_snapshot() == (commit, source), "source changed during the release build")
        print("Source", commit)
        print("ZIP SHA-256", digest(downloads[path.name]))
        print("Internal manifest SHA-256", digest(files["SHA256SUMS"]))
        print("Download manifest SHA-256", result["manifest_sha256"])
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="directory with the original 0.3.0 ZIP and wheel")
    parser.add_argument("--out", type=Path, required=True, help="new directory for four downloads and SHA256SUMS")
    parser.add_argument("--archive-only", action="store_true",
                        help="local preview using recorded replies, defer classifier replication")
    args = parser.parse_args()
    try:
        build(args.baseline, args.out, archive_only=args.archive_only)
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
