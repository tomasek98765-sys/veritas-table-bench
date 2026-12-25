"""Verify the original files of a trusted complete Veritas collection, without executing them."""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re
import stat
import sys


def regular(path: Path) -> bool:
    attributes = getattr(path.lstat(), "st_file_attributes", 0)
    return not path.is_symlink() and not attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)


def verify(root: Path, expected: str | None = None) -> int:
    root = root.resolve()
    manifest = root / "SHA256SUMS"
    if not regular(manifest) or not manifest.is_file() or manifest.stat().st_size > 1024 * 1024:
        raise ValueError("invalid SHA256SUMS file")
    raw = manifest.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError("SHA256SUMS differs from the separately recorded digest")
    if not raw.endswith(b"\n"):
        raise ValueError("expected a complete SHA256SUMS list")
    checked = set()
    for line in raw.decode("utf-8").splitlines():
        checksum, sep, name = line.partition("  ")
        segments = name.split("/")
        if (not sep or not re.fullmatch("[a-f0-9]{64}", checksum) or name in checked or name == manifest.name
                or any(s in ("", ".", "..") or "\\" in s or ":" in s or "\x00" in s for s in segments)):
            raise ValueError("invalid or repeated file entry")
        path = root
        for part in segments:
            path = path / part
            if not regular(path):
                raise ValueError(f"link instead of a regular path at {name}")
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError(f"invalid file {name}")
        h = sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                h.update(block)
        if h.hexdigest() != checksum:
            raise ValueError(f"changed file {name}")
        checked.add(name)
    if not {"index.html", "index.cs.html", "verify.py"}.issubset(checked):
        raise ValueError("missing collection entry points")
    return len(checked)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-sha256", help="optional, independently recorded SHA-256 of SHA256SUMS")
    args = parser.parse_args()
    try:
        count = verify(Path(__file__).resolve().parent, args.manifest_sha256)
        print(f"Verified {count} listed files. Extra files are outside this check.")
        print(f"Počet ověřených souborů je {count}. Soubory mimo seznam se nekontrolují.")
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Verification failed / Kontrola selhala. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
