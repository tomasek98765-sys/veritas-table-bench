"""Exercise the actual JavaScript scorer against Python and the manual cases."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tools.evidence_audit import REFERENCE, probes
from tools.world.evidence import data
from veritas.evidence import judge
from veritas.protocol import encoded, read_file


def parity():
    total, groups = 0, []
    for uid, item in data()["cases"].items():
        task, key = item["task"], item["key"]
        tests = []
        for p, expected in probes(task, REFERENCE[uid]):
            actual = judge(task, p)
            if any(actual[k] != v for k, v in expected.items()):
                raise ValueError(f"{uid}: Python failed the independent control")
            tests.append((encoded(p).decode(), actual))
        valid = dict(id=uid, status="answer", **key["alternatives"][0])
        for extra in (dict(citations=["outside"]), dict(unit="wrong"), dict(unit=" "+valid["unit"]+" "),
                      dict(status="unknown", value=None, unit=None, citations=[]),
                      dict(status="abstain", value=None, unit=None, citations=[]),
                      dict(status="conflict", value=None, unit=None), dict(value="10.00000000000000000000001"),
                      dict(value=" +0010,000 " if task["op"]!="argmax" else "Žluťoučký")):
            reply = dict(valid, **extra)
            tests.append((encoded(reply).decode(), judge(task, reply)))
        raw = json.dumps(valid, ensure_ascii=False)
        for extra in (dict(value=None), dict(id="other"), dict(citations=["A","A"]),
                      dict(citations=[False]), dict(value=10), dict(unknown=0), dict(unit=" ")):
            tests.append((json.dumps(dict(valid, **extra)), None))
        for bad in (raw.replace('{"id"', '{"i\\u0064":"bad","id"'), raw.replace('{"id"', '{"value":"bad","id"'),
                    raw + "\n" + raw, "[]", "{}", "0", "null", "{", "```json\n" + raw + "\n```"):
            tests.append((bad, None))
        total += len(tests)
        groups.append((key, tests))
    runner = Path(__file__).with_name("evidence_score.cjs")
    p = subprocess.run(["node", str(runner)], input=encoded(groups), stdout=subprocess.PIPE, check=True)
    if int(p.stdout) != total:
        raise ValueError("incomplete JavaScript evidence tests")
    return total


class BrowserParity(unittest.TestCase):
    def test_design_warnings_and_live_replays_are_distinct(self):
        content = data()
        self.assertEqual(len(content["cases"]), 22)
        checks = content["review"]
        self.assertEqual({k: v["state"] for k, v in checks.items()}, {
            "ok": "ready", "banned": "no_permitted_citation", "withdrawn": "no_rule",
            "missing": "no_rule", "conflict": "ambiguous_price", "priority": "non_unique_rule",
            "trace": "selection_unobserved"})
        self.assertEqual(checks["banned"]["known"], {"value": "10", "unit": "JPY"})
        self.assertIsNone(checks["withdrawn"]["known"])
        self.assertEqual({(r["case"], r["reader"], r["lang"]) for r in content["probes"]},
                         {(uid, reader, lang) for uid, lang in (("d028", "cs"), ("d034", "en"))
                          for reader in ("window", "gru")})

    def test_page_rejects_an_edited_replay_or_summary_before_assembly(self):
        for changed in ("cases.jsonl", "summary.json", "probes.jsonl", "prefix.jsonl"):
            def altered(path):
                return read_file(path) + (b" " if path.name == changed else b"")

            with self.subTest(file=changed), patch("tools.world.evidence.read_file", side_effect=altered):
                with self.assertRaisesRegex(ValueError, "changed"):
                    data()

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional")
    def test_javascript_matches_every_checked_answer_and_rejects_malformed_input(self):
        self.assertGreater(parity(), 1400)


if __name__ == "__main__":
    print(parity(), "JavaScript checks passed")
