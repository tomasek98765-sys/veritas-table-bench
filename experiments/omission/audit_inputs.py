"""Independent check of both operator packets using no keys, scoring code or model runtime."""

from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
RECEIPT = "6d5ab52421515d911c0630c5447fddeda71aeda859d3af7102b2fc774bb53e54"
REQUESTS = "8418ea5d22eefae28b919f0b3fe28b7cdffd38fcf2d0984cdbe03839b9c467f8"
DESIGN = "24968242c22a22412f877987210fb59ad7951e64b2912be3b2e1ed4d8fcedb1b"
SCREENS = "e5d24b8b0257ef7186ad3e4edcbc9055b9b5cf39ada31194b16243f37c0c5493"
BASES = {"Districts-576": ("districts", 157, 50), "Signal-48": ("signal48", 14, 10)}
READERS = ("window", "gru")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def compact(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def checked(path, expected):
    data = path.read_bytes()
    check(sha(data) == expected, "different " + path.name)
    return data


def prompts(path, expected):
    with ZipFile(path) as z:
        check(sorted(z.namelist()) == ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"],
              "unexpected reader material")
        body = z.read("Reader/requests.jsonl")
    check(sha(body) == expected, "unexpected prompt file")
    entries = [json.loads(line) for line in body.splitlines()]
    result = {e["id"]: e for e in entries}
    check(len(entries) == len(result) and list(result) == sorted(result), "request order or duplicate")
    return result


def numeric(uid, record):
    """The original pinned first responses all have these limited JSON forms."""
    check(record["outcome"] == "response", "unexpected archived attempt")
    item = json.loads(record["output"])
    check(uid == item["id"], "wrong original reply ID")
    if item["status"] == "answer" and len(item["citations"]) == 1:
        return item["citations"][0], Decimal(item["value"]), item["unit"]


def load_base(name, screen):
    path = ROOT.parent / BASES[name][0]
    requests = prompts(path / "frozen" / (name + ".zip"), screen["requests_sha256"])
    streams = []
    for kind, pin in zip(READERS, screen["run_sha256"], strict=True):
        folder = path / "original" / kind
        run = json.loads(checked(folder / "run.json", pin))
        rows = checked(folder / "responses.jsonl", run["responses_sha256"])
        data = [json.loads(line) for line in rows.splitlines()]
        check([r["id"] for r in data] == list(requests), "incomplete original run")
        streams.append({r["id"]: r for r in data})
    return requests, streams


def validate_probe(before, after, index):
    intro, text, end = before["prompt"].rsplit("\n", 2)
    doc = json.loads(text)
    q, = doc["questions"]
    check(q.pop("id") == before["id"] and not end, "wrong original question")
    doc["rows"].pop(index)
    expected = "q-" + sha(compact([q, doc["rows"]]))[:24]
    q["id"] = expected
    prompt = intro + "\n" + compact(doc).decode() + "\n"
    check(after == {"id": expected, "prompt": prompt, "prompt_sha256": sha(prompt.encode())},
          "unexpected content beyond one deletion and the new ID")


def audit(folder=ROOT / "frozen"):
    checked(ROOT / "DESIGN.md", DESIGN)
    records = json.loads(checked(ROOT.parent / "agreement/screens.json", SCREENS))
    receipt = json.loads(checked(folder / "receipt.json", RECEIPT))
    plan = json.loads(checked(folder / "protocol.json", receipt["protocol_sha256"]))
    mapping = checked(folder / "pairs.jsonl", plan["pairs_sha256"])
    pairs = [json.loads(line) for line in mapping.splitlines()]
    index = {r["request"]: r for r in pairs}
    check(list(index) == sorted(index) and len(index) == len(pairs) == 171, "incomplete pair mapping")
    for pos, pin in enumerate(receipt["assignments"], 1):
        parent = folder / f"reader-{pos}"
        check(sorted(p.name for p in parent.iterdir()) == ["Reader.zip", "assignment.json"], "operator inventory")
        assignment = json.loads(checked(parent / "assignment.json", pin))
        check(assignment["plan_sha256"] == receipt["protocol_sha256"] and assignment["reader"] == pos
              and assignment["system"]["exposure"] == "public" and assignment["requests_sha256"] == REQUESTS
              and assignment["system"] == plan["systems"][pos - 1], "incorrect assignment")
        checked(parent / "Reader.zip", receipt["packet_sha256"])
    check(len(receipt["assignments"]) == 2, "need two assignments")
    probes = prompts(folder / "reader-1/Reader.zip", REQUESTS)
    matched, used = Counter(), []
    for name in BASES:
        screen = records[name]
        requests, streams = load_base(name, screen)
        for uid, req in requests.items():
            left, right = (numeric(uid, stream[uid]) for stream in streams)
            data = json.loads(req["prompt"].splitlines()[-1])
            rows = data["rows"]
            check(uid not in probes and len(rows) == BASES[name][2], "reused prompt or unexpected original")
            matched_rows = [i for i, r in enumerate(rows) if (r["id"], Decimal(r["value"]), r["unit"]) == left]
            if left is None or left != right or len(matched_rows) != 1:
                check(uid not in index, "selected an ineligible original")
                continue
            pair = index[uid]
            check(pair["source"] == screen["requests_sha256"] and pair["lang"] == data["questions"][0]["lang"],
                  "inconsistent sample identity")
            i, = matched_rows
            for key, remove in (("cited", i), ("next", 0 if i + 1 == len(rows) else i + 1)):
                validate_probe(req, probes[pair[key]], remove)
                used.append(pair[key])
            matched[name] += 1
    check(matched == {name: info[1] for name, info in BASES.items()}, "incorrect numeric sample")
    check(len(used) == len(probes) == 342 and set(used) == set(probes), "repeated or missing intervention")
    return receipt


if __name__ == "__main__":
    audit()
    print("Both assignments, 171 original selections and all 342 single-row deletions verified without a key.")
