"""Build matched row omissions and flag inconsistent replies without a solution file."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas import STUDY_VERSION
from veritas.cli import _new_output
from veritas.protocol import MAX_BYTES, PROTOCOL, Requests, _request, digest, encoded, read_file, unpack
from veritas.submission import Submission, parse_reply

from . import agreement, assigned_reader

VARIANTS = ("cited", "next")


def line(record):
    return encoded(record) + b"\n"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def followup(system):
    # Reusing a question rules out a new unseen-test claim, even with a modified table.
    return dict({k: v for k, v in system.items() if k != "date"},
                exposure="trained" if system["exposure"] == "trained" else "public")


@dataclass(frozen=True)
class Plan:
    packet: Requests
    record: dict
    pairs: list[dict]
    origins: dict

    @property
    def pin(self):
        return digest(line(self.record))


def _pair(request, decision, response):
    uid = request["id"]
    question, rows = unpack(request)
    require(len(rows) >= 2, "a screened question needs at least two rows")
    answer, error = parse_reply(response)
    require(error is None and answer["status"] == "answer", "missing original measurement")
    code, = answer["citations"]
    pos = next(i for i, row in enumerate(rows) if row["id"] == code)
    records = {}
    for shift, name in enumerate(VARIANTS):
        i = (pos + shift) % len(rows)
        records[name] = _request(question, rows[:i] + rows[i + 1:])
    pair = dict(request=uid, lang=question["lang"], one_id=decision["one_id"],
                **{name: value["id"] for name, value in records.items()})
    return pair, records, answer


def plan(sources):
    """Select all matching, supported numeric replies in each validated source triple."""
    originals, probes, pairs, screens = {}, [], [], []
    settings, known, size = None, set(), 0
    for location, first, second in sources:
        packet = Requests.load(location)
        raw_ids = {row["id"] for row in packet.records}
        require(known.isdisjoint(raw_ids), "original packets overlap. Use separate studies.")
        known.update(raw_ids)
        readers = [Submission.load(packet, path) for path in (first, second)]
        summary, rows = agreement.screen(packet, *readers)
        require(summary["retained"]["numeric_row"], "no eligible shared numeric answers in an input")
        screens.append(summary)
        current = [followup(r.system) for r in readers]
        if settings is None:
            settings = current
        require(encoded(current) == encoded(settings), "reader order or settings differ between original tasks")
        for request, flag in zip(packet.records, rows, strict=True):
            if not flag["numeric_row"]:
                continue
            uid = request["id"]
            pair, changes, original = _pair(request, flag, readers[0].responses[uid])
            pairs.append(dict(pair, source=packet.sha256))
            originals[uid] = original
            for probe in changes.values():
                size += len(line(probe))
                require(size <= MAX_BYTES, "derived assignment too large. Use smaller original packets.")
                probes.append(probe)
    require(probes and all(r["id"] not in known for r in probes), "empty probes or overlap with original prompts")
    packet = Requests.create(probes)
    pairs.sort(key=lambda r: r["request"])
    record = {
        "schema": "veritas-omission-plan-v1", "protocol": PROTOCOL, "version": STUDY_VERSION,
        "screens": screens, "systems": settings, "pairs_sha256": digest(b"".join(map(line, pairs))),
        "requests_sha256": packet.sha256, "count": len(packet.records),
    }
    return Plan(packet, record, pairs, originals)


def issue(study: Plan, folder: Path):
    """Export the two standard reader assignments. The map stays with the evaluator."""
    with _new_output(folder) as stage:
        (stage / "protocol.json").write_bytes(line(study.record))
        (stage / "pairs.jsonl").write_bytes(b"".join(map(line, study.pairs)))
        assigned, packet_hash = [], None
        for position, system in enumerate(study.record["systems"], 1):
            target = stage / f"reader-{position}"
            target.mkdir()
            path = target / "Reader.zip"
            study.packet.write_zip(path)
            packet_hash = digest(read_file(path, MAX_BYTES + 1024 * 1024))
            manifest = {
                "schema": assigned_reader.SCHEMA, "protocol": PROTOCOL, "version": STUDY_VERSION,
                "plan_sha256": study.pin, "reader": position, "system": system,
                "requests_sha256": study.packet.sha256, "count": len(study.packet.records),
                "packet_sha256": packet_hash,
            }
            data = line(manifest)
            (target / "assignment.json").write_bytes(data)
            assigned.append(digest(data))
            assigned_reader._load(target, assigned[-1])
        receipt = {"schema": "veritas-omission-receipt-v1", "protocol_sha256": study.pin,
                   "assignments": assigned, "packet_sha256": packet_hash}
        (stage / "receipt.json").write_bytes(line(receipt))
    return receipt


def verify(study: Plan, folder: Path, sha256: str):
    """Rebuild the assignment from the two original streams before interpreting new replies."""
    assigned_reader._digest(sha256, "omission receipt")
    raw = read_file(folder / "receipt.json")
    require(digest(raw) == sha256, "receipt differs from the independently recorded digest")
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "restored"
        expected = issue(study, target)
        for file in target.rglob("*"):
            if file.is_file():
                path = file.relative_to(target)
                require(read_file(folder / path, MAX_BYTES + 1048576) == file.read_bytes(),
                        "different omission file " + str(path))
        for number, pin in enumerate(expected["assignments"], 1):
            assigned_reader._load(folder / f"reader-{number}", pin)
    return expected


def _check(response, variant, original):
    answer, error = parse_reply(response)
    if error is not None:
        return error
    if variant == "cited":
        return None if answer["status"] == "unknown" else answer["status"]
    if answer["status"] != "answer":
        return answer["status"]
    if (answer["citations"] != original["citations"]
            or agreement._cell(answer) != agreement._cell(original)):
        return "changed_measurement_or_citation"
    return None


def inspect(study: Plan, runs):
    """The two contracts are necessary implications of a correct original answer."""
    require(len(runs) == 2, "provide both original readers in plan order")
    for run, system in zip(runs, study.record["systems"], strict=True):
        require(run.requests_sha256 == study.packet.sha256
                and encoded({k: v for k, v in run.system.items() if k != "date"}) == encoded(system),
                "probe system, order or assignment differs from the plan")
    items = []
    for pair in study.pairs:
        original = study.origins[pair["request"]]
        issues = {v: [_check(r.responses[pair[v]], v, original) for r in runs] for v in VARIANTS}
        items.append(dict(pair, issues=issues, review=any(any(x) for x in issues.values())))
    sources = {}
    for screen in study.record["screens"]:
        key = screen["requests_sha256"]
        rows = [r for r in items if r["source"] == key]
        sources[key] = {"eligible": len(rows), "review": sum(r["review"] for r in rows),
                        "original_total": screen["total"], "identical_originals": screen["identical_responses"]}
    stats = {"schema": "veritas-omission-flags-v1", "protocol_sha256": study.pin,
             "flags_sha256": digest(b"".join(map(line, items))), "by_source": sources,
             "runs_sha256": [digest(line(r.manifest(r.bytes()))) for r in runs],
             "identical_probes": runs[0].bytes() == runs[1].bytes()}
    return stats, items


def write_flags(study, submissions, folder):
    runs = [Submission.load(study.packet, source) for source in submissions]
    stats, items = inspect(study, runs)
    with _new_output(folder) as stage:
        (stage / "feedback.json").write_bytes(line(stats))
        (stage / "flags.jsonl").write_bytes(b"".join(map(line, items)))
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "check", "inspect"):
        sub = actions.add_parser(action, allow_abbrev=False)
        sub.add_argument("--base", type=Path, nargs=3, metavar=("PACKET", "FIRST", "SECOND"),
                         action="append", required=True, help="packet and two saved original submissions")
        if action != "plan":
            sub.add_argument("--registration", required=True, type=Path)
            sub.add_argument("--sha256", required=True, help="saved receipt.json digest")
        if action == "inspect":
            sub.add_argument("--runs", nargs=2, type=Path, required=True, metavar=("FIRST", "SECOND"))
        if action != "check":
            sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        protected = [p for triple in args.base for p in triple]
        if args.action != "plan":
            protected.append(args.registration)
        if args.action == "inspect":
            protected.extend(args.runs)
        if args.action != "check":
            require(all(not args.out.resolve().is_relative_to(p.resolve()) for p in protected),
                    "keep output separate from all inputs")
        study = plan(args.base)
        if args.action == "plan":
            receipt = issue(study, args.out)
            print("Save the receipt SHA-256 separately", digest(line(receipt)))
            for n, value in enumerate(receipt["assignments"], 1):
                print("Reader", n, "assignment SHA-256", value)
        else:
            verify(study, args.registration, args.sha256)
            if args.action == "inspect":
                stats = write_flags(study, args.runs, args.out)
                if stats["identical_probes"]:
                    print("Warning: identical probe streams. Check provenance.")
                for key, counts in stats["by_source"].items():
                    print(key, "review", counts["review"], "of", counts["eligible"], "agreements")
        for source in study.record["screens"]:
            if source["identical_responses"]:
                print("Warning: identical original streams. Check provenance.")
        print(len(study.pairs), "agreements ·", len(study.packet.records), "probes per reader")
        if args.action == "inspect":
            print("Save the feedback SHA-256 separately", digest(line(stats)))
        print("No model called or key opened. Review all flags manually.")
        print("When sharing assignments, include required data credits separately from prompts.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
