"""Check locally saved Batch /v1/responses records and import a complete text-only run.

No API client, credentials, inference, uploads or retries. The upstream files remain
private. Only the standard submission contains replies and declared system metadata.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.protocol import MAX_BYTES, Requests, digest, encoded, object_from, read_file
from veritas.submission import Submission, parse_reply

from . import batch_input
from .batch_input import GENERATED, INTERFACE

BODY = {"model", "input", "temperature", "top_p", "max_output_tokens", "reasoning",
        "stream", "background", "truncation", "store", "text", "tools", "tool_choice"}
OUTCOMES = {"batch_expired": "timeout", "request_timeout": "timeout",
            "context_length_exceeded": "context_limit", "rate_limit_exceeded": "transport_error",
            "server_error": "transport_error"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _identifier(value):
    return type(value) is str and 0 < len(value) <= 256 and all(c.isprintable() and not c.isspace() for c in value)


def _object(raw, label):
    try:
        return object_from(raw.decode("utf-8"), label)
    except (ValueError, RecursionError):
        # A parser exception can contain arbitrary input keys or error text.
        raise ValueError(f"{label} is not a single strict UTF-8 JSON object") from None


def _lines(raw, label):
    for i, line in enumerate(raw.removesuffix(b"\n").split(b"\n"), 1):
        where = f"{label} line {i}"
        yield where, _object(line, where)


def _prompt(value, where):
    if type(value) is str:
        return value
    require(type(value) is list and len(value) == 1 and type(value[0]) is dict,
            f"{where} needs one user input")
    msg = value[0]
    require(set(msg) in ({"role", "content"}, {"type", "role", "content"})
            and msg.get("type", "message") == "message" and msg["role"] == "user",
            f"{where} must contain one user message")
    content = msg["content"]
    if type(content) is str:
        return content
    require(type(content) is list and len(content) == 1 and type(content[0]) is dict
            and set(content[0]) == {"type", "text"} and content[0]["type"] == "input_text"
            and type(content[0]["text"]) is str, f"{where} needs a single input_text string")
    return content[0]["text"]


def _same(actual, expected):
    if type(expected) in (int, float):
        return type(actual) in (int, float) and actual == expected
    return type(actual) is type(expected) and actual == expected


def _check_system(raw):
    system = _object(raw, "reader declaration")
    batch_input.validate_declaration(system)
    return system


def _plain_text(settings):
    return (type(settings) is dict and set(settings) <= {"format", "verbosity"}
            and settings.get("format", {"type": "text"}) == {"type": "text"})


def _observed_type(key, value):
    if key == "reasoning_effort":
        return type(value) is str and bool(value.strip())
    if key == "max_output_tokens":
        return type(value) is int and value > 0
    return type(value) in (float, int) and value >= 0 and (key != "top_p" or value <= 1)


def _inputs(packet, system, data):
    by_prompt = {r["prompt"]: r for r in packet.records}
    mapping = {}
    configuration = None
    for where, item in _lines(data, "batch input"):
        require(set(item) == {"custom_id", "method", "url", "body"} and item["method"] == "POST"
                and item["url"] == "/v1/responses", f"{where} is not a supported Batch request")
        key = item["custom_id"]
        require(_identifier(key) and key not in mapping, f"{where} has a missing or repeated custom_id")
        body = item["body"]
        require(type(body) is dict and set(body) <= BODY and body.get("model") == system["model"],
                f"{where} has a different model or unsupported fields")
        require(body.get("tools", []) == [] and body.get("tool_choice", "none") == "none"
                and body.get("truncation", "disabled") == "disabled" and body.get("stream", False) is False
                and body.get("background", False) is False and type(body.get("store", False)) is bool
                and body.get("text", {"format": {"type": "text"}}) == {"format": {"type": "text"}},
                f"{where} changes the single-turn text protocol")
        thought = body.get("reasoning", {})
        require(type(thought) is dict and ("reasoning" not in body or set(thought) == {"effort"}),
                f"{where} has unsupported reasoning fields")
        for p in GENERATED:
            submitted = system["parameters"][p]
            obj, name = (thought, "effort") if p == "reasoning_effort" else (body, p)
            if name in obj:
                require(submitted not in (None, "not-applicable") and _same(obj[name], submitted),
                        f"{where} has a setting different from the declaration")
            else:
                require(submitted in (None, "not-applicable"), f"{where} does not specify a declared setting")
        config = encoded({k: v for k, v in body.items() if k != "input"})
        if configuration is None:
            configuration = config
        require(configuration == config, f"{where} has different request settings")
        request = by_prompt.pop(_prompt(body.get("input"), where), None)
        require(request is not None, f"{where} has a changed, repeated or unexpected prompt")
        # A recognizable Veritas ID cannot point to a different prompt.
        require(not key.startswith("q-") or key == request["id"], f"{where} has a conflicting request ID")
        mapping[key] = request
    require(not by_prompt, f"batch input is missing {len(by_prompt)} prompts")
    return mapping


def _binding(packet, system, mapping, receipt):
    """Cover the decoded state used by Python callers, independently of v1 file receipts."""
    state = sha256(encoded([packet.sha256, system, receipt]) + b"\n")
    for row in packet.records:
        state.update(encoded(row) + b"\n")
    for key in sorted(mapping):
        state.update(encoded([key, mapping[key]]) + b"\n")
    return state.digest()


@dataclass(frozen=True, repr=False)
class CheckedInputs:
    packet: Requests
    system: dict
    mapping: dict
    receipt: dict
    _binding_sha256: bytes

    @property
    def sha256(self):
        return digest(encoded(self.receipt) + b"\n")

    def snapshot(self, pin):
        # frozen=True leaves nested objects mutable. Verify a private copy and
        # only use that copy from here on, including while iterating result files.
        current = deepcopy(self)
        require(current.sha256 == pin, "batch inputs differ from the separately recorded check")
        require(current._binding_sha256 == _binding(
            current.packet, current.system, current.mapping, current.receipt
        ), "checked input data changed in memory. Repeat the input check on the original files")
        return current


def _registration(packet, system, suite, folder, expected, extra):
    """Only the evaluator can re-establish prospective conditions on a withheld set."""
    from . import assigned_reader, fresh_study
    require(suite and folder and expected,
            "a withheld run requires the trusted suite and a separately pinned registration")
    receipt = fresh_study.verify(suite, folder, expected, extra=extra)
    require(packet.sha256 == receipt["requests_sha256"], "registration and batch refer to different prompts")
    declared = {k: v for k, v in system.items() if k != "date"}
    for name, fingerprint in receipt["assignment_sha256"].items():
        assigned, _ = assigned_reader._load(folder / name, fingerprint)
        if encoded(assigned["system"]) == encoded(declared):
            return dict(registration_sha256=expected, assignment_sha256=fingerprint, reader=assigned["reader"])
    raise ValueError("the reader settings or exposure were not registered")


def check(packet_path, expected, system_path, input_path, *, suite=None, registration=None,
          registration_sha256=None, extra=(), preparation_sha256=None):
    packet = Requests.load(packet_path)
    require(packet.sha256 == expected, "trusted requests digest differs from the packet")
    raw_system = read_file(system_path, 16384)
    system = _check_system(raw_system)
    registered = None
    if system["exposure"] == "unseen" or suite or registration or registration_sha256 is not None or extra:
        registered = _registration(packet, system, suite, registration, registration_sha256, extra)
    original = read_file(input_path)
    mapping = _inputs(packet, system, original)
    receipt = dict(schema="veritas-batch-input-v1", requests_sha256=packet.sha256, count=len(mapping),
                   system_file_sha256=digest(raw_system), batch_input_sha256=digest(original), plan=registered)
    if preparation_sha256 is not None:
        require(digest(batch_input.preparation(packet, system, original)) == preparation_sha256
                and batch_input.render(packet, system) == original,
                "batch input or reader declaration differs from the original preparation")
        receipt["preparation_sha256"] = preparation_sha256
    return CheckedInputs(packet, system, mapping, receipt, _binding(packet, system, mapping, receipt))


def _failure(error, where):
    require(type(error) is dict and not (set(error) & {"output", "text", "content", "refusal"})
            and type(error.get("code")) is str and error["code"] in OUTCOMES,
            f"{where} has an unrecognized no-text failure. Inspect it privately")
    return OUTCOMES[error["code"]], None, error["code"]


def _message(body, where):
    output = body.get("output")
    require(type(output) is list and all(type(item) is dict for item in output),
            f"{where} has no output list")
    # Never inspect, concatenate or save reasoning content. Require one final text part.
    final = [item for item in output if item.get("type") != "reasoning"]
    require(len(final) == 1 and final[0].get("type") == "message" and final[0].get("role") == "assistant"
            and final[0].get("status", "completed") in ("completed", "incomplete")
            and final[0].get("phase") in (None, "final_answer"),
            f"{where} needs exactly one final assistant message without tools")
    message = final[0]
    if body["status"] == "completed":
        require(message.get("status", "completed") == "completed" and body.get("incomplete_details") is None,
                f"{where} has conflicting completion states")
    parts = message.get("content")
    require(type(parts) is list and len(parts) == 1 and type(parts[0]) is dict,
            f"{where} has missing or multiple text parts")
    part = parts[0]
    require(type(part.get("type")) is str, f"{where} has no explicit part type")
    field = {"output_text": "text", "refusal": "refusal"}.get(part["type"])
    require(field is not None and type(part.get(field)) is str and not ({"refusal", "text"} - {field}) & set(part),
            f"{where} has ambiguous text")
    return "response", part[field], part["type"]


def _success(body, system, where, observed):
    require(body.get("object") == "response" and body.get("status") in ("completed", "incomplete")
            and body.get("error") is None and _identifier(body.get("model")),
            f"{where} has no terminal text response or model identifier")
    model = body["model"]
    expected = system["revision"] or system["model"]
    require(model == expected,
            f"{where} has a different returned model revision")
    observed["model"] = model
    require(body.get("tools", []) == [] and body.get("instructions") is None
            and body.get("conversation") is None and body.get("previous_response_id") is None
            and body.get("truncation", "disabled") == "disabled" and _plain_text(body.get("text", {})),
            f"{where} conflicts with the single-turn text protocol")
    for p in GENERATED:
        declared = system["parameters"][p]
        if p == "reasoning_effort":
            reasoning = body.get("reasoning")
            require(reasoning is None or type(reasoning) is dict, f"{where} has malformed reasoning settings")
            actual = (reasoning or {}).get("effort")
        else:
            actual = body.get(p)
        if actual is not None:
            require(_observed_type(p, actual) and (p not in observed or _same(actual, observed[p]))
                    and (declared in (None, "not-applicable") or _same(actual, declared)),
                    f"{where} has conflicting generation settings")
            # Numeric equivalents (e.g. 0 and 0.0) must give the same receipt
            # in either file order. Retain the single spelling when uniform.
            if p not in observed or encoded(actual) < encoded(observed[p]):
                observed[p] = actual
    return _message(body, where)


def _unique(item, key, seen, where):
    value = item.get(key)
    require(_identifier(value) and value not in seen, f"{where} has a missing or repeated provider identifier")
    seen.add(value)


def _resolve(item, where, system, seen, observed, issues):
    require(set(item) == {"custom_id", "id", "response", "error"}, f"{where} has unexpected fields")
    _unique(item, "id", seen["batch"], where)
    response = item["response"]
    if response is None:
        return _failure(item["error"], where)
    require(type(response) is dict and set(response) <= {"status_code", "body", "request_id"}
            and item["error"] is None and type(response.get("status_code")) is int
            and type(response.get("body")) is dict, f"{where} has an ambiguous result")
    status, body = response["status_code"], response["body"]
    if response.get("request_id") is not None:
        _unique(response, "request_id", seen["request"], where)
    if status != 200:
        require(400 <= status < 600 and "output" not in body and set(body) == {"error"},
                f"{where} has an unsupported status or ambiguous error body")
        return _failure(body["error"], where)
    _unique(body, "id", seen["response"], where)
    value = _success(body, system, where, observed)
    if body["status"] == "incomplete":
        issues["incomplete_with_text"] += 1
    return value


def _rebuild(inputs, pin, results):
    inputs = inputs.snapshot(pin)
    require(bool(results), "supply at least one results file")
    left = inputs.mapping
    rows, sources, observed = [], [], {}
    seen = {k: set() for k in ("batch", "request", "response")}
    issues = Counter()
    size = 0
    for i, path in enumerate(results, 1):
        raw = read_file(path, MAX_BYTES - size)
        size += len(raw)
        sources.append(digest(raw))
        for where, item in _lines(raw, f"results file {i}"):
            key = item.get("custom_id")
            require(_identifier(key) and key in left, f"{where} has an unknown or duplicate custom_id")
            request = left.pop(key)
            state, output, category = _resolve(item, where, inputs.system, seen, observed, issues)
            issues[category] += 1
            rows.append(dict(id=request["id"], prompt_sha256=request["prompt_sha256"],
                             outcome=state, output=output))
    require(not left, f"missing {len(left)} outcomes. Preserve the incomplete run without retrying")
    run = Submission.create(inputs.packet, inputs.system, rows)
    counts = Counter(parse_reply(row)[1] or "usable" for row in rows)
    incomplete = issues.pop("incomplete_with_text", 0)
    require(sum(counts.values()) == sum(issues.values()) == len(inputs.packet.records),
            "attempt counts differ from the packet")
    receipt = dict(schema="veritas-batch-import-v1", check=inputs.receipt, check_sha256=pin,
                   results_file_sha256=sorted(sources), outcomes=dict(issues), parse=dict(counts),
                   incomplete_with_text=incomplete,
                   returned_settings_sha256=digest(encoded(observed)) if observed else None,
                   unverified_provenance=True, requires_human_review=True)
    data = run.bytes()
    manifest = encoded(run.manifest(data)) + b"\n"
    require(len(data) <= MAX_BYTES and len(manifest) <= 16384, "submission exceeds the size limit")
    receipt["files"] = {"run.json": digest(manifest), "responses.jsonl": digest(data)}
    return inputs.packet, receipt, manifest, data


def collect(inputs, pin, results, out):
    packet, receipt, manifest, data = _rebuild(inputs, pin, results)
    with _new_output(out) as folder:
        destination = folder / "submission"
        destination.mkdir()
        (destination / "run.json").write_bytes(manifest)
        (destination / "responses.jsonl").write_bytes(data)
        saved = Submission.load(packet, destination)
        require(saved.bytes() == data and encoded(saved.manifest(data)) + b"\n" == manifest,
                "reopened submission differs from the import")
        (folder / "import.json").write_bytes(encoded(receipt) + b"\n")
    return receipt


def verify(inputs, pin, results, imported, import_sha256):
    """Replay the original files in memory. Never trust a submitted score or rewrite an import."""
    folder = Path(imported)
    submission = folder / "submission"
    for root, names in ((folder, {"submission", "import.json"}),
                        (submission, {"run.json", "responses.jsonl"})):
        require(not is_link(root) and root.is_dir() and {p.name for p in root.iterdir()} == names,
                "expected exactly the original import directory and its two-file submission")
    raw = read_file(folder / "import.json")
    require(digest(raw) == import_sha256, "import.json differs from its separately saved SHA-256")
    _, receipt, manifest, data = _rebuild(inputs, pin, results)
    require(raw == encoded(receipt) + b"\n", "saved receipt differs from the original batch replay")
    for name, expected in (("run.json", manifest), ("responses.jsonl", data)):
        require(read_file(submission / name, len(expected)) == expected,
                f"saved {name} differs from the original batch replay")
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    steps = parser.add_subparsers(dest="action", required=True)
    for action in ("check", "collect", "verify"):
        sub = steps.add_parser(action, allow_abbrev=False)
        sub.add_argument("--packet", type=Path, required=True, help="trusted reader packet or ZIP")
        sub.add_argument("--requests-sha256", required=True, help="trusted digest of requests.jsonl")
        sub.add_argument("--input", type=Path, required=True, help="original Batch input JSONL")
        sub.add_argument("--system", type=Path, required=True, help="actual Veritas system declaration")
        sub.add_argument("--preparation-sha256", help="previously saved digest from tools.batch_input")
        sub.add_argument("--suite", type=Path, help="evaluator's trusted withheld suite")
        sub.add_argument("--registration", type=Path, help="original fresh_study registration for a planned run")
        sub.add_argument("--registration-sha256", help="previously saved registration digest")
        sub.add_argument("--disjoint-from", default=[], action="append", help="repeat extra development checks")
        if action in ("collect", "verify"):
            sub.add_argument("--check-sha256", required=True, help="separately saved check digest")
            sub.add_argument("--results", type=Path, action="append", required=True, help="repeat for the error file")
        if action == "collect":
            sub.add_argument("--out", type=Path, required=True)
        if action == "verify":
            sub.add_argument("--imported", type=Path, required=True, help="original private import folder")
            sub.add_argument("--import-sha256", required=True, help="separately saved SHA-256 of import.json")
    args = parser.parse_args(argv)
    try:
        data = check(args.packet, args.requests_sha256, args.system, args.input, suite=args.suite,
                     registration=args.registration, registration_sha256=args.registration_sha256,
                     extra=args.disjoint_from, preparation_sha256=args.preparation_sha256)
        print(f"Matched {len(data.mapping)} exact requests and their declared settings.")
        print("Input check SHA-256", data.sha256)
        if args.action == "collect":
            for source in (args.packet, args.suite, args.registration):
                require(source is None or not args.out.resolve().is_relative_to(source.resolve()),
                        "write outside the packet, suite and registration")
            receipt = collect(data, args.check_sha256, args.results, args.out)
            print(f"{receipt['parse'].get('usable', 0)}/{len(data.mapping)} usable attempts. No answers graded.")
            print("Import SHA-256", digest(encoded(receipt) + b"\n"))
            print("Check provenance and review privately before sharing only the two submission files.")
        if args.action == "verify":
            verify(data, args.check_sha256, args.results, args.imported, args.import_sha256)
            print(f"Verified the receipt and both submission files for {len(data.mapping)} original attempts.")
            print("No files written. This checks consistency only. Provider and collection history remain unverified.")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
