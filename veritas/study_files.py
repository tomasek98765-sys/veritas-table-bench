"""Collect unedited, one-file-per-request replies without access to a reference set."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re

from .batches import is_link
from .packets import _inventory
from .protocol import MAX_BYTES, OUTCOMES, Requests, encoded, read_file

# A pending marker reserves a request before it reaches the reader. No answer
# or failure is inferred from an interrupted attempt.
_SUFFIX = {".txt": "response", ".pending": "pending",
           **{"." + name: name for name in OUTCOMES if name != "response"}}


def _name(uid: str) -> str:
    if not re.fullmatch(r"q-[0-9a-f]{24}", uid):
        raise ValueError("invalid study request ID")
    return uid + ".txt"


def split(packet: Requests, folder: Path) -> None:
    """Write each verified prompt verbatim, including the final newline."""
    prompts = folder / "prompts"
    prompts.mkdir()
    (folder / "replies").mkdir()
    for request in packet.records:
        with (prompts / _name(request["id"])).open("xb") as stream:
            stream.write(request["prompt"].encode("utf-8"))


def _directory(path: Path) -> None:
    if is_link(path) or not path.is_dir():
        raise ValueError(f"{path}: expected a regular directory")


@dataclass
class Progress:
    requests_sha256: str
    records: list[dict]
    missing: list[str]
    pending: list[str]

    def summary(self) -> dict:
        counts = Counter(r["outcome"] for r in self.records)
        return {"schema": "veritas-study-progress-v1", "requests_sha256": self.requests_sha256,
                "total": len(self.records) + len(self.missing) + len(self.pending),
                "recorded": len(self.records), "outcomes": {k: counts[k] for k in OUTCOMES},
                "missing": self.missing, "pending": self.pending}

    def complete(self) -> list[dict]:
        if self.missing or self.pending:
            raise ValueError(f"incomplete run, {len(self.missing)} missing and {len(self.pending)} pending. "
                             "Use study progress before collecting.")
        return self.records


def inspect_workspace(packet: Requests, folder: Path) -> Progress:
    """Check all prompts before counting outcomes. Do not grade or modify anything."""
    _directory(folder)
    if {p.name for p in folder.iterdir()} != {"prompts", "replies"}:
        raise ValueError("expected only prompts/ and replies/ in the study workspace")
    prompts, replies = folder / "prompts", folder / "replies"
    _directory(replies)
    ids = {r["id"] for r in packet.records}
    _inventory(prompts, {_name(uid) for uid in ids})
    for request in packet.records:
        uid = request["id"]
        expected = request["prompt"].encode("utf-8")
        if read_file(prompts / (uid + ".txt"), len(expected) + 1) != expected:
            raise ValueError(f"{uid}: prompt differs from the packet")

    paths = {}
    for path in replies.iterdir():
        if path.stem not in ids or path.suffix not in _SUFFIX:
            raise ValueError(f"unexpected reply file {path.name!r}")
        if path.stem in paths:
            raise ValueError(f"{path.stem}: more than one outcome for one request")
        paths[path.stem] = path

    result = Progress(packet.sha256, [], [], [])
    remaining = MAX_BYTES
    for request in packet.records:
        uid = request["id"]
        path = paths.get(uid)
        if path is None:
            result.missing.append(uid)
            continue
        state = _SUFFIX[path.suffix]
        if state == "response":
            # Text mode would silently convert CRLF or CR, changing the raw reply.
            output = read_file(path, remaining).decode("utf-8")
        else:
            if read_file(path, 1):
                raise ValueError(f"{uid}: a {state} marker must be empty")
            if state == "pending":
                result.pending.append(uid)
                continue
            output = None
        row = {"id": uid, "prompt_sha256": request["prompt_sha256"], "outcome": state, "output": output}
        remaining -= len(encoded(row)) + 1
        if remaining < 0:
            raise ValueError("collected responses exceed the submission size limit")
        result.records.append(row)
    return result
