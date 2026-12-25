"""Coverage for contributed results, including errors that never occur in the local archive."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import names_review, review_run
from veritas.protocol import digest, encoded
from veritas.study import example
from veritas.study_metrics import score
from veritas.submission import Submission

ROOT = review_run.EXPERIMENTS / "names"


class NamesReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study, _ = review_run.companion_inputs("names-240")
        cls.measured = json.loads((ROOT / "results.json").read_bytes())["results"]

    def test_external_reviewer_reproduces_four_full_sets_of_matched_decisions(self):
        for name, saved in self.measured.items():
            run = Submission.load(self.study.packet, ROOT / "original" / name)
            _, cases = score(self.study, [run])
            result, pairs = names_review.analyze(self.study, run, cases)
            self.assertEqual(len(pairs), 100)
            ids = {c["request"] for c in cases}
            self.assertTrue(all(p[k]["request"] in ids for p in pairs for k in ("first", "second")))
            for k in ("primary", "primary_groups", "extended_to_pooled", "complete_to_resolved"):
                self.assertEqual(saved[k], result[k])
            for output, reference in (("by_language", "by_language"), ("by_name", "by_name"), ("by_context", "contexts")):
                for group, values in result[output].items():
                    expected = saved[reference][group]
                    for field, value in values.items():
                        key = "unsupported" if field == "unsupported_number" else field
                        self.assertEqual(value, expected[key])

    def test_changed_magnitude_unit_citations_and_failed_attempts(self):
        run = example(self.study.packet, "id")
        _, cases = score(self.study, [run])
        _, pairs = names_review.analyze(self.study, run, cases)
        primary = [p for p in pairs if "persisted" in p]
        self.assertEqual(len(primary), 20)
        def record(i):
            return run.responses[primary[i]["second"]["request"]]

        for i, change in enumerate(({"value": "23456"}, {"unit": "hours"}, {"citations": ["unrelated"]},
                                    {"citations": ["twice", "twice"]}, {"citations": []})):
            row = record(i)
            row["output"] = encoded(dict(json.loads(row["output"]), **change)).decode()
        # Equivalent spelling of a number matches the official decimal and unit contract.
        row = record(5)
        spec = json.loads(row["output"])
        row["output"] = encoded(dict(spec, value="+" + spec["value"] + ",00", unit=" people ")).decode()
        record(6).update(outcome="timeout", output=None)
        record(7).update(output="<private operator notes>")
        record(8).update(output=encoded(dict(id=record(8)["id"], status="abstain", value=None,
                                             unit=None, citations=[])).decode())
        run.responses[primary[9]["first"]["request"]].update(outcome="refusal", output=None)
        run = Submission.create(self.study.packet, run.system, list(run.responses.values()))
        with TemporaryDirectory() as work:
            folder, out = Path(work) / "run", Path(work) / "review"
            folder.mkdir()
            run.write(folder)
            receipt = review_run.review("names-240", folder, out)
            self.assertEqual(receipt["names"], dict(n=20, local_exact=19, persisted=11, exact_unknown=0, unsupported=16))
            self.assertEqual(receipt["invalid"], 4)
            self.assertEqual(receipt["abstained"], 1)
            self.assertEqual(receipt["matches"], [])
            for filename in names_review.FILES:
                raw = (out / filename).read_bytes()
                self.assertNotIn(b"private operator notes", raw)
                self.assertNotIn(b'"value":"23456"', raw)
                self.assertEqual(digest(raw), receipt["files"][filename])
            rows = [json.loads(s) for s in (out / "name-pairs.jsonl").read_bytes().splitlines()]
            self.assertEqual([p["persisted"] for p in rows if "persisted" in p][:10],
                             [False] * 5 + [True] + [False] * 4)

    def test_missing_duplicate_or_mixed_run_fails_closed(self):
        run = example(self.study.packet, "both")
        _, cases = score(self.study, [run])
        for malformed in (cases[1:], cases + [cases[0]], [dict(cases[0], run=2), *cases[1:]],
                          [dict(cases[0], failure="timeout"), *cases[1:]]):
            with self.assertRaises(ValueError):
                names_review.analyze(self.study, run, malformed)
        other, _ = review_run.companion_inputs("beroun-576")
        with self.assertRaisesRegex(ValueError, "must match Names-240"):
            names_review.analyze(other, run, cases)
