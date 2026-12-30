"""Offline protocol checks. The round trip uses only the unrelated four-tree tutorial."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from veritas.protocol import digest, encoded
from veritas.world import review, trial
from veritas.world.engine import SAMPLE, parse_csv
from veritas.world.reminders import REMINDERS
from veritas.world.results import rules

from . import analysis, collect, evidence, register, verify

TIME = "2026-01-01T00:00:00+00:00"


def instant(i):
    return {"at": TIME.replace("00:00:00", f"00:00:{i:02}")}


def invoke(*args):
    with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
        code = verify.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class Evidence(unittest.TestCase):
    def test_prepared_folders_never_score_or_claim_a_registration(self):
        with TemporaryDirectory() as work:
            root = Path(work) / "readers"
            out = Path(work) / "scores"
            pin = register.prepare(root)
            state = evidence.inventory(root)
            self.assertFalse(state.ready)
            self.assertIsNone(state.observation)
            self.assertEqual(state.status()["completed"], dict(S=0, M=0, L=0))
            with self.assertRaises(ValueError):
                verify.documents(state)
            with self.assertRaises(ValueError):
                evidence.record(root, "bad", pin)
            self.assertFalse((root / evidence.MARK).exists())
            code, info, message = invoke("--readers", root, "--out", out)
            self.assertEqual(code, 1)
            self.assertIn("No primary result", message)
            self.assertNotIn("exact", info)
            self.assertFalse(out.exists())
            (root / "M/.collecting").mkdir()
            self.assertEqual(invoke("--readers", root)[0], 2)
            (root / "M/.collecting").rmdir()
            (root / "L/requests.jsonl").write_bytes(b"edited")
            self.assertEqual(invoke("--readers", root)[0], 2)
            self.assertEqual(invoke()[0], 0)

    def test_observation_binds_all_inspections_and_is_canonical(self):
        # Labels, digest and binary inputs are deliberately unrelated to Places.
        data = {c: ("test-only-" + c).encode() for c in evidence.CODES}
        proof = dict(revision="1" * 40, plan_sha256="unit", observed=TIME,
                     inspections={k: digest(v) for k, v in data.items()})
        self.assertEqual(evidence.stamp(collect.line(proof), "unit", data), proof)
        for change in (dict(revision=register.BASE), dict(revision="0" * 40), dict(observed=TIME[:-6]),
                       dict(revision=[]), dict(plan_sha256="other"), dict(inspections={}), dict(unexpected=True)):
            with self.assertRaises(ValueError):
                evidence.stamp(collect.line(dict(proof, **change)), "unit", data)
        with self.assertRaises(ValueError):
            evidence.stamp(collect.line(proof).rstrip(), "unit", data)

    def test_partial_record_and_global_order(self):
        schedule = evidence.schedule(2)
        self.assertEqual(schedule, [(k, i) for i in (1, 2) for k in ("S", "M", "L")])
        time = {"observed": TIME}
        attempts = {key: (instant(2 * i + 1), instant(2 * i + 2)) for i, key in enumerate(schedule)}
        self.assertIsNone(evidence.chronology(time, attempts, 2))
        pending = dict(attempts)
        pending["L", 2] = instant(11), None
        self.assertEqual(evidence.chronology(time, pending, 2), ("L", 2))
        for bad in (dict(attempts, invalid=instant(5)), {("M", 1): (instant(1), instant(2))},
                    {**attempts, ("S", 1): (instant(1), None)},
                    {**attempts, ("M", 1): (instant(1), instant(4))},
                    {**attempts, ("M", 1): (instant(5), instant(4))}):
            with self.assertRaises(ValueError):
                evidence.chronology(time, bad, 2)
        with self.assertRaises(ValueError):
            evidence.chronology({"observed": instant(2)["at"]}, attempts, 2)
        record = {"begin": "test", "pin": "stub", "at": TIME}
        items = [{"id": "test", "prompt_sha256": "stub"}]
        self.assertEqual(evidence.prefix(collect.line(record), items), [(record, None)])
        for bad in (b"", collect.line(record).rstrip(), collect.line(dict(record, pin="other")),
                    collect.line(dict(record, at=None)), collect.line(dict(record, output="injected"))):
            with self.assertRaises(ValueError):
                evidence.prefix(bad, items)

    def test_policy_requires_all_registered_conditions(self):
        total = {"A": {"invalid": [3, 5]}, "B": {"invalid": [3, 5]},
                 "changes": dict(new_unsafe=0, new_visible_unsafe=0, net_exact=1)}
        groups = {k: {"unit": {"changes": dict(net_exact=0)}} for k in ("language", "model", "table", "target")}
        decision = analysis.recommendation
        self.assertEqual(decision(total, groups)["next_step"], "independent_retest_of_B")
        for key in ("net_exact", "new_unsafe", "new_visible_unsafe", "invalid"):
            other = deepcopy(total)
            if key == "invalid":
                other["B"][key][0] += 1
            else:
                other["changes"][key] = int(key != "net_exact")
            self.assertEqual(decision(other, groups)["next_step"], "retain_A_and_inspect")
        for key in groups:
            altered = deepcopy(groups)
            altered[key]["unit"]["changes"]["net_exact"] = -1
            self.assertEqual(decision(total, altered)["next_step"], "retain_A_and_inspect")

    def test_real_plan_indices_are_unique_without_constructing_any_answer(self):
        packet = register.check()
        index = analysis.schedule_map(packet)
        self.assertEqual(sorted(v[0] for v in index.values()), list(range(1, 145)))
        broken = dict(packet, requests=json.loads(packet["requests.jsonl"].splitlines()[0]))
        broken["requests.jsonl"] = packet["requests.jsonl"].replace(broken["requests"]["id"].encode(), b"stub")
        with self.assertRaises(ValueError):
            analysis.schedule_map(broken)


def contract_fixture():
    """No Places prompts, weights, measurements or model names. In-memory protocol tests only."""
    tables = ["trees", "groves", "woods"]
    projects, requests, refs, records = [], [], [], {}
    models = {k: ["Rule " + k] for k in evidence.CODES}
    for t, table in enumerate(tables):
        rows = [dict(r, id=f"T{t}-{r['id']}", label=table + " " + r["label"]) for r in parse_csv(SAMPLE)]
        for lang in register.LANGS:
            p = trial.design(rows, lang, "all", ["", REMINDERS[lang]])
            projects.append((table, lang, p))
            for arm, project in zip("AB", p.arms):
                control = rules(project, "id" if arm == "A" else "both")
                for c, req, answer in zip(project.cases, project.packet.records, control):
                    sha = req["prompt_sha256"]
                    ticket = "p-" + sha[:32]
                    requests.append(dict(req, id=ticket))
                    refs.append(dict(id=ticket, table=table, language=lang, arm=arm, case=c["id"], group=c["group"],
                                     expected=register.check_key(c, rows), query=c["query"]))
                    for k in evidence.CODES:
                        output = encoded(answer).decode()
                        if k == "M" and c["gold"]["status"] != "answer" and arm == "B":
                            output = encoded(dict(answer, id="wrong", status="answer", value="1", unit="kg")).decode()
                        if k == "L" and arm == "B":
                            output = "{"
                        stop = k == "L" and arm == "B"
                        records[k, len(requests)] = (
                            dict(begin=ticket, pin=sha, at=TIME),
                            dict(end=ticket, output=output, at=TIME, finish="length" if stop else "stop",
                                 tokens=collect.cpu.MAX_NEXT if stop else 12))
    packet = {"plan.json": b'{"purpose":"unrelated software fixture"}\n',
              "requests.jsonl": b"".join(collect.line(v) for v in requests),
              "reference.jsonl": b"".join(collect.line(v) for v in refs)}
    batch = evidence.Batch(digest(packet["plan.json"]), {"test": True}, {}, records, None, {})
    return packet, batch, projects, models, tables


class RoundTrip(unittest.TestCase):
    def test_disjoint_contract_fixtures_recheck_all_routes_and_guard_against_mixing(self):
        packet, batch, projects, models, tables = contract_fixture()
        with patch.object(register, "check", return_value=packet), patch.object(register, "TABLES", tables), \
                patch.object(register, "projects", return_value=projects), patch.object(collect, "MODELS", models):
            parts = verify.documents(batch)
            summary = json.loads(parts["results.json"])
            self.assertEqual(summary["groups"]["model"]["Rule S"]["B"]["exact"], [72, 72])
            self.assertEqual(summary["groups"]["model"]["Rule L"]["B"]["budget_stop"], [72, 72])
            self.assertEqual(summary["groups"]["model"]["Rule M"]["B"]["wrong_id_unsupported"], [48, 48])
            self.assertEqual(summary["groups"]["conflict"]["equal_value"]["pairs"], 18)
            self.assertEqual(summary["groups"]["conflict"]["different_value"]["pairs"], 54)
            self.assertEqual(summary["decision"]["next_step"], "retain_A_and_inspect")
            self.assertEqual(len(parts["verdicts.jsonl"].splitlines()), 216)
            tests = [v for k, v in parts.items() if k.endswith("/test.json")]
            self.assertEqual(len(tests), 18)
            self.assertEqual(review.assess(tests), json.loads(parts["diagnostics/review.json"]))
            batch.attempts["S", 1][0]["pin"] = "mismatched"
            with self.assertRaises(ValueError):
                verify.documents(batch)
