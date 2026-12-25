"""Stage only reader inputs, then run the frozen classifiers in separate fresh processes."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from veritas.cli import _new_output
from veritas.protocol import Requests, digest, encoded
from veritas.submission import Submission

ROOT = Path(__file__).resolve().parents[1]
READERS = ("bayes", "tree")


def stage(folder: Path, packet: Requests, name: str) -> dict[str, str]:
    """Directory separation for reproducibility. This is not an OS security boundary."""
    if name not in READERS:
        raise ValueError("unknown classifier")
    model_root = ROOT / "examples/study/models"
    choices = [
        *(ROOT / "veritas").glob("*.py"), ROOT / "tools/__init__.py", ROOT / "tools/learned_reader.py",
        model_root / (name + ".json"), model_root / "training-ids.txt",
    ]
    for source in choices:
        dest = folder / source.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    (folder / "packet").mkdir()
    packet.write(folder / "packet")
    return {p.relative_to(folder).as_posix(): digest(p.read_bytes()) for p in sorted(folder.rglob("*"))
            if p.is_file()}


def run(packet_dir: Path, out: Path, exposure: str) -> None:
    if out.resolve().is_relative_to(packet_dir.resolve()):
        raise ValueError("place results outside the packet")
    packet = Requests.load(packet_dir)
    if out.exists() or out.is_symlink():
        raise ValueError(f"{out} already exists. Choose a new folder.")
    # Keep completed submissions even if another process fails subsequently.
    out.mkdir(parents=True)
    for name in READERS:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            inventory = stage(root, packet, name)
            (out / f"inputs-{name}.json").write_bytes(encoded(inventory) + b"\n")
            subprocess.run([sys.executable, "-EBS", "-m", "tools.learned_reader",
                            "--model", name, "--packet", "packet", "--exposure", exposure, "--out", "submission"],
                           cwd=root, check=True)
            verified = Submission.load(packet, root / "submission")
            with _new_output(out / name) as target:
                verified.write(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new directory for raw replies and input hashes")
    parser.add_argument("--exposure", choices=("public", "unknown", "unseen", "trained"), default="public",
                        help="default public. Use unseen only for a prospectively held-out draw.")
    args = parser.parse_args()
    try:
        run(args.packet, args.out, args.exposure)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
