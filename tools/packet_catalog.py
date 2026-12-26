"""Reproduce the overlap matrix from the twelve public input ZIPs, without a model or answer key."""

from __future__ import annotations

import argparse
import csv
from io import StringIO
import json
from pathlib import Path
from unicodedata import normalize

from veritas.cli import _new_output
from veritas.protocol import Requests, digest, encoded
from veritas.review import packet_overlap as app, packet_signatures as sig
from .audit_citations import require


def normalized(text):
    return " ".join(normalize("NFC", text).casefold().split())


def direct(packet):
    """Second counter based on actual displayed strings. No shared comparison keys or indexes."""
    keys = [set() for _ in range(6)]
    for record in packet.records:
        prompt = record["prompt"]
        value = json.loads(prompt.removesuffix("\n").rsplit("\n", 1)[-1])
        q, = value["questions"]
        rows = tuple(tuple(row[key] for key in ("id", "label", "value", "unit")) for row in value["rows"])
        table = tuple(sorted(rows))
        keys[0].add(prompt)
        keys[1].add((q["lang"], q["question"], rows))
        keys[2].add((q["lang"], q["question"], table))
        keys[3].add(normalized(q["question"]))
        keys[4].add(table)
        keys[5].update((normalize("NFC", code), normalized(name)) for code, name, *_ in rows)
    return dict(zip(sig.FIELDS_TO_CHECK, keys, strict=True))


def audit(folder):
    profiles, literal = {}, {}
    all_packets = sig.Index()
    for name, path, _ in app.release_paths(folder):
        packet = Requests.load(path)
        require(sig.RELEASE[name] == (len(packet.records), packet.sha256), "different public source "+name)
        source = sig.profile(packet)
        literal[name] = direct(packet)
        require({k:len(v) for k,v in literal[name].items()} == source.description()["distinct"],
                "different distinct counts for "+name)
        all_packets.add(name, source)
        profiles[name] = source
    scope = all_packets.description()
    for key in sig.FIELDS_TO_CHECK:
        values = set().union(*(row[key] for row in literal.values()))
        require(scope["distinct"][key] == len(values), "different distinct union for "+key)
    results, links = {}, []
    for name, current in profiles.items():
        others = [(label, p) for label,p in profiles.items() if label != name]
        whole, _ = app.check(current, others)
        rows = {}
        for label, _ in others:
            result = whole["references"][label]["comparison"]
            for field in sig.FIELDS_TO_CHECK:
                common = literal[name][field] & literal[label][field]
                require(len(common) == result["distinct_matches"][field], "different intersection for "+field)
            rows[label] = result["matching_requests"]
            if name < label and rows[label]["any"]:
                links.append({"a":name, "b":label, "shared_distinct":result["distinct_matches"]})
        results[name] = dict(**current.description(), against=rows, against_all_others=whole["comparison"])
    return dict(schema="veritas-public-packet-overlap-v1", rules=list(sig.RULES), totals=scope,
                repeat_occurrences=scope["count"]-scope["distinct"]["exact"],
                sources=results, related=sorted(links, key=lambda x:x["a"]), human_review_required=True)


def table(data):
    """Directed counts. Labels are fixed by the public packet registry, never submitted strings."""
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n", delimiter="\t")
    writer.writerow(["candidate", "prior", "candidate_requests", *sig.RULES])
    for name in sorted(data["sources"]):
        source = data["sources"][name]
        for prior in sorted(source["against"]):
            line = source["against"][prior]
            writer.writerow([name, prior, source["count"], *(line[key] for key in sig.RULES)])
    return stream.getvalue().encode()


def generate(root):
    data = audit(root)
    return {"catalog.json":encoded(data)+b"\n", "comparisons.tsv":table(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--release", required=True, type=Path, help="explore/reader-tasks in the complete ZIP")
    parser.add_argument("--out", required=True, type=Path, help="new directory outside the release packets")
    args = parser.parse_args()
    try:
        if args.out.resolve().is_relative_to(args.release.resolve()):
            raise ValueError("use an output directory outside the input packets")
        with _new_output(args.out) as folder:
            for name, raw in generate(args.release).items():
                (folder/name).write_bytes(raw)
                print(digest(raw), name)
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
