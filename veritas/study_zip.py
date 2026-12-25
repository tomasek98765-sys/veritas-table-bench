"""The three public packet members, read directly into memory without extraction."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import stat
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo
import zlib

from .protocol import MAX_BYTES, read_file

LIMITS = {"TASK.txt": 4096, "packet.json": 4096, "requests.jsonl": MAX_BYTES}


def read(path: Path) -> dict[str, bytes]:
    """Accept the three files at the root or under one common directory."""
    raw = read_file(path, MAX_BYTES + 1024 * 1024)
    try:
        with ZipFile(BytesIO(raw)) as archive:
            items = archive.infolist()
            if len(items) not in (3, 4):
                raise ValueError("expected only TASK.txt, packet.json and requests.jsonl in the reader ZIP")
            members: dict[str, ZipInfo] = {}
            roots = set()
            for item in items:
                name = item.filename
                parts = name.rstrip("/").split("/")
                if (name != item.orig_filename or "\\" in name or ":" in name
                        or set(parts) & {"", ".", ".."} or len(parts) > 2):
                    raise ValueError("invalid path in reader ZIP")
                mode = stat.S_IFMT(item.external_attr >> 16) if item.create_system == 3 else 0
                if item.is_dir():
                    if len(parts) != 1 or name != parts[0] + "/" or mode not in (0, stat.S_IFDIR) or item.file_size:
                        raise ValueError("unexpected directory in reader ZIP")
                    roots.add(parts[0])
                    continue
                roots.add(parts[0] if len(parts) == 2 else "")
                leaf = parts[-1]
                if leaf not in LIMITS or leaf in members or mode not in (0, stat.S_IFREG):
                    raise ValueError("unexpected or duplicate file in reader ZIP")
                if (item.flag_bits & 1 or item.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                        or item.file_size > LIMITS[leaf]):
                    raise ValueError("encrypted, unsupported or oversized file in reader ZIP")
                members[leaf] = item
            if len(roots) != 1 or set(members) != set(LIMITS):
                raise ValueError("expected the three reader ZIP files together in one folder")
            return {name: archive.read(item) for name, item in members.items()}
    except (BadZipFile, EOFError, RuntimeError, zlib.error) as exc:
        raise ValueError("could not read the study packet ZIP") from exc


def pack(files: dict[str, bytes]) -> bytes:
    """Keep the same three files, paths and timestamps on disk and in an offline review."""
    if set(files) != set(LIMITS) or any(len(files[name]) > limit for name, limit in LIMITS.items()):
        raise ValueError("invalid reader ZIP files or size")
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name, content in sorted(files.items()):
            item = ZipInfo("Reader/" + name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def write(path: Path, files: dict[str, bytes]) -> None:
    if path.suffix.lower() != ".zip":
        raise ValueError("use a .zip filename with study prepare --zip")
    data = pack(files)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
