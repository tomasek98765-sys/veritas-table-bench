"""Build an offline, bilingual review from the frozen first replies and the citation recount."""

from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from zipfile import BadZipFile

from . import audit_citations as checks


def review_data(files: dict, summary: dict, cases: list[dict]) -> dict:
    decisions = {(r["task"], r["reader"], r["request"]): r for r in cases}
    checks.require(len(decisions) == len(cases), "duplicate case")
    tasks, questions, tables = {}, {}, {}
    for task, folder in checks.TASKS.items():
        tasks[task] = []
        count = int(task.split("-")[-1])
        raw = checks.by_id(files[checks.packet_root(task) + "requests.jsonl"], count)
        outputs = {reader: checks.by_id(files[f"{checks.BASE}{folder}/{reader}/responses.jsonl"], count)
                   for reader in checks.MODELS}
        for uid, request in sorted(raw.items()):
            data = json.loads(request["prompt"].splitlines()[-1])
            question, = data["questions"]
            table = question["doc"]
            checks.require(tables.setdefault(table, data["rows"]) == data["rows"], "changed table")
            attempts = []
            reference = None
            for reader in checks.MODELS:
                verdict = decisions.pop((task, reader, uid))
                flags = [verdict[k] for k in ("row_consistent", "answer_consistent", "exact")]
                checks.require(flags[0] >= flags[1] >= flags[2], "wrong check order")
                reply = outputs[reader][uid]["output"]
                output = json.loads(reply)
                checks.require(output["status"] == verdict["given"] and output["id"] == uid
                               and sorted(output["citations"]) == verdict["cited"], "changed reply")
                current = {key: verdict[key] for key in ("code", "label", "expected", "required")}
                checks.require(reference is None or reference == current, "reference mismatch")
                reference = current
                attempts.append({"stage": sum(flags), "text": reply})
            row = dict(question, **reference, attempts=attempts)
            checks.require(questions.setdefault(uid, row) == row, "changed repeated question")
            tasks[task].append(uid)
    checks.require(not decisions and len(questions) == 5840, "coverage changed")
    return {"tasks": tasks, "questions": questions, "tables": tables, "counts": summary["runs"],
            "readers": list(checks.MODELS.values()), "source": summary["source"]}


def render(files, summary, cases):
    def asset(suffix):
        return Path(__file__).with_suffix(suffix).read_text(encoding="utf-8")

    data = checks.encode(review_data(files, summary, cases)).decode().replace("<", "\\u003c")
    script = asset(".js")
    signature = b64encode(sha256(script.encode()).digest()).decode()
    instructions = files[checks.packet_root("Territories-80") + "TASK.txt"].decode()
    credit = instructions[instructions.index("Data credit"):]
    license_text = (Path(__file__).resolve().parents[1] / "LICENSE").read_text(encoding="utf-8")
    template = asset(".html")
    for key, value in (("STYLES", asset(".css")), ("SCRIPT_HASH", signature),
                       ("DATA_NOTICE", escape(credit)), ("SOFTWARE_LICENSE", escape(license_text)),
                       ("LOGIC", script), ("RECORDS", data)):
        token = "{{" + key + "}}"
        checks.require(template.count(token) == 1, "invalid review template")
        template = template.replace(token, value)
    return template.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Veritas-0.3.0.zip or extracted folder")
    parser.add_argument("--packets", type=Path, help="reader-tasks folder for a trusted source checkout")
    parser.add_argument("--out", required=True, type=Path, help="new HTML file")
    args = parser.parse_args()
    try:
        files = checks.inputs(args.source, args.packets)
        data = render(files, *checks.audit(files))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("xb") as output:
            output.write(data)
        print(f"{args.out}  {sha256(data).hexdigest()}")
    except (ValueError, KeyError, OSError, BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
