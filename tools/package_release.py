"""Build a ZIP and wheel from a clean Veritas commit, without publishing anything."""

import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from veritas import __version__
from veritas.cli import _new_output
from veritas.protocol import Requests

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def write_zip(path, files):
    """Use stable paths, order, attributes and dates, independent of checkout time."""
    with ZipFile(path, "x") as archive:
        for name, content in sorted(files.items()):
            item = ZipInfo(f"{path.stem}/{name}")
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, content, compress_type=ZIP_DEFLATED, compresslevel=9)


def reader_download(packet, path, count):
    """Only distribute a validated, key-free, single-turn packet to readers."""
    checked = Requests.load(packet)
    if len(checked.records) != count:
        raise ValueError(f"expected {count} requests")
    names = ("TASK.txt", "packet.json", "requests.jsonl")
    write_zip(path, {name: (packet / name).read_bytes() for name in names})
    return path.read_bytes()


def build(target):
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

        replay, example = Path(tmp) / "replay", Path(tmp) / "example"
        run("-BS", "-m", "tools.replay", "--out", replay)
        if files["START.html"] != (replay / "START.html").read_bytes():
            raise ValueError("START.html does not match the committed sources")
        run("-BS", "-m", "tools.language_demo", "--both", "--out", example)
        files["CS-EN.html"] = (example / "CS-EN.html").read_bytes()
        study, public = Path(tmp) / "study", Path(tmp) / "public"
        run("-BS", "-m", "tools.reproduce_study", "--rerun", "--out", study)
        files["STUDY.html"] = (study / "STUDY.html").read_bytes()
        run("-BS", "-m", "veritas", "study", "prepare", "--out", public)
        for name, packet, count in (("Public-500", public, 500), ("Depots-864", study / "draw/packet", 864)):
            files[f"reader-tasks/{name}.zip"] = reader_download(packet, Path(tmp) / f"{name}.zip", count)
        files["BUILD.txt"] = f"Veritas Table Bench {__version__}\nGit commit {commit}\n".encode()
        write_zip(out / f"Veritas-{__version__}.zip", files)
        run("-m", "pip", "wheel", "--no-deps", "--no-index", "--no-build-isolation",
            "--wheel-dir", out, ".")
        wheel = out / f"veritas_table_bench-{__version__}-py3-none-any.whl"
        if not wheel.is_file():
            raise ValueError("wheel name does not match the version being packaged")
        checksums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                            for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_text(checksums, encoding="ascii", newline="\n")
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        commit = build(args.out)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f"Built {__version__} from {commit} in {args.out}")


if __name__ == "__main__":
    main()
