"""Fixed, one-question text requests shared by all readers in a study."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from unicodedata import normalize

from .batches import is_link
from .data import FIELDS, Suite, _text, key, load_suite, parse_jsonl, validate_rows
from .datasets import BUILTINS, resolve_suite
from .packets import _inventory
from .prompts import instructions
from .territories import CREDIT as TERRITORIES_CREDIT, PACKET as TERRITORIES_PACKET

PROTOCOL = "veritas-single-turn-v1"
OUTCOMES = ("response", "timeout", "refusal", "context_limit", "transport_error")
MAX_BYTES = 64 * 1024 * 1024
TASK = """Veritas Table Bench | One question per request

Each line of requests.jsonl is one independent request. Send only the exact
decoded 'prompt' string, including the final newline, as the sole user message.
Use a fresh context each time. No extra instructions, tools, search, examples,
conversation history, output constraints, retries or manual corrections.
Do not send the whole file to the model. The packet contains the table data.

Preserve each raw reply with its outer id and prompt_sha256. Record missing
responses explicitly. A malformed answer still counts as a failed case.
See the study guide in the source checkout for the submission format.
"""


def encoded(obj: object) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_file(path: Path, limit: int = MAX_BYTES) -> bytes:
    if is_link(path) or not path.is_file():
        raise ValueError(f"{path}: expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path}: larger than {limit} bytes")
    return data


def object_from(text: str, origin: str) -> dict:
    """One strict JSON object. This also catches duplicate keys below the root."""
    return parse_jsonl([text], origin)[0]


def suites(name: str) -> dict[str, Suite]:
    names = BUILTINS if name == "all" else (name,)
    return {(slug if slug in BUILTINS else "custom"): load_suite(resolve_suite(slug))
            for slug in names}


def overlap_text(text: str) -> str:
    """Only for comparing datasets, never for changing prompts or scoring answers."""
    return key(normalize("NFC", text))


def overlap_identity(row: dict) -> tuple[str, str]:
    """Canonical equivalence only for overlap checks. ID case and prompt bytes stay intact."""
    return normalize("NFC", row["id"]), overlap_text(row["label"])


def row_and_query_identities(collection: dict[str, Suite]) -> set[tuple[str, str]]:
    """An absent selector in one set may appear as an actual row in another."""
    identities = set()
    for suite in collection.values():
        identities.update(overlap_identity(q["query"]) for q in suite.questions)
        for rows in suite.documents.values():
            identities.update(overlap_identity(row) for row in rows)
    return identities


def _footprint(collection: dict[str, Suite]) -> dict[str, set]:
    questions = {overlap_text(q["question"]) for suite in collection.values() for q in suite.questions}
    return {"question text": questions, "row or query identity": row_and_query_identities(collection)}


def check_separation(target: dict[str, Suite], development: dict[str, Suite]) -> None:
    """Check mechanical overlap. This cannot certify independent authorship or training."""
    current, earlier = _footprint(target), _footprint(development)
    for field, values in current.items():
        count = len(values & earlier[field])
        if count:
            raise ValueError(f"development overlap in {field} ({count} distinct matches)")


def _request(question: dict, rows: list[dict]) -> dict:
    # Explicit projection. No original case IDs, gold, annotations or pair order.
    public = {k: question[k] for k in ("doc", "lang", "question")}
    table = [{k: row[k] for k in FIELDS} for row in rows]
    uid = "q-" + digest(encoded([public, table]))[:24]
    body = {"document": public["doc"], "rows": table, "questions": [dict(public, id=uid)]}
    prompt = instructions(public["lang"], "text") + "\n" + encoded(body).decode() + "\n"
    return {"id": uid, "prompt_sha256": digest(prompt.encode()), "prompt": prompt}


def unpack(request: dict) -> tuple[dict, list[dict]]:
    """Verify one public request, without loading a suite or looking up any references."""
    prompt = request.get("prompt")
    if not isinstance(prompt, str) or not prompt.endswith("\n"):
        raise ValueError("expected a single-turn prompt")
    body = object_from(prompt.removesuffix("\n").rsplit("\n", 1)[-1], "prompt")
    questions, rows = body.get("questions"), body.get("rows")
    if (type(questions) is not list or len(questions) != 1 or not isinstance(questions[0], dict)
            or questions[0].get("lang") not in ("cs", "en")
            or not all(_text(questions[0].get(field)) for field in ("doc", "question"))
            or type(rows) is not list or not all(isinstance(row, dict) and set(row) == set(FIELDS)
                                                for row in rows)):
        raise ValueError("expected one text question and one complete table")
    checked = validate_rows(([row[k] for k in FIELDS] for row in rows), "prompt")
    if request != _request(questions[0], checked):
        raise ValueError("request differs from the single-turn protocol")
    return questions[0], checked


@dataclass(frozen=True)
class Requests:
    """Only this public part crosses the boundary to the reader."""

    records: list[dict]
    sha256: str

    @classmethod
    def create(cls, records: list[dict]) -> Requests:
        ordered = sorted(records, key=lambda row: row["id"])
        if not records or len({row["id"] for row in ordered}) != len(ordered):
            raise ValueError("expected distinct, nonempty study requests")
        h = hashlib.sha256()
        for record in ordered:
            h.update(encoded(record) + b"\n")
        return cls(ordered, h.hexdigest())

    def metadata(self) -> bytes:
        return encoded({"protocol": PROTOCOL, "requests_sha256": self.sha256,
                        "count": len(self.records)}) + b"\n"

    def instructions(self) -> bytes:
        """Keep any operator credit with the data, outside the exact model inputs."""
        return (TASK + (TERRITORIES_CREDIT if self.sha256 == TERRITORIES_PACKET else "")).encode()

    def write(self, folder: Path):
        (folder / "TASK.txt").write_bytes(self.instructions())
        (folder / "packet.json").write_bytes(self.metadata())
        with (folder / "requests.jsonl").open("xb") as stream:
            for request in self.records:
                stream.write(encoded(request) + b"\n")

    def write_zip(self, path: Path) -> None:
        from .study_zip import write

        data = b"".join(encoded(request) + b"\n" for request in self.records)
        # Validate the projection even if a caller constructed Requests by hand.
        self._checked(data, self.metadata(), self.instructions())
        write(path, {"TASK.txt": self.instructions(), "packet.json": self.metadata(), "requests.jsonl": data})

    @classmethod
    def load(cls, folder: Path) -> Requests:
        if folder.suffix.lower() == ".zip" and not folder.is_dir():
            from .study_zip import read

            files = read(folder)
            return cls._checked(files["requests.jsonl"], files["packet.json"], files["TASK.txt"])
        _inventory(folder, {"TASK.txt", "packet.json", "requests.jsonl"})
        return cls._checked(read_file(folder / "requests.jsonl"), read_file(folder / "packet.json", 4096),
                            read_file(folder / "TASK.txt", 4096))

    @classmethod
    def _checked(cls, data: bytes, metadata: bytes, task: bytes) -> Requests:
        if not data.endswith(b"\n"):
            raise ValueError("incomplete requests.jsonl, expected final newline")
        records = parse_jsonl(data[:-1].decode("utf-8").split("\n"), "requests.jsonl")
        for request in records:
            unpack(request)
        packet = cls.create(records)
        if digest(data) != packet.sha256 or metadata != packet.metadata() or task != packet.instructions():
            raise ValueError("packet bytes, order or metadata differ")
        return packet


@dataclass
class Study:
    """Trusted scoring data and the reversible, local-only question mapping."""

    collection: dict[str, Suite]
    packet: Requests
    ids: dict[tuple[str, str], str]
    references_sha256: str

    @classmethod
    def create(cls, collection: dict[str, Suite]) -> Study:
        records, ids = [], {}
        size = 0
        references = hashlib.sha256()
        for slug, suite in sorted(collection.items()):
            for q, gold in zip(suite.questions, suite.gold, strict=True):
                request = _request(q, suite.documents[q["doc"]])
                size += len(encoded(request)) + 1
                if size > MAX_BYTES:
                    raise ValueError("study requests exceed 64 MiB. Use a smaller evaluation set.")
                records.append(request)
                ids[slug, q["id"]] = request["id"]
                references.update(encoded([slug, request["id"], q, gold]) + b"\n")
        return cls(collection, Requests.create(records), ids, references.hexdigest())

    def verify(self, folder: Path) -> None:
        if Requests.load(folder).sha256 != self.packet.sha256:
            raise ValueError("packet does not match the selected evaluation data")
