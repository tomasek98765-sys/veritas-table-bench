"""Rebuild Meter-24 inputs and audit recorded first replies using Veritas 1.4.0."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

from veritas import __version__
from veritas.protocol import encoded, digest, object_from
from veritas.world import columns, guided, gate

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
LANGS = ("cs", "en")
READERS = ("A", "B")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def projects(plan, data):
    require(__version__ == "1.4.0" and digest(data) == plan["csv"], "source or input changed")
    rows = columns.mapped(data.decode(), ["Asset", "Section", "Energy"], fixed_unit="kWh", comma=True)
    tests = {code: guided.select(rows, code, "all") for code in LANGS}
    for code, p in tests.items():
        require(len(p.cases) == 12 and p.packet.sha256 == plan["packet"][code], "request digest")
        require(digest(encoded([x["gold"] for x in p.cases])) == plan["keys"][code], "reference digest")
        require(Counter(x["gold"]["status"] for x in p.cases)
                == dict(answer=4, unknown=4, conflict=4), "decision coverage")
    require(len({x["group"] for p in tests.values() for x in p.cases}) == 12, "language groups")
    packets = b"".join(p.requests() for p in tests.values())
    require(digest(packets) == plan["flat"] and b"private-" not in packets, "packet or column leakage")
    return tests, packets


def issue(out, plan, packets):
    out.mkdir()
    for reader in READERS:
        work = out / reader
        work.mkdir()
        (work / "requests.jsonl").write_bytes(packets)
        for name in ("plan.json", "collect.py"):
            shutil.copyfile(HERE / name, work / name)
        for name, pin in plan["adapter"].items():
            data = (ROOT / name).read_bytes()
            require(digest(data) == pin, "adapter changed")
            (work / Path(name).name).write_bytes(data)
        print("Issued", reader, digest(packets))


def instant(value):
    dt = datetime.fromisoformat(value)
    require(dt.utcoffset() is not None and not dt.utcoffset().total_seconds(), "expected UTC")
    return dt


def journal(reader, source, plan, records, collector):
    base = source / reader
    proof = object_from((base / "inspection.json").read_text(encoding="ascii"), "inspection")
    meta = proof["receipt"]
    spec = plan["models"][reader]
    require((meta["reader"], meta["weights_sha256"], meta["name"], meta["requests_sha256"],
             meta["collector_sha256"], meta["runtime"]) ==
            (reader, spec["digest"], spec["name"], plan["flat"], collector, "0.3.38"), "inspection")
    raw = (base / "journal.jsonl").read_bytes()
    lines = [object_from(line, "event") for line in raw.decode().splitlines()]
    require(len(lines) == 2 * len(records) and raw.endswith(b"\n"), "journal incomplete or repeated")
    prev = inspected = instant(proof["inspected"])
    replies = []
    for no, row in enumerate(records, 1):
        a, b = lines[2 * no - 2:2 * no]
        common = dict(reader=reader, position=no, id=row["id"], prompt_sha256=row["prompt_sha256"])
        require(a == dict(common, stage="start", time=a["time"])
                and b == dict(common, stage="response", output=b["output"], time=b["time"]), "event sequence")
        require(isinstance(b["output"], str) and prev <= instant(a["time"]) <= instant(b["time"]), "receipt")
        prev = instant(b["time"])
        replies.append(dict(id=row["id"], prompt_sha256=row["prompt_sha256"],
                            outcome="response", output=b["output"]))
    return replies, (inspected, instant(lines[0]["time"]), prev), meta["runtime_sha256"]


def score(plan, tests, replies):
    outputs = {}
    total = [Counter() for _ in READERS]
    changes = Counter()
    for pos, (code, p) in enumerate(tests.items()):
        runs = [dict(name=plan["models"][key]["name"], replies=replies[key][12 * pos:12 * (pos+1)])
                for key in READERS]
        session = guided.save(p, "all", runs)
        require(b"private-" not in session, "unselected metadata")
        checked, report = guided.evaluate(session)
        require(checked.requests() == p.requests(), "prompt drift")
        gate_result = gate.assess(session, expected=plan["packet"][code], max_unsupported=0,
                                  max_regressions=0)
        xml = gate.junit(gate_result)
        require(int(ET.fromstring(xml).attrib["failures"]) == sum(not x["ok"] for x in gate_result["checks"]),
                "JUnit mismatch")
        for i, run in enumerate(report["runs"]):
            s = run["summary"]
            require(s == gate_result["runs"][i]["counts"] and s["total"] == 12, "gate counts")
            total[i].update({k: s[k] for k in ("passed", "total", "invalid", "decision_correct",
                                              "grounded", "citation_cases", "unsafe_answers")})
            for case in p.cases:
                actual, gold = run["items"][case["id"]], case["gold"]
                total[i][gold["status"] + "_passed"] += int(actual["passed"])
                pred = actual["prediction"]
                if (pred and gold["status"] == pred["status"] == "answer"
                        and pred["value"] == gold["value"] and pred["unit"] == gold["unit"]
                        and set(pred["citations"]) != set(gold["citations"])):
                    total[i]["same_text_value_wrong_citation"] += 1
        changes.update(gate_result["changes"])
        outputs.update({code + ".json": session, code + "-gate.json": encoded(gate_result) + b"\n",
                        code + "-junit.xml": xml, code + "-details.json": encoded(report) + b"\n"})
    outputs["summary.json"] = encoded(dict(counts=dict(zip(READERS, total)), changes=changes)) + b"\n"
    return outputs


def replay(source, plan, tests, packets):
    records = [json.loads(s) for s in packets.splitlines()]
    collector = digest((HERE / "collect.py").read_bytes())
    a, (a0, a1, a2), lib_a = journal("A", source, plan, records, collector)
    b, (b0, b1, b2), lib_b = journal("B", source, plan, records, collector)
    require(lib_a == lib_b and len(lib_a) == 64 and a0 <= b0 <= a1 <= a2 <= b1 <= b2, "collection order")
    return score(plan, tests, dict(A=a, B=b))


def main(command, folder):
    plan = json.loads((HERE / "plan.json").read_bytes())
    tests, packets = projects(plan, (HERE / "readings.csv").read_bytes())
    source = Path(folder)
    if command == "issue":
        issue(source, plan, packets)
        return
    require(command in ("score", "replay"), "expected issue, score or replay")
    outputs = replay(source, plan, tests, packets)
    target = source / "results"
    if command == "score":
        target.mkdir()
        for name, data in outputs.items():
            (target / name).write_bytes(data)
    require({p.name: p.read_bytes() for p in target.iterdir()} == outputs, "published result changed")
    print("Replayed", outputs["summary.json"].decode().strip())


if __name__ == "__main__":
    main(*sys.argv[1:])
