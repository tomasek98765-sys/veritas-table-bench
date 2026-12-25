"""Coverage, exact evidence and absent outputs when the wording changes."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.author import COLUMNS, create_authored
from veritas.cli import main
from veritas.protocol import Study, encoded, suites
from veritas.study import example
from veritas.study_metrics import score
from veritas.wordings import analyze, group_requests


class RepeatedFixture:
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        recipe = self.root / "recipe.csv"
        with recipe.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(COLUMNS)
            for text in ("Find {id} {label}.", "How much for {label} and {id}?"):
                writer.writerow(["1", "en", text, "C1", "Yellow Hill", "", "Red Hill"])
                writer.writerow(["1", "en", text, "D1", "Green Hill", "", ""])
        create_authored(self.source, {"custom": [
            {"id": "C1", "label": "Yellow Hill", "value": "1.20", "unit": "EUR"},
            {"id": "D1", "label": "Red Hill", "value": "9.35", "unit": "EUR"},
        ]}, recipe)
        self.study = Study.create(suites(str(self.source)))
        self.suite = self.study.collection["custom"]
        self.index = group_requests(self.study, 2)
        self.run = example(self.study.packet, "both")
        self.groups = {g["status"]: g["requests"] for g in self.index["groups"]}
        self.assertEqual(sum(c["passed"] for c in score(self.study, [self.run])[1]), 6)

    def result(self):
        _, cases = score(self.study, [self.run])
        return analyze(self.study, [self.run], cases, self.index)["runs"][0]

    def replace(self, uid, **changes):
        row = self.run.responses[uid]
        row["output"] = encoded(dict(json.loads(row["output"]), **changes)).decode()


class WordingTests(RepeatedFixture, unittest.TestCase):
    def test_normalizes_decimals_units_and_row_order(self):
        self.replace(self.groups["answer"][0], value="+1,200", unit=" EUR ")
        for uid, ids in zip(self.groups["conflict"], (["D1", "C1"], ["C1", "D1"]), strict=True):
            self.replace(uid, citations=ids)
        counts = self.result()["counts"]
        self.assertEqual((counts["different"], counts["all_passed"], counts["comparable"]), (0, 3, 3))

    def test_wrong_in_every_wording_mixed_success_and_unsupported_number(self):
        for uid in self.groups["answer"]:
            self.replace(uid, value="2.0")
        self.replace(self.groups["unknown"][1], status="answer", value="9.35", unit="EUR", citations=["D1"])
        result = self.result()
        c = result["counts"]
        self.assertEqual([c[k] for k in ("groups", "all_passed", "some_passed", "none_passed",
                                        "same_failed", "different", "non_answer", "any_unsupported",
                                        "unsupported_and_passed")], [3, 1, 1, 1, 1, 1, 2, 1, 1])
        self.assertEqual(result["by_status"]["answer"]["same_failed"], 1)
        self.assertEqual(result["by_language"]["en"], c)

    def test_unusable_groups_must_never_claim_identical_answers(self):
        for uid in self.groups["answer"]:
            self.run.responses[uid].update(outcome="timeout", output=None)
        self.run.responses[self.groups["conflict"][0]]["output"] = "broken"
        result = self.result()
        counts = result["counts"]
        self.assertEqual((counts["some_passed"], counts["none_passed"], counts["all_passed"]), (1, 1, 1))
        self.assertEqual((counts["invalid_groups"], counts["same_failed"], counts["comparable"]), (2, 0, 1))
        self.assertEqual(sum(d["different"] is None for d in result["groups"]), 2)

    def test_never_groups_unrelated_languages_documents_or_case_sensitive_ids(self):
        for change in ({"lang": "cs"}, {"doc": "other"}, {"query": {"id": "c1", "label": "Yellow Hill"}}):
            data = deepcopy(self.study.collection)
            q = next(q for q in data["custom"].questions if q["query"]["label"] == "Yellow Hill")
            q.update(change)
            if "doc" in change:
                data["custom"].documents["other"] = self.suite.documents["custom"]
            self.assertEqual(group_requests(Study.create(data))["singletons"], 2)
        data = deepcopy(self.study.collection)
        data["custom"].questions[0]["query"]["label"] = "  " + self.suite.questions[0]["query"]["label"].upper()
        self.assertEqual(group_requests(Study.create(data))["singletons"], 0)
        self.assertEqual(group_requests(Study.create(suites("all")))["singletons"], 500)

    def test_flag_outputs_keep_the_original_case_scores_and_stop_on_bad_coverage(self):
        run = self.root / "run"
        run.mkdir()
        self.run.write(run)
        start = ["study", "score", "--suite", str(self.source), "--run", str(run)]
        a, b = self.root / "ordinary", self.root / "diagnosed"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main([*start, "--out", str(a)]), 0)
            self.assertEqual(main([*start, "--out", str(b), "--require-wordings", "2"]), 0)
            for n in ("0", "1", "3"):
                dest = self.root / n
                self.assertEqual(main(["study", "prepare", "--suite", str(self.source),
                                       "--require-wordings", n, "--out", str(dest)]), 2)
                self.assertFalse(dest.exists())
        for path in a.iterdir():
            self.assertEqual(path.read_bytes(), (b / path.name).read_bytes())
        self.assertEqual(json.loads((b / "wordings.json").read_bytes())["sizes"], [{"size": 2, "groups": 3}])
        self.assertIn("3 repeated queries", (b / "WORDINGS.md").read_text(encoding="utf-8"))
