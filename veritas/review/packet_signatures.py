"""Compare visible single-turn packets on six explicit criteria. No evaluation data or model calls."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from veritas.data import FIELDS
from veritas.protocol import Requests, encoded, overlap_identity, overlap_text, unpack

SINGLE = ("exact", "ordered", "content", "question", "table")
FIELDS_TO_CHECK = (*SINGLE, "row")
RULES = (*FIELDS_TO_CHECK, "any")
# The 12 request streams first published in 0.4.0 under explore/reader-tasks/REQUESTS.txt.
RELEASE = {
    "Districts-576": (576, "2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf"),
    "Signal-48": (48, "cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f"),
    "Filters-756": (756, "2bd246f4b35d4b2a2def7d127d07bcf95f032a26b6383bb8500b184d724abee9"),
    "Order-1512": (1512, "1515ad8d2040a10189bef68f6a74d731342026ebf92f0bb7cd78566461ec72cb"),
    "Beroun-576": (576, "a70531b646590278ebc1af09c94d46370fdf57c69f04c78cc597eb724de6aeb5"),
    "Placement-768": (768, "92b174e0ba50d4307d7d3cd1230baedac42a76bdc49db66ab88dcffe7b7b2b72"),
    "Names-240": (240, "b6915151c7fc131474f808daeb403c5a23ae51e9a646c2ec73643e2becb8a08f"),
    "Public-500": (500, "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5"),
    "Depots-864": (864, "4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586"),
    "Wordings-5184": (5184, "0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552"),
    "Tables-576": (576, "31c49503dc2bee3b5f9e4d6b2a29280319cf02599fdd5364d6aeb4d39748822f"),
    "Territories-80": (80, "025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4"),
}


@dataclass(frozen=True, slots=True)
class Item:
    uid: str
    exact: bytes
    ordered: bytes
    content: bytes
    question: bytes
    table: bytes
    rows: frozenset[bytes]


@dataclass(frozen=True, slots=True)
class Profile:
    sha256: str
    items: tuple[Item, ...]

    def description(self):
        counts = {field: len({getattr(item, field) for item in self.items}) for field in SINGLE}
        counts["row"] = len({row for item in self.items for row in item.rows})
        return dict(requests_sha256=self.sha256, count=len(self.items), distinct=counts)


def fingerprint(value):
    return sha256(encoded(value)).digest()


def profile(packet: Requests) -> Profile:
    """Bind the unmodified prompt as well as comparison keys with explicitly relaxed scope."""
    verified = Requests.create(packet.records)
    if packet.sha256 != verified.sha256 or packet.records != verified.records:
        raise ValueError("the reader packet was modified or reordered")
    result, cache = [], {}
    for record in verified.records:
        q, rows = unpack(record)
        text = q["question"]
        ordered = tuple(tuple(r[k] for k in FIELDS) for r in rows)
        order_key = fingerprint(ordered)
        if order_key not in cache:
            cache[order_key] = (fingerprint(sorted(ordered)), frozenset(fingerprint(overlap_identity(r)) for r in rows))
        table, identities = cache[order_key]
        result.append(Item(q["id"], bytes.fromhex(record["prompt_sha256"]),
                           fingerprint([q["lang"], text, order_key.hex()]),
                           fingerprint([q["lang"], text, table.hex()]),
                           fingerprint(overlap_text(text)), table, identities))
    return Profile(packet.sha256, tuple(result))


def from_file(path: Path, *, release_name=None):
    """Check all records using the existing packet and ZIP readers before accepting them."""
    packet = Requests.load(path)
    if release_name is not None and RELEASE[release_name] != (len(packet.records), packet.sha256):
        raise ValueError(f"{release_name} differs from its registered reader packet")
    return profile(packet)


class Index:
    """Keep the first witness per signature, never an expanding cross-product of matches."""

    def __init__(self):
        self.by_field = {key: {} for key in FIELDS_TO_CHECK}
        self.packets = {}
        self.total = 0

    def add(self, name, reference):
        if not name or name in self.packets or reference.sha256 in self.packets.values():
            raise ValueError("duplicate reference packet or name")
        self.packets[name] = reference.sha256
        self.total += len(reference.items)
        seen = set()
        for item in reference.items:
            witness = (name, item.uid)
            for key in SINGLE:
                self.by_field[key].setdefault(getattr(item, key), witness)
            if item.rows not in seen:
                seen.add(item.rows)
                for row in item.rows:
                    self.by_field["row"].setdefault(row, witness)

    def description(self):
        return dict(packets=len(self.packets), count=self.total,
                    distinct={field: len(items) for field, items in self.by_field.items()})


def compare(candidate: Profile, index: Index, *, details=False):
    """Counts are per candidate. For each rule a hit must be witnessed by a single reference request."""
    if not index.packets:
        raise ValueError("at least one reference packet is required")
    counts, reasons = Counter(), Counter()
    seen = {key: set() for key in FIELDS_TO_CHECK}
    evidence = []
    row_hits = {}
    for item in candidate.items:
        matches = {}
        for key in SINGLE:
            signature = getattr(item, key)
            found = index.by_field[key].get(signature)
            if found:
                seen[key].add(signature)
                matches[key] = found
        if item.rows not in row_hits:
            common = {r for r in item.rows if r in index.by_field["row"]}
            seen["row"].update(common)
            row_hits[item.rows] = min((index.by_field["row"][r] for r in common), default=None)
        if row_hits[item.rows] is not None:
            matches["row"] = row_hits[item.rows]
        if (("exact" in matches and "ordered" not in matches)
                or ("ordered" in matches and "content" not in matches)
                or ("content" in matches and not {"table", "question"}.issubset(matches))
                or ("table" in matches and "row" not in matches)):
            raise ValueError("inconsistent packet comparison")
        primary = next(iter(matches), "none")
        reasons[primary] += 1
        counts.update(matches.keys())
        counts["any"] += bool(matches)
        if details:
            evidence.append(dict(candidate=item.uid, primary=primary,
                                 witnesses={k: dict(packet=v[0], request=v[1]) for k, v in matches.items()}))
    summary = dict(candidate_requests=len(candidate.items),
                   matching_requests={k: counts[k] for k in RULES},
                   distinct_matches={k: len(v) for k, v in seen.items()},
                   primary={k: reasons[k] for k in (*FIELDS_TO_CHECK, "none")})
    return summary, evidence
