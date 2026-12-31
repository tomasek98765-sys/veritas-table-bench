"""Build offline dashboards, a multilingual page, source ZIP and wheel without publishing."""

import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from veritas import __version__
from veritas.cli import _new_output
from veritas.protocol import Requests

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def _write_entries(path, entries):
    """Set metadata in the archive only. Keep the caller's file creation policy."""
    with ZipFile(path, "x") as archive:
        for name, content in entries:
            item = ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, content, compress_type=ZIP_DEFLATED, compresslevel=9)


def write_zip(path, files):
    """Use stable paths, order, attributes and dates, independent of checkout time."""
    _write_entries(path, ((f"{path.stem}/{name}", files[name]) for name in sorted(files)))


def write_wheel(path, payload, source):
    """Normalize our pure Python wheel while keeping every byte covered by RECORD."""
    from .verify_release import check_wheel, contents

    check_wheel(payload, __version__, source)
    files = contents(payload)
    # Keep package files first, followed by dist-info, with RECORD last.
    order = sorted(files, key=lambda n: (not n.startswith("veritas/"), n.endswith("/RECORD"), n))
    _write_entries(path, ((name, files[name]) for name in order))
    if contents(path.read_bytes()) != files:
        raise ValueError("wheel contents changed while normalizing ZIP metadata")


def reader_download(packet, path, count):
    """Only distribute a validated, key-free, single-turn packet to readers."""
    checked = Requests.load(packet)
    if len(checked.records) != count:
        raise ValueError(f"expected {count} requests")
    names = ("TASK.txt", "packet.json", "requests.jsonl")
    write_zip(path, {name: (packet / name).read_bytes() for name in names})
    return path.read_bytes()


def check_source_archive(path: Path, snapshot: dict[str, bytes]) -> int:
    """Require the same input files for Python source installs and a Git checkout."""
    expected = {name for name in snapshot if not name.startswith(".")}
    root = f"veritas_table_bench-{__version__}/"
    seen = set()
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            if member.isdir():
                continue
            name = member.name.removeprefix(root)
            if name == member.name or not member.isfile() or name in seen:
                raise ValueError(f"unexpected source distribution member: {member.name}")
            seen.add(name)
            if name in snapshot:
                with archive.extractfile(member) as item:
                    if snapshot[name] != item.read():
                        raise ValueError(f"source distribution changed {name}")
            elif name not in ("PKG-INFO", "setup.cfg") and not name.startswith("veritas_table_bench.egg-info/"):
                raise ValueError(f"extra file in source distribution: {name}")
    missing = sorted(expected - seen)
    if missing:
        raise ValueError("source distribution is missing " + ", ".join(missing))
    return len(expected)


def build(target, *, archive_only=False):
    if __version__ != "1.9.0":
        raise ValueError("the classic builder is frozen at 1.9.0, use python -m tools.studio.package")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("commit or set aside local changes first")
    commit = git("rev-parse", "HEAD").decode().strip()
    timestamp = git("show", "-s", "--format=%ct", commit).decode().strip()
    env = dict(os.environ, SOURCE_DATE_EPOCH=timestamp, PYTHONHASHSEED="0", PIP_NO_INDEX="1")
    env.pop("PYTHONPATH", None)
    with _new_output(target.resolve()) as out, TemporaryDirectory() as tmp:
        source = Path(tmp) / "source"
        with ZipFile(BytesIO(git("-c", "core.autocrlf=false", "archive", "--format=zip", commit))) as snapshot:
            snapshot.extractall(source)
            files = {item.filename: snapshot.read(item) for item in snapshot.infolist() if not item.is_dir()}

        def run(*args):
            subprocess.run([sys.executable, *map(str, args)], cwd=source, env=env, check=True)

        # Build inside the committed snapshot. The intermediate sdist contains
        # timestamps and generated metadata, so only ship the reproducible outputs.
        sdist = Path(tmp) / "sdist"
        sdist.mkdir()
        run("-B", "-c", "import sys, setuptools.build_meta as backend; backend.build_sdist(sys.argv[1])", sdist)
        archive = sdist / f"veritas_table_bench-{__version__}.tar.gz"
        checked = check_source_archive(archive, files)
        print(f"Verified {checked} files in the Python source distribution.")
        replay, portable = Path(tmp) / "replay", Path(tmp) / "portable"
        run("-BS", "-m", "tools.evidence_audit")
        run("-BS", "-m", "experiments.edits.prefix")
        run("-IBS", "tools/audit_study.py")
        run("-IBS", "tools/audit_tables.py")
        run("-IBS", "tools/audit_territories.py")
        run("-BS", "-m", "tools.replay", "--out", replay)
        if files["START.html"] != (replay / "START.html").read_bytes():
            raise ValueError("START.html does not match the committed sources")
        # A small ZIP downloads as a file even on hosts that serve raw HTML as text.
        from .world.page import page
        from .world.portable import PAGE
        if files[PAGE] != page():
            raise ValueError("run python -BS -m tools.world.page before packaging")
        write_zip(out / f"Veritas-Languages-{__version__}.zip", {PAGE: files[PAGE]})
        mode = ["--archive-only"] if archive_only else []
        run("-BS", "-m", "tools.portable", "--include-files", "--out", portable, *mode)
        for name in ("index.html", "Veritas.html", "CS-EN.html", "STUDY.html", "TABLES.html", "TERRITORIES.html",
                     "reader-tasks/Public-500.zip", "reader-tasks/Depots-864.zip", "reader-tasks/Wordings-5184.zip",
                     "reader-tasks/Tables-576.zip", "reader-tasks/Territories-80.zip"):
            if name in files:
                raise ValueError(f"generated file would replace committed source: {name}")
            files[name] = (portable / name).read_bytes()
        files["BUILD.txt"] = f"Veritas Table Bench {__version__}\nGit commit {commit}\n".encode()
        write_zip(out / f"Veritas-{__version__}.zip", files)
        (out / f"Veritas-{__version__}.html").write_bytes(files["Veritas.html"])
        wheels = Path(tmp) / "wheels"
        wheels.mkdir()
        run("-m", "pip", "wheel", "--no-deps", "--no-index", "--no-build-isolation",
            "--wheel-dir", wheels, archive)
        wheel = out / f"veritas_table_bench-{__version__}-py3-none-any.whl"
        if {p.name for p in wheels.iterdir()} != {wheel.name} or not (wheels / wheel.name).is_file():
            raise ValueError("wheel name does not match the version being packaged")
        write_wheel(wheel, (wheels / wheel.name).read_bytes(), files)
        checksums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                            for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_text(checksums, encoding="ascii", newline="\n")
        run("-IBS", "tools/verify_release.py", out, "--commit", commit)
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        commit = build(args.out)
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        parser.error(str(exc))
    print(f"Built {__version__} from {commit} in {args.out}")


if __name__ == "__main__":
    main()
