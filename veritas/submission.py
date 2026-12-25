"""Data-only model runs. A bad model reply fails its case, a bad envelope fails the run."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
from pathlib import Path
import re

from .data import parse_jsonl
from .packets import _inventory
from .protocol import MAX_BYTES, OUTCOMES, PROTOCOL, Requests, digest, encoded, object_from, read_file
from .scoring import validate_prediction
from .study_files import inspect_workspace

SCHEMA = "veritas-submission-v1"
CONDITIONS = {"fresh_context": True, "attempts": 1, "tools": False,
              "extra_instructions": False, "edited": False}
_LABEL = re.compile(r"[\w][\w .,+()/@:=~-]{0,119}")
_FIELDS = {"provider", "model", "revision", "kind", "interface", "date", "exposure",
           "parameters", "conditions"}
_GENERATION = {"temperature", "top_p", "seed", "max_output_tokens", "reasoning_effort"}
_PRIVATE = re.compile(r"(^|_)(api_key|key|token|password|secret|authorization|credential|cookie)($|_)")


def _identifier(value: object) -> bool:
    return isinstance(value, str) and value == value.strip() and bool(_LABEL.fullmatch(value))


def _setting(value: object) -> bool:
    if type(value) in (int, float):
        return abs(value) <= 2 ** 53 - 1 and math.isfinite(value)
    return value is None or type(value) is bool or _identifier(value)


def _generation(settings: dict) -> None:
    for key in sorted(_GENERATION):
        if key not in settings:
            raise ValueError(f"missing generation parameter {key}. Use null if unknown.")
        value = settings[key]
        if value is None or value == "not-applicable":
            continue
        valid = {
            "temperature": lambda v: type(v) in (float, int) and v >= 0,
            "top_p": lambda v: type(v) in (float, int) and 0 <= v <= 1,
            "seed": lambda v: type(v) is int,
            "max_output_tokens": lambda v: type(v) is int and v > 0,
            "reasoning_effort": _identifier,
        }[key]
        if not valid(value):
            raise ValueError(f"invalid generation parameter {key}")


def validate_system(system: dict, *, planning: bool = False) -> None:
    """A prospective description can omit the date. A collected run cannot."""
    fields = _FIELDS - {"date"} if planning and type(system) is dict and "date" not in system else _FIELDS
    if type(system) is not dict or set(system) != fields:
        raise ValueError(f"expected exactly the system fields {sorted(fields)}")
    for field in ("provider", "model", "interface"):
        if not _identifier(system[field]) or system[field].casefold() == f"replace {field}":
            raise ValueError(f"invalid system field {field}")
    if system["revision"] is not None and not _identifier(system["revision"]):
        raise ValueError("invalid model revision")
    if system["revision"] and system["revision"].casefold() in {"unknown", "latest", "default", "unavailable"}:
        raise ValueError("use an exact revision or null when it is unknown")
    if "date" in fields and (not _identifier(system["date"])
                             or date.fromisoformat(system["date"]).isoformat() != system["date"]):
        raise ValueError("use YYYY-MM-DD for the date of the run")
    if system["kind"] not in ("generative", "classifier", "rule"):
        raise ValueError("kind must be generative, classifier or rule")
    if system["exposure"] not in ("unseen", "public", "trained", "unknown"):
        raise ValueError("exposure must be unseen, public, trained or unknown")
    # JSON comparison distinguishes false from 0 and true from 1.
    if encoded(system["conditions"]) != encoded(CONDITIONS):
        raise ValueError("the declared run conditions differ from this protocol")
    settings = system["parameters"]
    if (type(settings) is not dict or not 1 <= len(settings) <= 32
            or not all(re.fullmatch("[a-z][a-z0-9_]{0,47}", k) and _setting(v)
                       for k, v in settings.items())):
        raise ValueError("expected 1 to 32 named scalar parameters")
    if any(_PRIVATE.search(k) for k in settings):
        raise ValueError("omit credentials and private settings from contributions")
    if system["kind"] == "generative":
        _generation(settings)


def check_conditions(systems: list[dict], *, require_known: bool = False) -> None:
    """No joint comparison for unknown, mixed or unequally configured runs."""
    if not systems or (len(systems) == 1 and not require_known):
        return
    first = systems[0]
    for system in systems:
        if any(first[k] != system[k] for k in ("kind", "interface", "exposure")):
            raise ValueError("different reader kinds, interfaces or exposure. Score these separately.")
        if (system["revision"] is None or system["exposure"] == "unknown"
                or None in system["parameters"].values()):
            if require_known:
                raise ValueError("a study plan needs known model revisions, exposure and settings")
            raise ValueError("unknown revision, exposure or settings. Score these separately.")
        if system["kind"] == "generative" and encoded(system["parameters"]) != encoded(first["parameters"]):
            raise ValueError("different generation parameters. Score these separately.")


def validate_responses(packet: Requests, rows: list[dict]) -> dict[str, dict]:
    expected = {r["id"]: r["prompt_sha256"] for r in packet.records}
    responses = {}
    for index, record in enumerate(rows, 1):
        if (type(record) is not dict or set(record) != {"id", "prompt_sha256", "outcome", "output"}
                or type(record["id"]) is not str or record["id"] not in expected):
            raise ValueError(f"response {index}: wrong record fields or unexpected ID")
        uid = record["id"]
        if uid in responses:
            raise ValueError(f"response {index}: repeated ID")
        if record["prompt_sha256"] != expected[uid]:
            raise ValueError(f"response {index}: prompt digest mismatch")
        state, output = record["outcome"], record["output"]
        if (state not in OUTCOMES or (state == "response" and not isinstance(output, str))
                or (state != "response" and output is not None)):
            raise ValueError(f"response {index}: incompatible outcome or output")
        responses[uid] = record
    if len(responses) != len(expected):
        raise ValueError(f"incomplete run, {len(responses)} of {len(expected)} responses recorded")
    return responses


def parse_reply(record: dict) -> tuple[dict | None, str | None]:
    """Do not extract fenced JSON, fix an ID or silently drop a failed attempt."""
    if record["outcome"] != "response":
        return None, record["outcome"]
    text = record["output"].strip(" \t\r\n")
    if not text:
        return None, "empty"
    try:
        if "\n" in text or "\r" in text:
            raise ValueError("expected one JSONL line")
        obj = object_from(text, "reply")
        validate_prediction(obj, "reply")
    except ValueError:
        return None, "invalid_format"
    if obj["id"] != record["id"]:
        return None, "wrong_id"
    return obj, None


@dataclass
class Submission:
    system: dict
    requests_sha256: str
    responses: dict[str, dict]

    @classmethod
    def create(cls, packet: Requests, system: dict, rows: list[dict]) -> Submission:
        validate_system(system)
        return cls(system, packet.sha256, validate_responses(packet, rows))

    @classmethod
    def collect(cls, packet: Requests, system_path: Path, responses_path: Path | None = None,
                *, workspace: Path | None = None) -> Submission:
        if (workspace is None) == (responses_path is None):
            raise ValueError("provide exactly one of --responses or --workspace")
        system = object_from(read_file(system_path, 16384).decode(), "system.json")
        if responses_path is not None:
            text = read_file(responses_path).decode("utf-8")
            rows = parse_jsonl(text.removesuffix("\n").split("\n"), "responses.jsonl")
        else:
            rows = inspect_workspace(packet, workspace).complete()
        return cls.create(packet, system, rows)

    def bytes(self) -> bytes:
        return b"".join(encoded(self.responses[uid]) + b"\n" for uid in sorted(self.responses))

    def manifest(self, data: bytes) -> dict:
        return {"schema": SCHEMA, "protocol": PROTOCOL, "system": self.system,
                "requests_sha256": self.requests_sha256, "responses_sha256": digest(data),
                "count": len(self.responses)}

    def write(self, folder: Path) -> None:
        data = self.bytes()
        manifest = encoded(self.manifest(data)) + b"\n"
        if len(data) > MAX_BYTES or len(manifest) > 16384:
            raise ValueError("submission exceeds the size limit")
        (folder / "responses.jsonl").write_bytes(data)
        (folder / "run.json").write_bytes(manifest)

    @classmethod
    def load(cls, packet: Requests, folder: Path) -> Submission:
        _inventory(folder, {"run.json", "responses.jsonl"})
        manifest = read_file(folder / "run.json", 16384)
        data = read_file(folder / "responses.jsonl")
        obj = object_from(manifest.decode(), "run.json")
        if obj.get("requests_sha256") != packet.sha256:
            raise ValueError("submission belongs to a different packet")
        rows = parse_jsonl(data.decode().removesuffix("\n").split("\n"), "responses.jsonl")
        run = cls.create(packet, obj.get("system"), rows)
        if data != run.bytes() or manifest != encoded(run.manifest(data)) + b"\n":
            raise ValueError("submission bytes, protocol or hashes differ. Regenerate from the raw replies.")
        return run
