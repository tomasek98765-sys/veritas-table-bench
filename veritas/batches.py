"""Write questions or predictions in batches and load consecutive JSONL files."""

from collections.abc import Iterator, Mapping
from pathlib import Path
import re
import stat

from .data import SLUG, _audit_question, _text, read_jsonl, write_jsonl
from .scoring import validate_prediction


def _name(number: int) -> str:
    return f"batch-{number:05d}.jsonl"


def write_batches(path: Path, records: list[dict], batch_size: int) -> int:
    """Split records in input order into a fresh subdirectory of a staged export."""
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch size must be a positive integer")
    if not records:
        raise ValueError("cannot export empty batches")
    path.mkdir()
    starts = range(0, len(records), batch_size)
    for number, start in enumerate(starts, 1):
        write_jsonl(path / _name(number), records[start:start + batch_size])
    return len(starts)


def is_link(path: Path) -> bool:
    """Include Windows junctions on Python versions without Path.is_junction()."""
    if path.is_symlink():
        return True
    try:
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
    except FileNotFoundError:
        return False
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _batch_files(path: Path, *, partial: bool = False) -> list[Path]:
    if is_link(path):
        raise ValueError(f"{path}: batch directory cannot be a symlink")
    if not path.is_dir():
        raise ValueError(f"{path}: expected a batch directory")
    files = {}
    for entry in path.iterdir():
        if is_link(entry) or not entry.is_file():
            raise ValueError(f"{entry}: expected a regular file, no symlinks or subdirectories")
        if not entry.name.lower().endswith(".jsonl"):
            continue
        match = re.fullmatch(r"batch-([0-9]+)\.jsonl", entry.name)
        number = int(match[1]) if match else 0
        if not number or entry.name != _name(number):
            raise ValueError(f"{entry}: unexpected JSONL filename, expected batch-00001.jsonl "
                             "and consecutive numbers")
        files[number] = entry
    if partial:
        return [files[i] for i in sorted(files)]
    if not files:
        raise ValueError(f"{path}: no batches found, expected batch-00001.jsonl")
    numbers = range(1, len(files) + 1)
    for number in numbers:
        if number not in files:
            raise ValueError(f"{path}: missing {_name(number)}")
    return [files[i] for i in numbers]


def _records(files: list[Path]) -> Iterator[tuple[str, str, dict]]:
    """Check ID uniqueness across files and retain locations for readable diagnostics."""
    seen = {}
    for batch in files:
        try:
            rows = read_jsonl(batch)
        except UnicodeDecodeError as exc:
            raise ValueError(f"{batch}: invalid UTF-8: {exc}") from exc
        for line, row in enumerate(rows, 1):
            uid = row.get("id")
            source = f"{batch}:{line}"
            if not _text(uid):
                raise ValueError(f"{source}: missing or invalid case ID")
            if uid in seen:
                raise ValueError(f"{source}: duplicate case ID {uid!r}, first seen at {seen[uid]}")
            seen[uid] = source
            yield batch.name, source, row


def read_batches(path: Path, *, predictions: bool = False) -> list[dict]:
    """Combine contiguous batches. The scorer aligns predictions by case ID."""
    records = []
    for _, source, row in _records(_batch_files(path)):
        if predictions:
            validate_prediction(row, source)
        records.append(row)
    return records


def questions(packet: Path) -> Iterator[tuple[str, dict]]:
    """Yield a single validated track in packet order, without reading any key."""
    if is_link(packet):
        raise ValueError(f"{packet}: packet cannot be a symlink")
    files = _batch_files(packet / "batches")
    track = None
    for name, source, question in _records(files):
        structured = "query" in question
        if track is None:
            track = structured
        elif track != structured:
            raise ValueError(f"{source}: mixed text and structured questions")
        if structured:
            try:
                _audit_question(question)
            except ValueError as exc:
                raise ValueError(f"{source}: {exc}") from exc
        elif (question.keys() != {"id", "doc", "lang", "question"}
              or question["lang"] not in ("cs", "en")
              or not _text(question["doc"]) or not SLUG.fullmatch(question["doc"])
              or not _text(question["question"])):
            raise ValueError(f"{source}: invalid reader question")
        yield name, question


def responses(answers: Path, expected: Mapping[str, Mapping]) -> Iterator[tuple[str, dict]]:
    """Check placement as well as schema, even when some files are absent."""
    replies = _batch_files(answers, partial=True)
    for path in replies:
        if path.name not in expected:
            raise ValueError(f"{path}: unexpected batch outside packet")
    for name, source, reply in _records(replies):
        validate_prediction(reply, source)
        uid = reply["id"]
        if uid not in expected[name]:
            raise ValueError(f"{source}: case {uid!r} does not belong to {name}")
        yield name, reply


def progress(packet: Path, answers: Path) -> dict:
    """Check incoming response coverage against a reader packet without using the key."""
    expected: dict[str, dict] = {}
    for name, question in questions(packet):
        expected.setdefault(name, {})[question["id"]] = None
    total = sum(map(len, expected.values()))
    received = 0
    for name, reply in responses(answers, expected):
        del expected[name][reply["id"]]
        received += 1
    pending = [{"file": name, "missing_ids": list(ids)} for name, ids in expected.items() if ids]
    return {"total": total, "received": received, "total_batches": len(expected),
            "complete_batches": len(expected) - len(pending), "pending": pending}
