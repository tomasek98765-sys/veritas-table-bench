"""Run local readers and repair interrupted batched runs without a reference key."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from .baselines import Lookup
from .batches import _name, is_link, questions, responses
from .data import (
    FIELDS,
    Suite,
    extract_pdf,
    parse_jsonl,
    read_jsonl,
    read_table,
    validate_rows,
    write_jsonl,
)
from .datasets import packet_guide
from .prompts import PromptOptions
from .scoring import validate_prediction

# Both dicts preserve input order. The outer key is a filename, the inner a case ID.
Groups = dict[str, dict[str, dict]]


def _inventory(path: Path, expected: set[str]) -> None:
    if is_link(path) or not path.is_dir():
        raise ValueError(f"{path}: expected a regular directory")
    entries = {item.name for item in path.iterdir()}
    if entries != expected:
        extra, missing = sorted(entries - expected), sorted(expected - entries)
        problem = f"unexpected {extra[0]!r}" if extra else f"missing {missing[0]!r}"
        raise ValueError(f"{path}: packet inventory differs, {problem}")
    for name in sorted(expected):
        entry = path / name
        is_directory = name in ("batches", "documents", "prompts")
        if is_link(entry) or not (entry.is_dir() if is_directory else entry.is_file()):
            raise ValueError(f"{entry}: unexpected file type or link")


def verify_export(root: Path, suite: Suite, track: str, batch_size: int | None, *,
                  prompt_language: str | None = None, prompt_bytes: int | None = None) -> None:
    """Audit the original export against trusted local data before sharing or grading."""
    if batch_size is not None and batch_size < 1:
        raise ValueError("--batch-size must be a positive integer")
    batched = batch_size is not None or (root / "batches").exists()
    entries = {"TASK.txt", "documents", "batches" if batched else "questions.jsonl"}
    if batched and (root / "prompts.json").exists():
        entries.update({"prompts", "prompts.json"})
    elif prompt_language is not None or prompt_bytes is not None:
        raise ValueError(f"{root}: expected a packet with chat prompts")
    _inventory(root, entries)
    guide = packet_guide(track, suite.source, batched=batched)
    if (root / "TASK.txt").read_bytes() != guide.encode("utf-8"):
        raise ValueError(f"{root}: TASK.txt does not match the requested track and source")
    documents = {f"{slug}.{suite.source}" for slug in suite.documents}
    _inventory(root / "documents", documents)
    for name in sorted(documents):
        original = suite.root / "documents" / name
        if (root / "documents" / name).read_bytes() != original.read_bytes():
            raise ValueError(f"{name}: document contents differ from the suite")
    expected = suite.inputs(track)
    if not batched:
        if read_jsonl(root / "questions.jsonl") != expected:
            raise ValueError("questions.jsonl: unexpected questions or order")
        return
    packet = Packet.load(root)
    if packet.options is not None:
        if batch_size is not None and batch_size != packet.options.batch_size:
            raise ValueError(f"{root}: prompt batch size differs")
        if prompt_language is not None and prompt_language != packet.options.language:
            raise ValueError(f"{root}: prompt instruction language differs")
        if prompt_bytes is not None and prompt_bytes != packet.options.max_bytes:
            raise ValueError(f"{root}: prompt byte limit differs")
        groups = packet.options.partition(expected, suite.documents, track)
        if packet.groups != groups or any(list(packet.groups[k]) != list(group) for k, group in groups.items()):
            raise ValueError(f"{root}: prompt questions or order do not match the suite")
        return
    size = batch_size or len(packet.groups[_name(1)])
    starts = range(0, len(expected), size)
    if len(packet.groups) != len(starts):
        raise ValueError(f"{root}: expected {len(starts)} batches, found {len(packet.groups)}")
    _inventory(root / "batches", set(packet.groups))
    for i, start in enumerate(starts, 1):
        name = _name(i)
        if list(packet.groups[name].values()) != expected[start:start + size]:
            raise ValueError(f"{name}: unexpected questions, order or batch size")


@dataclass
class Packet:
    groups: Groups
    documents: dict[str, Path]
    source: str
    track: str
    options: PromptOptions | None = None

    @classmethod
    def load(cls, root: Path) -> Packet:
        groups: Groups = {}
        slugs = set()
        for name, question in questions(root):
            groups.setdefault(name, {})[question["id"]] = question
            slugs.add(question["doc"])
        docs = root / "documents"
        if is_link(docs) or not docs.is_dir():
            raise ValueError(f"{docs}: expected a regular documents directory")
        documents = {}
        for slug in sorted(slugs):
            paths = [docs / f"{slug}.{ext}" for ext in ("csv", "pdf")]
            if any(is_link(path) for path in paths):
                raise ValueError(f"{docs}: links are not allowed for {slug}")
            matches = [path for path in paths if path.is_file()]
            if len(matches) != 1:
                raise ValueError(f"{docs}: expected exactly one CSV or PDF for {slug}")
            documents[slug] = matches[0]
        sources = {path.suffix[1:] for path in documents.values()}
        if len(sources) != 1:
            raise ValueError(f"{docs}: mixed CSV and PDF documents")
        first = next(iter(groups[_name(1)].values()))
        packet = cls(groups, documents, sources.pop(), "structured" if "query" in first else "text")
        if any((root / p).exists() or is_link(root / p) for p in ("prompts.json", "prompts")):
            packet._verify_prompts(root)
        return packet

    def _prompts(self):
        if self.options is None or self.source != "csv":
            raise ValueError("chat prompts require a CSV source")
        tables = {doc: read_table(path) for doc, path in self.documents.items()}
        return self.options.prompts(self.groups, tables, self.track)

    def _verify_prompts(self, root: Path) -> None:
        _inventory(root, {"TASK.txt", "batches", "documents", "prompts", "prompts.json"})
        guide = packet_guide(self.track, self.source, batched=True)
        if (root / "TASK.txt").read_bytes() != guide.encode("utf-8"):
            raise ValueError(f"{root}: TASK.txt does not match the packet")
        _inventory(root / "batches", set(self.groups))
        _inventory(root / "documents", {p.name for p in self.documents.values()})
        _inventory(root / "prompts", {n.removesuffix(".jsonl") + ".txt" for n in self.groups})
        self.options = PromptOptions.load(root / "prompts.json")
        for name, text in self._prompts():
            if (root / "prompts" / name).read_bytes() != text:
                raise ValueError(f"{name}: prompt differs from the packet")

    @property
    def total(self) -> int:
        return sum(map(len, self.groups.values()))

    def received(self, folder: Path) -> dict[str, dict]:
        return {r["id"]: r for _, r in responses(folder, self.groups)}

    def remaining(self, received: dict[str, dict]) -> Packet:
        """Keep surviving questions together, renumbering only nonempty batches."""
        groups: Groups = {}
        docs = {}
        for batch in self.groups.values():
            pending = {uid: q for uid, q in batch.items() if uid not in received}
            if pending:
                groups[_name(len(groups) + 1)] = pending
                for question in pending.values():
                    slug = question["doc"]
                    docs[slug] = self.documents[slug]
        return Packet(groups, docs, self.source, self.track, self.options)

    def write(self, folder: Path) -> None:
        """Construct a reader packet from an allowlist, never copy the input tree."""
        if not self.groups:
            raise ValueError("all questions already have replies")
        docs = folder / "documents"
        docs.mkdir()
        for path in self.documents.values():
            shutil.copyfile(path, docs / path.name)
        guide = packet_guide(self.track, self.source, batched=True)
        (folder / "TASK.txt").write_text(guide, encoding="utf-8", newline="\n")
        batches = folder / "batches"
        batches.mkdir()
        for name, batch in self.groups.items():
            write_jsonl(batches / name, batch.values())
        if self.options is not None:
            (folder / "prompts.json").write_bytes(self.options.metadata())
            (folder / "prompts").mkdir()
            for name, text in self._prompts():
                (folder / "prompts" / name).write_bytes(text)

    def check_against(self, expected: Packet) -> None:
        """Reject a stale retry, including edited questions with unchanged IDs."""
        if self.options != expected.options:
            raise ValueError("packet prompt settings changed")
        if (self.track, self.source) != (expected.track, expected.source):
            raise ValueError("packet track or source changed")
        if self.groups.keys() != expected.groups.keys():
            raise ValueError("packet batches do not match the expected questions")
        for name, batch in self.groups.items():
            original = expected.groups[name]
            if batch != original or list(batch) != list(original):
                raise ValueError(f"{name}: questions or order do not match the expected packet")
        for slug, path in self.documents.items():
            if path.read_bytes() != expected.documents[slug].read_bytes():
                raise ValueError(f"{path}: document contents differ from the original packet")

    def write_responses(self, received: dict[str, dict], folder: Path) -> None:
        for name, batch in self.groups.items():
            rows = [received[uid] for uid in batch if uid in received]
            if rows:
                write_jsonl(folder / name, rows)


def collect(packet: Packet, files: list[Path], folder: Path, *, answers: Path | None = None) -> int:
    """Bind standalone chat replies to their original batches using only case IDs."""
    received = {} if answers is None else packet.received(answers)
    expected = {uid for group in packet.groups.values() for uid in group}
    for path in files:
        if is_link(path) or not path.is_file():
            raise ValueError(f"{path}: expected a regular response file")
        text = path.read_text(encoding="utf-8-sig").strip()
        # Permit one complete code block for manually copied chat replies only.
        fence = re.fullmatch(r"\x60{3}(?:jsonl|ndjson|json)?[ \t]*\n(.+)\n\x60{3}", text,
                             re.IGNORECASE | re.DOTALL)
        if fence:
            text = fence[1]
        for i, row in enumerate(parse_jsonl(text.split("\n"), str(path)), 1):
            validate_prediction(row, f"{path}:{i}")
            uid = row["id"]
            if uid not in expected:
                raise ValueError(f"{path}:{i}: case {uid!r} is outside this packet")
            if uid in received:
                raise ValueError(f"{path}:{i}: duplicate response for {uid!r}")
            received[uid] = row
    packet.write_responses(received, folder)
    return len(received)


def merge(packet: Packet, answers: Path, retry: Path, replies: Path, folder: Path) -> int:
    """Reconstruct original batches, retaining every accepted answer unmodified."""
    received = packet.received(answers)
    expected = packet.remaining(received)
    if not expected.total:
        raise ValueError("all questions already have replies")
    Packet.load(retry).check_against(expected)
    # The retry is restricted to pending IDs, so no reply can replace an old one.
    received.update(expected.received(replies))
    packet.write_responses(received, folder)
    return len(received)


def read_packet(packet: Packet, folder: Path, *, method: str, limit: int | None = None) -> int:
    """Run one of the offline demo rules on a reader packet, never the suite."""
    if limit is not None and limit < 1:
        raise ValueError("--limit must be a positive integer")
    if method not in ("id", "both"):
        raise ValueError("choose id or both")
    lookups = {}
    received = 0
    for name, batch in packet.groups.items():
        rows = []
        for question in batch.values():
            slug = question["doc"]
            if slug not in lookups:
                path = packet.documents[slug]
                if packet.source == "csv":
                    table = read_table(path)
                else:
                    cells = ([row[k] for k in FIELDS] for row in extract_pdf(path))
                    table = validate_rows(cells, str(path))
                lookups[slug] = Lookup(table)
            rows.append(lookups[slug].predict(question, use_label=method == "both"))
            received += 1
            if received == limit:
                break
        write_jsonl(folder / name, rows)
        if received == limit:
            break
    return received
