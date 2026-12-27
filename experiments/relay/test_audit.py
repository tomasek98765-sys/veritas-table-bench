"""Synthetic rule controls for the audit. No inference and no original replies."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import unittest

from veritas.protocol import digest, encoded
from veritas.world import guided, results

from . import analysis, collect, receipts


def control(project, *, mode="both", change=None):
    blank = results.rules(project, mode)
    replies = []
    for case, request, pred in zip(project.cases, project.packet.records, blank, strict=True):
        pred["id"] = case["echo"]
        text = encoded(pred).decode() if change is None else change(case, pred)
        replies.append(dict(id=case["id"], prompt_sha256=request["prompt_sha256"], outcome="response", output=text))
    data = guided.save(project, "stress-all", [dict(name="rule", replies=replies)])
    run = guided.evaluate(data)[1]["runs"][0]
    return replies, run


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.projects, cls.requests = receipts.frozen()

    def test_case_shortcuts_follow_selectors_not_packet_positions(self):
        def projection(p):
            links = analysis.case_links(p)
            return {links[c["id"]]: (c["selector"], c["variant"], c["gold"]["status"]) for c in p.cases}

        en = projection(self.projects["en"])
        self.assertEqual(en, projection(self.projects["cs"]))
        for i in range(1, 49, 4):
            group = [en[f"r{n:02d}"] for n in range(i, i + 4)]
            self.assertEqual(len({selector for selector, _, _ in group}), 1)
            self.assertEqual([variant for _, variant, _ in group], [0, 1, 2, 3])
        damaged = deepcopy(self.projects["en"])
        damaged.cases[0].update(damaged.cases[1])
        with self.assertRaises(ValueError):
            analysis.case_links(damaged)

    def test_complete_rule_and_decimal_equivalence(self):
        def comma(case, pred):
            if case["variant"] & 2:
                pred["citations"].reverse()
                if pred["value"] is not None:
                    pred["value"] = pred["value"].replace(".", ",").replace("-", "−")
            return encoded(pred).decode()

        for p in self.projects.values():
            replies, run = control(p, change=comma)
            check = analysis.audit(p, replies, run)
            self.assertEqual(check["scores"]["exact"], [48, 48])
            self.assertEqual(check["scores"]["unsafe"], [0, 32])
            self.assertEqual(check["stability"]["wording"]["changed"], 0)
            self.assertEqual(check["stability"]["order"]["comparable"], 24)
            self.assertEqual(check["stability"]["all_passed"], 12)

    def test_invalid_is_failure_without_a_fictitious_field_change(self):
        def flip(case, pred):
            if case["variant"] & 1:
                return encoded(dict(pred, id=case["id"])).decode()
            return encoded(pred).decode()

        p = self.projects["cs"]
        replies, run = control(p, change=flip)
        check = analysis.audit(p, replies, run)
        self.assertEqual(check["failures"], {"wrong_id": 24})
        self.assertTrue(all(v["invalid"] == 8 for v in check["by_target"].values()))
        self.assertEqual(check["stability"]["order"], dict(gains=0, losses=24, comparable=0, changed=0, total=24))
        self.assertEqual(check["stability"]["wording"]["comparable"], 12)
        a = control(p)[1]["items"]
        self.assertEqual(analysis.paired(a, run["items"]), dict(both=24, only_first=24, only_second=0, neither=0))

    def test_altered_scores_are_rejected(self):
        p = self.projects["en"]
        replies, run = control(p, mode="id")
        check = analysis.audit(p, replies, run)
        self.assertEqual(check["scores"]["unsafe"], [24, 32])
        self.assertEqual(check["by_target"], {
            "answer": dict(total=16, exact=16, unsafe=0, invalid=0),
            "conflict": dict(total=16, exact=0, unsafe=16, invalid=0),
            "unknown": dict(total=16, exact=8, unsafe=8, invalid=0),
        })
        for path, key in [(("summary",), "passed"), (("stability", "wording"), "gains"),
                          (("items", p.cases[0]["id"]), "passed")]:
            copy = deepcopy(run)
            obj = copy
            for i in path:
                obj = obj[i]
            obj[key] = 100
            with self.assertRaises(ValueError):
                analysis.audit(p, replies, copy)

    def test_synthetic_journal_integrity(self):
        # Fictional reader, distinct plan and fixed timestamps. Only in memory.
        letter = "fixture"
        plan = dict(runtime_sha256="unit-test", models={letter: ["test", "no-model", "test"]})
        beginning = datetime(2001, 1, 1, tzinfo=timezone.utc)

        def at(n):
            return (beginning + timedelta(seconds=n)).isoformat()

        receipt = collect.line(dict(model=letter, file="no-model", sha256="test",
                                    plan=receipts.PLAN, runtime="unit-test", count=96))
        journal = []
        for n, req in enumerate(self.requests):
            journal.append(collect.line(dict(begin=req["id"], pin=req["prompt_sha256"], at=at(n * 4))))
            journal.append(collect.line(dict(end=req["id"], output="test", at=at(n * 4 + 1))))

        def docs(lines):
            snapshots = {"inspection.json": receipt, "journal.jsonl": b"".join(lines)}
            for step, count in (("first", 1), ("resume", 96)):
                data = dict(count=count, end=at(4 * count - 2), inspection=digest(receipt),
                            prefix=digest(b"".join(lines[:count * 2])))
                snapshots[step + ".json"] = json.dumps(data, sort_keys=True).encode()
            return snapshots

        proofs = docs(journal)
        parsed = receipts.read_journal(letter, plan, self.requests, proofs)
        self.assertEqual(parsed.outputs, ["test"] * 96)
        damaged = [
            docs(journal[:-1]), docs(journal[:-2]), docs(journal + journal[:2]),
            docs(journal[2:4] + journal[:2] + journal[4:]),
            docs([journal[0].replace(b"2001", b"2020"), *journal[1:]]),
            docs([journal[0].replace(b'"pin"', b'"missing"'), *journal[1:]]),
            docs([journal[0].replace(b'"at"', b'"at":0,"at"'), *journal[1:]]),
            docs([journal[0], journal[1].replace(b'"test"', b'null'), *journal[2:]]),
            {**proofs, "journal.jsonl": proofs["journal.jsonl"].replace(b'test', b'other', 1)},
            {**proofs, "inspection.json": receipt.replace(b'no-model', b'other')},
            {**proofs, "first.json": proofs["resume.json"]},
        ]
        for n, altered in enumerate(damaged):
            with self.subTest(n=n), self.assertRaises(ValueError):
                receipts.read_journal(letter, plan, self.requests, altered)
