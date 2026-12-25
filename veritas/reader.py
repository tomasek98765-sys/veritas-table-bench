"""Collect one raw text reply per prompt with a caller-supplied Python function.

No model clients, grading, reference files, automatic retries or network calls.
Use one writer per private directory on a local filesystem. A marker is saved
before invoking the reader so a stopped call cannot be replayed by a resume.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from inspect import iscoroutinefunction
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import STUDY_VERSION
from .batches import is_link
from .cli import _new_output
from .protocol import MAX_BYTES, PROTOCOL, Requests, digest, encoded, object_from, read_file
from .submission import Submission, validate_system


class NoReply(Enum):
    """Use only if the original attempt did not return any text."""

    TIMEOUT = "timeout"
    REFUSAL = "refusal"
    CONTEXT_LIMIT = "context_limit"
    TRANSPORT_ERROR = "transport_error"


class PendingAttempt(ValueError):
    """A call may already have reached the reader. Never repeat it implicitly."""

    def __init__(self, request_id: str):
        self.request_id = request_id
        super().__init__(f"{request_id}: pending first attempt. Check the original call before continuing.")


@dataclass(frozen=True)
class Progress:
    """Counts include unusable attempts. Only a complete run has a submission."""

    total: int
    recorded: int
    added: int
    requests_sha256: str
    submission: Path | None
    pending: str | None


def _save(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _names(folder: Path) -> set[str]:
    if is_link(folder) or not folder.is_dir():
        raise ValueError(f"{folder}: expected a regular directory")
    return {entry.name for entry in folder.iterdir()}


def _response(request: dict, result: str | NoReply) -> dict:
    if type(result) is str:
        outcome, output = "response", result
    elif isinstance(result, NoReply):
        outcome, output = result.value, None
    else:
        raise TypeError("return the original text or a NoReply member. The attempt remains pending.")
    return {"id": request["id"], "prompt_sha256": request["prompt_sha256"],
            "outcome": outcome, "output": output}


class _Session:
    def __init__(self, packet: Path, folder: Path, system: dict, expected_sha256: str | None, resume: bool):
        self.folder = folder.absolute()
        self.log = self.folder / "attempts"
        self.output = self.folder / "submission"
        if folder.resolve().is_relative_to(packet.resolve()):
            raise ValueError("place the reader directory outside its inputs")
        self.packet = Requests.load(packet)
        if expected_sha256 is not None and expected_sha256 != self.packet.sha256:
            raise ValueError("requests differ from the expected SHA-256 digest")
        validate_system(system)
        # Keep a private copy even if the caller later mutates its settings.
        self.system = object_from(encoded(system).decode(), "system")
        self.tasks = self.packet.records
        self.description = encoded({"schema": "veritas-reader-v1", "protocol": PROTOCOL,
                                    "version": STUDY_VERSION, "system": self.system,
                                    "requests_sha256": self.packet.sha256, "count": len(self.tasks)}) + b"\n"
        prospective = Submission(self.system, self.packet.sha256, dict.fromkeys(r["id"] for r in self.tasks))
        if len(self.description) > 16384 or len(encoded(prospective.manifest(b""))) + 1 > 16384:
            raise ValueError("reader metadata exceeds the size limit")
        if not resume:
            if folder.exists() or is_link(folder):
                raise ValueError("reader directory exists. Use resume=True only for the same run.")
            with _new_output(self.folder) as stage:
                (stage / "attempts").mkdir()
                _save(stage / "session.json", self.description)
                _save(stage / "TASK.txt", self.packet.instructions())
                _save(stage / "latest", digest(self.description).encode())
        self._restore()

    def _marker(self) -> bytes:
        return digest(self.previous + encoded([self.current["id"], self.current["prompt_sha256"]])).encode()

    @property
    def current(self) -> dict:
        return self.tasks[len(self.rows)]

    def _restore(self) -> None:
        expected = {"attempts", "session.json", "TASK.txt", "latest"}
        names = _names(self.folder)
        if names not in (expected, expected | {"submission"}):
            raise ValueError("unexpected reader directory contents")
        if (read_file(self.folder / "session.json", 16384) != self.description
                or read_file(self.folder / "TASK.txt", 4096) != self.packet.instructions()):
            raise ValueError("reader, version, task or settings differ from the saved session")
        entries = _names(self.log)
        self.rows = []
        self.remaining = MAX_BYTES
        self.previous = latest = digest(self.description).encode()
        self.pending = None
        for task in self.tasks:
            uid = task["id"]
            if uid + ".start" not in entries:
                break
            entries.remove(uid + ".start")
            latest = read_file(self.log / (uid + ".start"), 64)
            if latest != self._marker():
                raise ValueError(f"{uid}: changed attempt order or earlier reply")
            if uid + ".reply" not in entries:
                self.pending = uid
                break
            entries.remove(uid + ".reply")
            raw = read_file(self.log / (uid + ".reply"), self.remaining + 64)
            checksum, line = raw[:64], raw[64:]
            if checksum != digest(latest + line).encode() or not line.endswith(b"\n"):
                raise ValueError(f"{uid}: saved reply does not match its checksum")
            row = object_from(line[:-1].decode("utf-8"), "recorded reply")
            result = row.get("output") if row.get("outcome") == "response" else NoReply(row.get("outcome"))
            if encoded(_response(task, result)) + b"\n" != line:
                raise ValueError(f"{uid}: saved reply differs from its request")
            self.rows.append(row)
            self.previous = checksum
            self.remaining -= len(line)
        if entries or read_file(self.folder / "latest", 64) != latest:
            raise ValueError("attempts are missing, out of order or incomplete")
        if "submission" in names:
            run = Submission.load(self.packet, self.output)
            if len(self.rows) != len(self.tasks) or run.bytes() != b"".join(encoded(r) + b"\n" for r in self.rows):
                raise ValueError("submission differs from the recorded replies")
            if encoded(run.system) != encoded(self.system):
                raise ValueError("submission differs from this reader")
        self.before = len(self.rows)

    def start(self) -> None:
        uid = self.current["id"]
        marker = self._marker()
        # Exclusive creation claims this attempt. A second invocation cannot
        # replace the file even after the original worker has finished.
        _save(self.log / (uid + ".start"), marker)
        with NamedTemporaryFile(dir=self.folder, delete=False) as temp:
            temp.write(marker)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, self.folder / "latest")
        self.pending = uid

    def record(self, result: str | NoReply) -> None:
        uid = self.current["id"]
        row = _response(self.current, result)
        line = encoded(row) + b"\n"
        if len(line) > self.remaining:
            raise ValueError(f"{uid}: submission size limit exceeded. Preserve the original reply separately.")
        self.previous = digest(self._marker() + line).encode()
        _save(self.log / (uid + ".reply"), self.previous + line)
        self.rows.append(row)
        self.remaining -= len(line)
        self.pending = None

    def progress(self, *, publish: bool) -> Progress:
        added = len(self.rows) - self.before
        if added:
            expected = self.previous
            self._restore()
            if self.previous != expected or self.pending:
                raise ValueError("recorded attempts changed during collection")
        target = None
        if len(self.rows) == len(self.tasks):
            if self.output.exists():
                target = self.output
            elif publish:
                target = self.output
                submission = Submission.create(self.packet, self.system, self.rows)
                with _new_output(target) as stage:
                    submission.write(stage)
                Submission.load(self.packet, target)
        return Progress(len(self.tasks), len(self.rows), added, self.packet.sha256, target, self.pending)


def inspect_run(packet: str | Path, workspace: str | Path, *, system: dict,
                expected_sha256: str | None = None) -> Progress:
    """Verify saved results without creating files, contacting a reader or evaluating answers."""
    session = _Session(Path(packet), Path(workspace), system, expected_sha256, True)
    return session.progress(publish=False)


def run_reader(packet: str | Path, workspace: str | Path, respond: Callable[[str], str | NoReply], *,
               system: dict, expected_sha256: str | None = None, limit: int | None = None,
               resume: bool = False) -> Progress:
    """Call respond with one exact prompt at a time. Use resume=True for an existing run.

    Provide a fresh context per call and disable automatic retries in the reader.
    Exceptions propagate. Recover the first result with finish_pending if known.
    The returned submission directory contains only run.json and responses.jsonl.
    """
    if not callable(respond) or iscoroutinefunction(respond) or iscoroutinefunction(getattr(respond, "__call__", None)):
        raise TypeError("respond must be a synchronous callable")
    if type(resume) is not bool or (limit is not None and (type(limit) is not int or limit < 1)):
        raise ValueError("use a boolean resume and a positive integer limit")
    session = _Session(Path(packet), Path(workspace), system, expected_sha256, resume)
    if session.pending:
        raise PendingAttempt(session.pending)
    for task in session.tasks[session.before:][:limit]:
        session.start()
        session.record(respond(task["prompt"]))
    return session.progress(publish=True)


def finish_pending(packet: str | Path, workspace: str | Path, request_id: str, result: str | NoReply, *,
                   system: dict, expected_sha256: str | None = None) -> Progress:
    """Record the verified outcome of an interrupted call. Never invokes a reader."""
    session = _Session(Path(packet), Path(workspace), system, expected_sha256, True)
    if session.pending is None or session.pending != request_id:
        raise ValueError("no matching pending attempt")
    session.record(result)
    return session.progress(publish=True)
