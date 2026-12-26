"""Locate an explicitly declared row-exclusion sentence without inspecting answers or private selectors."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re

from veritas.protocol import Requests, digest, encoded, object_from, read_file, unpack

DEFAULT = Path(__file__).with_name("excluded_rows.json")
KINDS = ("none", "ambiguous", "before", "after")
LANGUAGES = ("cs", "en")
ENDS = (".", "?", "!")


@dataclass(frozen=True)
class Phrase:
    left: str
    first: str
    separator: str
    second: str
    right: str

    @classmethod
    def parse(cls, text):
        if (not isinstance(text, str) or not text.isprintable() or text != text.strip()
                or len(text) > 320 or not text.endswith(".")):
            raise ValueError("use a printable, trimmed exclusion sentence ending in a period")
        tokens = re.split(r"\{(id|label)\}", text)
        if (len(tokens) != 5 or set(tokens[1::2]) != {"id", "label"}
                or any(c in part for part in tokens[::2] for c in "{}")
                or not tokens[2] or not tokens[4]
                or any(re.match(r"\w", c) for c in (tokens[0][-1:], tokens[2][0], tokens[2][-1], tokens[4][0]))):
            raise ValueError("include exactly one literal {id} and one {label} at whole-term boundaries")
        return cls(*tokens)

    def sentence(self, row):
        # A row's text is always data, even when it contains braces or looks like another slot.
        return "".join((self.left, row[self.first], self.separator, row[self.second], self.right))


@dataclass(frozen=True)
class Profile:
    cs: tuple[Phrase, ...]
    en: tuple[Phrase, ...]
    sha256: str

    @classmethod
    def create(cls, raw):
        if len(raw) > 65536:
            raise ValueError("profile too large")
        d = object_from(raw.decode("utf-8-sig"), "exclusion profile")
        if set(d) != {"schema", "cs", "en"} or d["schema"] != "veritas-excluded-rows-v1":
            raise ValueError("expected veritas-excluded-rows-v1 with cs and en")
        groups = []
        for lang in LANGUAGES:
            if type(d[lang]) is not list or len(d[lang]) > 32:
                raise ValueError("use a list of up to 32 sentences per language")
            phrases = tuple(Phrase.parse(x) for x in d[lang])
            if len(phrases) != len(set(phrases)):
                raise ValueError("duplicate exclusion sentence")
            groups.append(phrases)
        if not any(groups):
            raise ValueError("expected at least one exclusion sentence")
        return cls(*groups, digest(raw))

    @classmethod
    def load(cls, path=DEFAULT):
        return cls.create(read_file(path, 65536))

    def phrases(self, language):
        if language not in LANGUAGES:
            raise ValueError("unknown question language")
        return self.cs if language == "cs" else self.en


@dataclass(frozen=True)
class Region:
    kind: str
    start: int
    end: int
    row: int | None = None
    phrase: int | None = None

    def keep(self, text):
        return text[self.start:self.end]

    def record(self, question):
        retained = self.keep(question["question"])
        return dict(request=question["id"], lang=question["lang"], position=self.kind,
                    start=self.start, end=self.end, row=self.row, phrase=self.phrase,
                    retained_sha256=digest(retained.encode()))


def _matches(text, rows, choices):
    if not text.endswith(ENDS):
        return
    for i, phrase in enumerate(choices):
        if not text.startswith(phrase.left) and not text.endswith(phrase.right):
            continue
        for j, row in enumerate(rows):
            sentence = phrase.sentence(row)
            size = len(sentence) + 1
            if len(text) <= size:
                continue
            if text.startswith(sentence + " ") and not text[size].isspace():
                yield Region("before", size, len(text), j, i)
            if text.endswith(" " + sentence) and text[-size-1] in ENDS:
                yield Region("after", 0, len(text) - size, j, i)


def locate(question, rows, profile):
    """Use one unambiguous edge, with no second eligible clause on either side."""
    text = question["question"]
    choices = profile.phrases(question["lang"])
    options = _matches(text, rows, choices)
    item = next(options, None)
    if item is None:
        return Region("none", 0, len(text))
    if next(options, None) or next(_matches(item.keep(text), rows, choices), None):
        return Region("ambiguous", 0, len(text))
    return item


def positions(records):
    counts = Counter(r["position"] for r in records)
    return {k: counts[k] for k in KINDS}


def plan(packet, profile):
    if Requests.create(packet.records) != packet:
        raise ValueError("different request order or digest")
    records = []
    for req in packet.records:
        q, rows = unpack(req)
        records.append(locate(q, rows, profile).record(q))
    raw = b"".join(encoded(row) + b"\n" for row in records)
    summary = dict(schema="veritas-exclusion-plan-v1", requests_sha256=packet.sha256,
                   profile_sha256=profile.sha256, positions_sha256=digest(raw),
                   total=len(records), counts=positions(records),
                   languages={lang: positions(r for r in records if r["lang"] == lang) for lang in LANGUAGES})
    return summary, raw


def receipt(summary):
    return digest(encoded(summary) + b"\n")
