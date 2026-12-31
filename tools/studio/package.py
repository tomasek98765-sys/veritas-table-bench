"""Build private Studio downloads from a clean Git snapshot and an already verified classic ZIP.

All inputs are local. This command has no publishing step.
"""
from __future__ import annotations

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from tools.package_release import ROOT, _write_entries, check_source_archive, git, write_wheel, write_zip
from tools.verify_release import inventory, require
from veritas import __version__
from veritas.cli import _new_output
from veritas.studio import webpage
from . import bridge, landing, verify, worksheet


def snapshot():
    """Never package ignored work files, symlinks, submodules or uncommitted changes."""
    require(Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() == ROOT,
            "build from the repository root")
    require(not git("status", "--porcelain", "--untracked-files=normal"), "commit the intended changes first")
    commit = git("rev-parse", "HEAD").decode("ascii").strip()
    entries = git("ls-tree", "-r", "-z", commit).split(b"\0")
    names = set()
    for entry in entries:
        if entry:
            require(entry.startswith(b"100644 blob "), "only ordinary source files are allowed")
            names.add(entry.split(b"\t", 1)[1].decode("ascii"))
    payload = git("-c", "core.autocrlf=false", "archive", "--format=zip", commit)
    with ZipFile(BytesIO(payload)) as archive:
        require(archive.comment.decode("ascii") == commit, "Git snapshot changed")
        source = {f.filename: archive.read(f) for f in archive.infolist() if not f.is_dir()}
        require(source.keys() == names, "source inventory differs from the committed snapshot")
    verify.public_tree(source)
    for name, data in source.items():
        path = ROOT / name
        require(not path.is_symlink() and path.is_file() and path.read_bytes() == data,
                "use an unmodified LF checkout")
    return commit, source


def build_wheel(source, commit, dest, work):
    """Use disposable copies for both packaging stages. Never update the checkout."""
    checkout = work / "source"
    packages = work / "packages"
    packages.mkdir()
    for name, data in source.items():
        file = checkout / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    timestamp = git("show", "-s", "--format=%ct", commit).decode("ascii").strip()
    env = dict(os.environ, SOURCE_DATE_EPOCH=timestamp, PYTHONHASHSEED="0", PIP_NO_INDEX="1",
               PIP_NO_CACHE_DIR="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    def run(*args):
        subprocess.run([sys.executable, "-B", *map(str, args)], cwd=checkout, env=env, check=True)

    run("-c", "import sys, setuptools.build_meta as backend; backend.build_sdist(sys.argv[1])", packages)
    archive = packages / f"veritas_table_bench-{__version__}.tar.gz"
    count = check_source_archive(archive, source)
    run("-m", "pip", "wheel", "--no-deps", "--no-index", "--no-build-isolation", "--wheel-dir", packages, archive)
    require(set(packages.iterdir()) == {archive, packages / verify.WHEEL}, "unexpected package output")
    write_wheel(dest, (packages / verify.WHEEL).read_bytes(), source)
    return count


def complete(commit, source, classic, app, wheel):
    """Keep 1.9.0 usable in place, with all original bytes and relative paths."""
    files = {"developer/" + k: v for k, v in source.items()}
    files.update({"classic/" + k: v for k, v in classic.items()})
    files.update(verify.local_copies(source))
    # A participant should never need the observer sheet, the answer guide or a private project.
    participant = BytesIO()
    _write_entries(participant, [(f"{landing.PARTICIPANT}/TASK.txt", files["tryout/TASK.txt"]),
                                 (f"{landing.PARTICIPANT}/{landing.APP}", app)])
    files[verify.HANDOUT] = participant.getvalue()
    files.update({path: landing.page(code) for code, path in landing.PAGES.items()})
    files["BUILD.txt"] = verify.build_info(commit, source)
    files[landing.APP] = app
    files["install/" + verify.WHEEL] = wheel
    verify.portable(files)
    files["SHA256SUMS"] = inventory(files)
    return files


def build(previous, out):
    require(not out.exists() and not out.is_symlink(), "choose a fresh output directory")
    require(not out.resolve().is_relative_to(ROOT) or out.resolve().is_relative_to(ROOT / "dist")
            or out.resolve().is_relative_to(ROOT / "runs"), "use an external or ignored build directory")
    commit, source = snapshot()
    old = verify.baseline(previous)
    bridge.check()
    worksheet.verify()
    app = webpage.build()
    with _new_output(out.absolute()) as stage, TemporaryDirectory() as work:
        target = stage / verify.WHEEL
        count = build_wheel(source, commit, target, Path(work))
        (stage / verify.HTML).write_bytes(app)
        write_zip(stage / verify.QUICK, {landing.APP: app})
        full = complete(commit, source, old, app, target.read_bytes())
        write_zip(stage / verify.ZIP, full)
        listing = inventory({p.name: p.read_bytes() for p in stage.iterdir()})
        (stage / "SHA256SUMS").write_bytes(listing)
        record = verify.verify(stage, commit=commit, trusted_source=source)
        require(record["downloads_sha256"] == verify.sha(listing), "output changed during assembly")
        require(snapshot() == (commit, source), "checkout changed during assembly")
    return dict(record, source_distribution_files=count)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--classic", type=Path, required=True, help="pinned Veritas-1.9.0.zip, kept intact")
    cli.add_argument("--out", type=Path, required=True, help="new directory for four downloads and SHA256SUMS")
    args = cli.parse_args(argv)
    try:
        result = build(args.classic, args.out)
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as error:
        cli.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
