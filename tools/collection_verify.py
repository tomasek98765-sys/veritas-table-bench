"""Verify the original files of a trusted complete Veritas collection, without executing them."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys


def regular(path: Path) -> bool:
    attributes = getattr(path.lstat(), "st_file_attributes", 0)
    return not path.is_symlink() and not attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)


def exact_tree(root: Path, checked: set[str]) -> None:
    """Check only the expected directories. Do not descend into or list extra user data."""
    expected = {root: {"SHA256SUMS"}}
    for name in checked:
        folder = root
        for part in name.split("/"):
            expected.setdefault(folder, set()).add(part)
            folder = folder / part
    for folder in sorted(expected):
        entries = expected[folder]
        if not regular(folder) or not folder.is_dir():
            raise ValueError("directory layout changed")
        # No recursion through an unexpected path or link, even when reporting a failure.
        for child in folder.iterdir():
            if child.name not in entries or not regular(child):
                raise ValueError("unexpected entry, link or spelling in a strict verification")
            entries.remove(child.name)
        if entries:
            raise ValueError("missing entry in a strict verification")


def audit(root: Path, expected: str | None = None, *, strict=False) -> dict:
    if strict and not regular(root):
        raise ValueError("strict verification requires a regular root directory")
    root = root.resolve()
    manifest = root / "SHA256SUMS"
    if not regular(manifest) or not manifest.is_file() or manifest.stat().st_size > 1024 * 1024:
        raise ValueError("invalid SHA256SUMS file")
    raw = manifest.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError("SHA256SUMS differs from the separately recorded digest")
    if not raw.endswith(b"\n"):
        raise ValueError("expected a complete SHA256SUMS list")
    checked = {}
    names = {manifest.name.casefold()}
    for line in raw.decode("utf-8").splitlines():
        checksum, sep, name = line.partition("  ")
        segments = name.split("/")
        if (not sep or not re.fullmatch("[a-f0-9]{64}", checksum) or name.casefold() in names
                or any(s in ("", ".", "..") or "\\" in s or ":" in s or "\x00" in s for s in segments)):
            raise ValueError("invalid or repeated file entry")
        checked[name] = checksum
        names.add(name.casefold())
    for name, checksum in checked.items():
        segments = name.split("/")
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
    if not {"index.html", "index.cs.html", "verify.py"}.issubset(checked):
        raise ValueError("missing collection entry points")
    if strict:
        exact_tree(root, set(checked))
    return dict(schema="veritas-collection-check-v1", ok=True, strict=strict, files=len(checked),
                manifest_sha256=sha256(raw).hexdigest(), matched_supplied_digest=expected is not None)


def verify(root: Path, expected: str | None = None, *, strict=False) -> int:
    return audit(root, expected, strict=strict)["files"]


def main(argv=None) -> int:
    # A redirected Windows log can use a code page without Czech letters.
    # Preserve the console and streams supplied by callers.
    if argv is None:
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure") and not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--manifest-sha256", help="optional, independently recorded SHA-256 of SHA256SUMS")
    parser.add_argument("--strict", action="store_true", help="require a clean extraction with no extra entries")
    parser.add_argument("--json", action="store_true", help="print a machine-readable check without local paths")
    args = parser.parse_args(argv)
    try:
        record = audit(Path(__file__).absolute().parent, args.manifest_sha256, strict=args.strict)
    except (ValueError, OSError, RuntimeError) as exc:
        if args.json:
            print(json.dumps(dict(schema="veritas-collection-check-v1", ok=False, strict=args.strict),
                             sort_keys=True))
        else:
            print(f"Verification failed / Kontrola selhala. {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(record, sort_keys=True))
        return 0
    count = record["files"]
    if args.strict:
        print(f"Verified {count} listed files. Exact directory contents matched.")
        print(f"Počet ověřených souborů je {count}. Obsah složek přesně odpovídá.")
    else:
        print(f"Verified {count} listed files. Extra files are outside this check.")
        print(f"Počet ověřených souborů je {count}. Soubory mimo seznam se nekontrolují.")
    print("SHA256SUMS SHA-256", record["manifest_sha256"])
    if args.manifest_sha256 is None:
        print("Local consistency only. Verify the source separately.")
        print("Ověřena jen místní shoda. Původ ověř zvlášť.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
