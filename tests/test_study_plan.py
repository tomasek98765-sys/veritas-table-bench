"""A plan pins the data, readers, order and declared settings before an actual run."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.test_wordings import RepeatedFixture
from veritas import study_plan
from veritas.cli import main
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example_system
from veritas.submission import validate_system

ROOT = Path(__file__).resolve().parents[1]


class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.packet = self.root / "packet"
        self.plan = self.root / "record" / "plan.json"
        self.run_args = ["--suite", "challenge", "--packet", self.packet]
        self.cli("prepare", "--suite", "challenge", "--out", self.packet)

    def cli(self, *args, status=0):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            result = main(["study", *map(str, args)])
        self.assertEqual(result, status, output.getvalue())
        if status == 2 and "--out" in args:
            self.assertFalse(Path(args[args.index("--out") + 1]).exists())
        return output.getvalue()

    def record(self):
        self.cli("plan", *self.run_args, "--example", "id", "--example", "both", "--out", self.plan.parent)
        return digest(self.plan.read_bytes())

    def examples(self):
        folders = [self.root / "id", self.root / "both"]
        for path in folders:
            self.cli("example", "--packet", self.packet, "--method", path.name, "--out", path)
        return folders

    def test_record_then_collect_and_check_with_separately_retained_digest(self):
        pin = self.record()
        fixed = [*self.run_args, "--plan", self.plan, "--plan-sha256", pin]
        self.assertIn(pin, self.cli("check", *fixed))
        self.assertEqual(set(p.name for p in self.plan.parent.iterdir()), {"PLAN.md", "plan.json"})
        self.assertIn(pin, self.plan.with_name("PLAN.md").read_text(encoding="utf-8"))
        plan = json.loads(self.plan.read_bytes())
        self.assertEqual(plan["questions"], 20)
        self.assertEqual([s["parameters"]["method"] for s in plan["systems"]], ["id", "both"])
        self.assertTrue(all("date" not in s for s in plan["systems"]))
        self.assertNotIn(str(self.root), self.plan.read_text(encoding="utf-8"))
        a, b = self.examples()
        inputs = ["--run", a, "--run", b]
        self.cli("check", *fixed, *inputs)
        out = self.root / "score"
        self.cli("score", *fixed, *inputs, "--out", out, "--changes")
        report = json.loads((out / "study.json").read_bytes())
        self.assertTrue(report["plan"]["expected_digest_supplied"])
        self.assertEqual(report["plan"]["sha256"], pin)
        self.assertIn(pin, (out / "SUMMARY.md").read_text(encoding="utf-8"))
        other = self.root / "plain"
        self.cli("score", *self.run_args, *inputs, "--out", other)
        self.assertEqual((out / "cases.jsonl").read_bytes(), (other / "cases.jsonl").read_bytes())
        report.pop("plan")
        self.assertEqual(report, json.loads((other / "study.json").read_bytes()))

    def test_wrong_order_missing_run_wrong_digest_and_changed_plan_leave_no_scores(self):
        pin = self.record()
        a, b = self.examples()
        fixed = [*self.run_args, "--plan", self.plan]
        for args in (["--run", b, "--run", a], ["--run", b],
                     ["--run", a, "--run", b, "--plan-sha256", "f" * 64]):
            self.cli("score", *fixed, *args, "--out", self.root / "bad", status=2)
        self.cli("check", *self.run_args, "--plan-sha256", pin, status=2)
        value = json.loads(self.plan.read_bytes())
        for key, changed in (("baseline", 2), ("primary", "pass_if_value_exists"), ("questions", 19),
                             ("references_sha256", "0" * 64), ("version", "0.0.0"), ("extra", "unsafe")):
            self.plan.write_bytes(encoded(dict(value, **{key: changed})) + b"\n")
            self.cli("check", *fixed, status=2)
        self.plan.write_bytes(encoded(value) + b"\n\n")
        self.cli("check", *fixed, status=2)

    def test_current_date_belongs_only_to_the_submission_and_unpinned_runs_are_labelled(self):
        system = example_system("both")
        system.pop("date")
        with self.assertRaises(ValueError):
            validate_system(system)
        file = self.root / "reader.json"
        file.write_bytes(encoded(system))
        self.cli("plan", *self.run_args, "--system", file, "--out", self.plan.parent)
        original = self.plan.read_bytes()
        file.write_bytes(encoded(dict(system, date="2025-11-23")))
        second = self.root / "again"
        self.cli("plan", *self.run_args, "--system", file, "--out", second)
        self.assertEqual((second / "plan.json").read_bytes(), original)
        _, run = self.examples()
        out = self.root / "verified"
        self.cli("score", *self.run_args, "--plan", self.plan, "--run", run, "--out", out)
        report = json.loads((out / "study.json").read_bytes())
        self.assertFalse(report["plan"]["expected_digest_supplied"])
        self.assertIn("No previously recorded digest", (out / "SUMMARY.md").read_text(encoding="utf-8"))
        self.assertTrue(report["runs"][0]["manifest"]["system"]["date"])

    def test_changes_to_run_metadata_cannot_use_the_original_plan(self):
        pin = self.record()
        a, b = self.examples()
        meta = json.loads((b / "run.json").read_bytes())
        for name, changed in (("revision", "future"), ("provider", "Other"), ("model", "Other"),
                              ("parameters", {"method": "id"}), ("exposure", "trained")):
            amended = dict(meta, system=dict(meta["system"], **{name: changed}))
            (b / "run.json").write_bytes(encoded(amended) + b"\n")
            message = self.cli("check", *self.run_args, "--plan", self.plan, "--plan-sha256", pin,
                               "--run", a, "--run", b, status=2)
            self.assertIn("run 2 differs", message)

    def test_preflight_rejects_unknowns_duplicates_or_a_private_parameter(self):
        out = self.root / "declined"
        file = self.root / "system.json"
        system = example_system("id")
        for change in (dict(revision=None), dict(parameters={"temperature": None}),
                       dict(exposure="unknown"), dict(parameters={"api_key": "example"}),
                       dict(exposure="unseen"), dict(conditions={"attempts": 2})):
            file.write_bytes(encoded(dict(system, **change)))
            self.cli("plan", *self.run_args, "--system", file, "--out", out, status=2)
        self.cli("plan", *self.run_args, "--example", "id", "--example", "id", "--out", out, status=2)
        self.cli("plan", *self.run_args, "--example", "id", "--out", self.packet / "plan", status=2)

    def test_generators_with_different_settings_are_rejected_before_inference(self):
        task = Study.create(suites("challenge"))
        settings = {"temperature": 0, "seed": 3, "top_p": 1, "max_output_tokens": 100,
                    "reasoning_effort": "not-applicable"}
        a = dict(example_system("id"), kind="generative", model="fixture A", parameters=settings)
        b = dict(a, model="fixture B", parameters=dict(settings, temperature=1))
        with self.assertRaisesRegex(ValueError, "different generation parameters"):
            study_plan.create(task, [a, b], [], None)


class SeparationTests(RepeatedFixture, unittest.TestCase):
    def test_identical_prompts_cannot_hide_a_changed_answer_or_selector(self):
        folder = self.root / "approved"
        folder.mkdir()
        pin = study_plan.write(folder, study_plan.create(self.study, [self.run.system], [], None))
        for field in ("selector", "answer"):
            with self.subTest(field=field):
                data = deepcopy(self.study.collection)
                if field == "selector":
                    data["custom"].questions[0]["query"]["label"] += " altered"
                else:
                    answer = next(g for g in data["custom"].gold if g["status"] == "answer")
                    answer["value"] = "5.00"
                changed = Study.create(data)
                self.assertEqual(self.study.packet.sha256, changed.packet.sha256)
                self.assertNotEqual(self.study.references_sha256, changed.references_sha256)
                with self.assertRaisesRegex(ValueError, "plan differs"):
                    study_plan.verify(folder / "plan.json", pin, changed, [], None, [self.run])

    def test_declared_coverage_is_checked_when_creating_a_plan(self):
        with self.assertRaisesRegex(ValueError, "expected exactly 3 wordings"):
            study_plan.create(self.study, [self.run.system], [], 3)

    def test_new_study_checks_public_data_and_requires_the_same_coverage(self):
        self.run.system["exposure"] = "unseen"
        plan = study_plan.create(self.study, [self.run.system], [], 2)
        self.assertEqual(plan["checked_development_sha256"], [Study.create(suites("all")).references_sha256])
        self.assertEqual(plan["checked_depots_index_sha256"], study_plan.DEPOTS_INDEX)
        folder = self.root / "plan"
        folder.mkdir()
        pin = study_plan.write(folder, plan)
        args = (folder / "plan.json", pin, self.study)
        receipt, _ = study_plan.verify(*args, [], 2, [self.run])
        self.assertTrue(receipt["expected_digest_supplied"])
        with self.assertRaisesRegex(ValueError, "required wordings"):
            study_plan.verify(*args, [], None, [self.run])
        with self.assertRaisesRegex(ValueError, "development checks"):
            study_plan.verify(*args, ["0" * 64], 2, [self.run])

    def test_known_index_covers_absent_terms_and_exact_rows_even_in_a_new_table(self):
        source = ROOT / "examples/study/evidence"
        with (source / "tables.csv").open(encoding="utf8", newline="") as table:
            rows = {(r["id"], r["label"]) for r in csv.DictReader(table)}
        with (source / "queries.csv").open(encoding="utf8", newline="") as file:
            queries = {(r["requested_id"], r["requested_label"]) for r in csv.DictReader(file)}
        path = ROOT / "veritas/depots-index.csv"
        self.assertEqual(study_plan.DEPOTS_INDEX, digest(path.read_bytes()))
        with path.open(encoding="utf8", newline="") as file:
            index = {(r["id"], r["label"]) for r in csv.DictReader(file)}
        self.assertEqual(index, rows | queries)
        self.assertEqual(len(index), 432)
        unseen = dict(self.run.system, exposure="unseen")
        for code, name in (min(rows), min(queries - rows)):
            data = deepcopy(self.study.collection)
            data["custom"].documents["custom"][0].update(id=code, label=name.upper().replace(" ", "   "))
            with self.assertRaisesRegex(ValueError, "Depots row or query"):
                study_plan.create(Study.create(data), [unseen], [], None)
        with patch.object(study_plan, "DEPOTS_INDEX", "0" * 64):
            with self.assertRaisesRegex(ValueError, "different archived"):
                study_plan.create(self.study, [unseen], [], None)
