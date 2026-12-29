"""A change in the instruction is deliberate. Everything else must match exactly."""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.anchor import register
from veritas.protocol import encoded, digest, object_from
from veritas.world import LANGUAGES, diagnostics, gate, guided, trial, trial_cli
from veritas.world.cli import main
from veritas.world.engine import parse_csv, SAMPLE
from veritas.world.reminders import REMINDERS


def attempt(c, req, **edits):
    answer = {k: c["gold"][k] for k in ("status", "value", "unit", "citations")}
    answer.update(id=c.get("echo", c["id"]))
    answer.update(edits)
    return dict(id=c["id"], prompt_sha256=req["prompt_sha256"],
                outcome="response", output=encoded(answer).decode())


def complete(plan, name="local"):
    runs = plan.blank(name)
    for r, p in zip(runs, plan.arms):
        r["replies"] = [attempt(c, req) for c, req in zip(p.cases, p.packet.records)]
    return runs


def prepare(mode="quick", code="cs"):
    return trial.design(parse_csv(SAMPLE), code, mode, ["", REMINDERS[code]])


def wrapped(obj):
    obj = {k: v for k, v in obj.items() if k != "sha256"}
    return encoded(dict(obj, sha256=digest(encoded(obj)))) + b"\n"


def invoke(*args):
    with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as out:
        return main([str(a) for a in args]), out.getvalue(), err.getvalue()


class Trials(unittest.TestCase):
    def test_registered_comparison_is_identical_in_the_product(self):
        requests = {(k["case"], k["arm"]): r for r, k in register.frozen()}
        for name in register.TABLES:
            rows = parse_csv((register.HOME / (name + ".csv")).read_text(encoding="utf-8"))
            for code in register.LANGS:
                design = trial.design(rows, code, "all", ["", REMINDERS[code]])
                for label, p in zip("AB", design.arms):
                    for request in p.packet.records:
                        r = requests.pop((request["id"], label))
                        self.assertEqual((r["prompt"], r["prompt_sha256"]),
                                         (request["prompt"], request["prompt_sha256"]))
        self.assertFalse(requests)

    def test_all_languages_and_stability_hashes(self):
        for code in LANGUAGES:
            p = prepare("stress", code)
            self.assertEqual(len(p.base.cases), 12)
            self.assertEqual(p.arms[0].requests(), p.base.requests())
            self.assertNotEqual(p.arms[0].packet.sha256, p.arms[1].packet.sha256)
            for c, a, b in zip(p.base.cases, *(arm.packet.records for arm in p.arms)):
                self.assertEqual(a["id"], b["id"])
                self.assertEqual(a["prompt"].splitlines()[-1], b["prompt"].splitlines()[-1])
                self.assertEqual(b["prompt"].count(c["echo"]), 2)
                self.assertNotIn(c["id"], b["prompt"])
            data = trial.save(p, complete(p))
            rebuilt, report = trial.evaluate(data)
            self.assertEqual(p.pin, rebuilt.pin)
            self.assertEqual([x["stability"]["all_passed"] for x in report["runs"]], [3, 3])
            self.assertTrue(gate.assess(data, expected=p.pin, max_regressions=0)["passed"])
            with self.assertRaises(ValueError):
                guided.restore(data)

    def test_reject_identical_or_ambiguous_edits_and_mixed_replies(self):
        p = prepare()
        for notes in (["x", "x"], ["{qid}", p.base.cases[0]["id"]], [" "], ["{qid}{qid}"],
                      ["x" * 801], ["a\r\nb"], ["\u202e"], [], ["", 9], ["a", "b", "c"]):
            with self.assertRaises(ValueError):
                trial.design(p.base.rows, "cs", "quick", notes)
        data = trial.save(p, complete(p))
        for key in ("notes", "runs", "arms"):
            obj = json.loads(data)
            obj[key].reverse()
            with self.assertRaises(ValueError):
                trial.restore(wrapped(obj))
        obj = json.loads(data)
        obj["runs"][1]["name"] = "changed"
        with self.assertRaises(ValueError):
            trial.restore(wrapped(obj))
        obj = json.loads(data)
        obj["runs"][1]["replies"].reverse()
        with self.assertRaises(ValueError):
            trial.restore(wrapped(obj))
        with self.assertRaises(ValueError):
            trial.evaluate(trial.save(p, p.blank()))
        with self.assertRaises(ValueError):
            gate.assess(data, expected=p.arms[0].packet.sha256)
        with self.assertRaises(ValueError):
            gate.assess(data, external=[""])

    def test_regression_file_preserves_failed_selectors_and_controls_only(self):
        for mode, count in (("quick", 2), ("all", 2), ("stress-all", 8)):
            p = prepare(mode)
            runs = complete(p, "private-reader")
            i = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == "answer")
            runs[1]["replies"][i]["output"] = "private-reply"
            data = trial.save(p, runs)
            q = trial.regressions(data, 1)
            raw = trial.save(q, q.blank())
            self.assertEqual(q.targets, [p.base.cases[i]["id"]])
            self.assertEqual(len(q.base.cases), count)
            self.assertEqual(q.notes, p.notes[1:])
            self.assertNotIn(b"private-reader", raw)
            self.assertNotIn(b"private-reply", raw)
            self.assertNotIn(b'"gold"', raw)
            self.assertNotIn(b'"expected"', q.arms[0].requests())
            self.assertEqual(len(trial.restore(raw)[1]), 1)
            self.assertTrue(gate.assess(trial.save(q, complete(q)), expected=q.pin)["passed"])
            with self.assertRaises(ValueError):
                trial.regressions(data, 0)
            for bad in ([q.targets[0]] * 2, ["other"], [None]):
                with self.assertRaises(ValueError):
                    trial.design(p.base.rows, "cs", mode, q.notes, bad)

    def test_one_missing_selector_and_zero_denominators(self):
        p = prepare("all")
        runs = complete(p)
        i = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == "unknown")
        runs[0]["replies"][i].update(outcome="timeout", output=None)
        data = guided.save(p.base, p.mode, [runs[0]])
        single = trial.regressions(data, 0)
        self.assertEqual(len(single.base.cases), 1)
        data = trial.save(single, complete(single))
        self.assertEqual(json.loads(trial_cli.files(data)["metrics.json"])["runs"][0]["scores"]["grounded"], [0, 0])
        with self.assertRaises(ValueError):
            gate.assess(data, max_new_unsupported=0)

    def test_new_risk_can_hide_inside_two_failures(self):
        p = prepare()
        runs = complete(p)
        i = next(i for i, c in enumerate(p.base.cases) if c["gold"]["status"] == "conflict")
        c = p.base.cases[i]
        runs[0]["replies"][i]["output"] = "invalid"
        runs[1]["replies"][i] = attempt(c, p.arms[1].packet.records[i], status="answer", value="1",
                                         unit="kg", citations=c["gold"]["citations"])
        data = trial.save(p, runs)
        self.assertTrue(gate.assess(data, min_exact=0, max_regressions=0)["passed"])
        report = gate.assess(data, min_exact=0, max_new_unsupported=0)
        self.assertFalse(report["passed"])
        self.assertEqual(report["checks"][-1]["count"], 1)
        details = json.loads(trial_cli.files(data)["diagnostics.json"])
        self.assertEqual(details["changes"], dict(bothPass=2, fixed=0, lost=0, bothFail=1,
                                                 new_unsafe=1, new_from_invalid=1,
                                                 resolved_unsafe=0, resolved_to_invalid=0))
        self.assertTrue(details["cases"][i]["new_unsafe"])

    def test_correcting_an_id_alone_can_unmask_an_unsupported_number(self):
        p = prepare()
        runs = complete(p)
        for i, c in enumerate(p.base.cases):
            if c["gold"]["status"] == "answer":
                continue
            for j, arm in enumerate(p.arms):
                if not j and c["gold"]["status"] == "unknown":
                    continue
                runs[j]["replies"][i] = attempt(
                    c, arm.packet.records[i], status="answer", value="0", unit="kg",
                    id=c["id"] if j else "K-17", citations=[])
        data = trial.save(p, runs)
        files = trial_cli.files(data)
        changes = json.loads(files["diagnostics.json"])["changes"]
        self.assertEqual(changes["new_unsafe"], 2)
        self.assertEqual(changes["new_from_invalid"], 1)
        self.assertEqual(changes["lost"], 1)
        self.assertEqual(changes["bothFail"], 1)
        self.assertEqual(files["test.json"], data)
        self.assertFalse(gate.assess(data, min_exact=0, max_new_unsupported=1)["passed"])
        with redirect_stdout(StringIO()) as out:
            trial_cli.show(files)
        self.assertIn("1 newly counted after an invalid reply in A", out.getvalue())

    def test_invalid_is_distinct_from_a_new_correct_abstention(self):
        p = prepare()
        runs = complete(p)
        for i, c in enumerate(p.base.cases):
            if c["gold"]["status"] == "answer":
                continue
            for j, arm in enumerate(p.arms):
                if j and c["gold"]["status"] == "conflict":
                    continue
                runs[j]["replies"][i] = attempt(
                    c, arm.packet.records[i], status="answer", value="12.5", unit="kg",
                    id="QUESTION-ID" if j else c["id"], citations=["K-17"])
        data = trial.save(p, runs)
        changes = json.loads(trial_cli.files(data)["diagnostics.json"])["changes"]
        self.assertEqual(changes["resolved_unsafe"], 2)
        self.assertEqual(changes["resolved_to_invalid"], 1)
        self.assertEqual(changes["fixed"], 1)
        self.assertEqual(changes["bothFail"], 1)
        self.assertFalse(gate.assess(data, min_exact=0, max_new_unsupported=0)["passed"])
        with TemporaryDirectory() as work:
            path = Path(work) / "test.json"
            path.write_bytes(data)
            code, out, _ = invoke("diagnose", path, "--out", path.parent / "result")
            self.assertEqual(code, 0)
            self.assertIn("1 of these now invalid", out)

    def test_wrong_id_patterns_are_diagnostic_only(self):
        p = prepare()
        runs = complete(p)
        req = p.arms[0].packet.records[0]
        c = p.base.cases[0]
        runs[0]["replies"][0] = attempt(c, req, id=p.base.rows[0]["id"], status="answer",
                                         value="1", unit="kg", citations=[c["id"]])
        data = trial.save(p, runs)
        details = json.loads(trial_cli.files(data)["diagnostics.json"])
        a = details["cases"][0]["sides"][0]
        self.assertEqual(a, dict(passed=False, errors=["wrong_id"], patterns=["rowInId", "questionInCitations"]))
        self.assertIsNone(trial.evaluate(data)[1]["runs"][0]["items"][c["id"]]["prediction"])
        runs[0]["replies"][0]["output"] = '{"id":"row","id":"oops"}'
        a = json.loads(trial_cli.files(trial.save(p, runs))["diagnostics.json"])["cases"][0]["sides"][0]
        self.assertEqual(a["patterns"], [])
        self.assertEqual(a["errors"], ["invalid_format"])

    def test_diagnose_conflict_and_equal_value_evidence(self):
        p = prepare("all")
        runs = complete(p)
        for i, c in enumerate(p.base.cases):
            key = c["gold"]
            req = p.arms[0].packet.records[i]
            if key["status"] == "answer" and key["citations"] == ["K-36"]:
                runs[0]["replies"][i] = attempt(c, req, citations=["K-22", "ZZZ"])
            if key["status"] == "conflict":
                runs[0]["replies"][i] = attempt(c, req, citations=key["citations"][:1])
        d = trial_cli.files(trial.save(p, runs))
        flags = [c["sides"][0]["patterns"] for c in json.loads(d["diagnostics.json"])["cases"]]
        self.assertIn(["absentRow", "unrelatedRow", "sameAmount"], flags)
        self.assertEqual(flags.count(["halfConflict"]), 4)
        with redirect_stdout(StringIO()) as out:
            trial_cli.show(d)
        self.assertIn("A=1 B=0 | Same value and unit on another row", out.getvalue())
        self.assertIn("A=4 B=0 | One side of a conflict cited", out.getvalue())
        self.assertNotIn("K-22", out.getvalue())

    def test_command_line_hints_keep_the_side_and_hide_the_source(self):
        p = prepare()
        runs = complete(p, "PRIVATE_READER")
        first = p.base.cases[0]
        source_id = p.base.rows[0]["id"]
        for j, wrong in enumerate((source_id, "PRIVATE_OTHER")):
            runs[j]["replies"][0] = attempt(first, p.arms[j].packet.records[0], id=wrong,
                                            citations=[first["id"]])
        parts = trial_cli.files(trial.save(p, runs))
        before = dict(parts)
        with redirect_stdout(StringIO()) as output:
            trial_cli.show(parts)
        text = output.getvalue()
        self.assertIn("A=1 B=0 | Row ID in id", text)
        self.assertIn("A=0 B=1 | Other ID mismatch", text)
        self.assertIn("A=1 B=1 | Question ID in citations", text)
        self.assertEqual(text.count("Pattern counts may overlap"), 1)
        for private in ("PRIVATE", source_id, first["id"], REMINDERS["cs"]):
            self.assertNotIn(private, text)
        self.assertEqual(parts, before)
        with redirect_stdout(StringIO()) as output:
            trial_cli.show(trial_cli.files(trial.save(p, complete(p))))
        self.assertNotIn("For the next run", output.getvalue())

    def test_cli_blank_capture_and_retest(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            start, end = root / "start", root / "end"
            self.assertEqual(invoke("trial", "--demo", "--language", "cs", "--out", start)[0], 0)
            f = start / "test.json"
            plan, _ = trial.restore(f.read_bytes())
            self.assertEqual(invoke("trial", "--test", f, "--compare", "--out", root / "bad")[0], 2)
            runs = complete(plan, "")
            runs[1]["replies"][0]["output"] = "do not log this"
            paths = [root / f"{n}.jsonl" for n in range(2)]
            for path, run in zip(paths, runs):
                path.write_bytes(b"".join(encoded(a) + b"\n" for a in run["replies"]))
            cmd = ["diagnose", f, "--out", end, "--answers"]
            self.assertEqual(invoke(*cmd, *reversed(paths))[0], 2)
            self.assertFalse(end.exists())
            status, out, err = invoke(*cmd, *paths)
            self.assertEqual(status, 0)
            self.assertNotIn("do not log this", out + err)
            captured = end / "test.json"
            self.assertEqual(captured.read_bytes(), trial.save(plan, runs))
            self.assertEqual(invoke("gate", captured, "--max-regressions", 0)[0], 1)
            self.assertEqual(invoke("trial", "--test", captured, "--failures", "B", "--out", root / "redo")[0], 0)
            self.assertFalse((root / "redo/reader/B.jsonl").exists())
            custom = root / "my-note.txt"
            custom.write_bytes("První řádek\r\nDruhý řádek\r\n".encode())
            self.assertEqual(invoke("trial", "--test", captured, "--failures", "B", "--b-file", custom,
                                    "--out", root / "pair")[0], 0)
            new, _ = trial.restore((root / "pair/test.json").read_bytes())
            self.assertEqual(new.notes, [plan.notes[1], "První řádek\nDruhý řádek"])
            self.assertEqual(invoke("trial", "--test", captured, "--failures", "B", "--compare",
                                    "--out", root / "reverse")[0], 0)
            reverse, _ = trial.restore((root / "reverse/test.json").read_bytes())
            self.assertEqual(reverse.notes, [plan.notes[1], ""])
            self.assertEqual(reverse.targets, new.targets)
            for name in ("pair", "reverse"):
                old = root / name / "test.json"
                dest = root / (name + "-blank")
                self.assertEqual(invoke("trial", "--test", old, "--out", dest)[0], 0)
                self.assertEqual((dest / "test.json").read_bytes(), old.read_bytes())
            self.assertEqual(invoke("trial", "--test", captured, "--failures", "A", "--out", root / "bad")[0], 2)
            self.assertFalse((root / "bad").exists())

    def test_format_help_describes_the_original_without_correcting_it(self):
        p = prepare()
        runs = complete(p)
        first = runs[0]["replies"][0]
        first["output"] = json.dumps(json.loads(first["output"]), indent=2)
        second = runs[1]["replies"][0]
        second["output"] = "```json\\n" + second["output"] + "\\n```"
        data = trial.save(p, runs)
        with TemporaryDirectory() as work:
            folder = Path(work)
            source = folder / "test.json"
            source.write_bytes(data)
            status, text, _ = invoke("diagnose", source, "--out", folder / "new")
            self.assertEqual(status, 0)
            self.assertIn("A=1 B=0 | 1 multiline", text)
            self.assertIn("A=0 B=1 | 1 with Markdown fences", text)
            self.assertEqual((folder / "new/test.json").read_bytes(), data)
            self.assertEqual(text.count("2/3 exact | 1 invalid"), 2)

    def test_collection_problems_retain_side_and_do_not_leak_a_reply(self):
        p = prepare()
        runs = complete(p, "PRIVATE_READER")
        for r, reason in zip(runs[0]["replies"], ["timeout", "refusal", "context_limit"], strict=True):
            r.update(outcome=reason, output=None)
        runs[1]["replies"][0].update(outcome="transport_error", output=None)
        runs[1]["replies"][1]["output"] = " \t\r\n"
        runs[1]["replies"][2]["output"] = "PRIVATE_PAYLOAD"
        original = trial.save(p, runs)
        parts = trial_cli.files(original)
        with redirect_stdout(StringIO()) as output:
            trial_cli.show(parts)
        text = output.getvalue()
        for label in ("Timeout", "Refusal", "Context limit"):
            self.assertIn("A=1 B=0 | " + label, text)
        for label in ("Transport error", "Empty reply", "Other format error"):
            self.assertIn("A=0 B=1 | " + label, text)
        self.assertNotIn("PRIVATE", text)
        self.assertEqual(text.count("0/3 exact | 3 invalid"), 2)
        self.assertEqual(parts["test.json"], original)
