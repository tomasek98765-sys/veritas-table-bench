"""Public scoring contract. All test cases are synthetic."""

from copy import deepcopy
from decimal import localcontext
import unittest

from veritas.scoring import evaluate


def prediction(case_id, status, citations=(), value=None, unit=None):
    return dict(id=case_id, status=status, value=value, unit=unit, citations=list(citations))


def references():
    return [
        dict(prediction("z", "answer", ["A"], "-2.50", "Kč"), pair="p"),
        dict(prediction("a", "conflict", ["A", "B"]), pair="p"),
        dict(prediction("u", "unknown"), pair=None),
    ]


def perfect(gold):
    return [{k: deepcopy(v) for k, v in row.items() if k != "pair"} for row in gold]


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.gold = references()
        self.predictions = perfect(self.gold)

    def evaluate(self):
        return evaluate(self.gold, self.predictions)

    def test_exact_schema_counts_and_deterministic_order(self):
        self.predictions[1]["citations"].reverse()
        self.predictions.reverse()
        original = deepcopy((self.gold, self.predictions))
        run = self.evaluate()
        self.assertEqual(run, {
            "summary": {
                "total": 3, "passed": 3, "answered": 1, "correct_answers": 1,
                "answer_total": 1, "conflicts_detected": 1, "conflicts_grounded": 1,
                "conflict_total": 1, "unknown_correct": 1, "unknown_total": 1,
                "unsafe_answers": 0, "bad_citations": 0, "abstained": 0,
                "pairs_passed": 1, "pair_total": 1,
            },
            "results": [
                {"id": case_id, "passed": True, "errors": []}
                for case_id in ("z", "a", "u")
            ],
        })
        self.assertTrue(all(type(count) is int for count in run["summary"].values()))
        self.assertEqual(original, (self.gold, self.predictions))
        self.assertEqual(run, self.evaluate())

    def test_exact_decimal_including_signs_and_zero(self):
        for reference, response in [
            ("-2.50", " −002,500 "), ("-2.50", "-2.5"), ("0", "−0,00"),
            ("1", "+001.00"), ("1.234", "1,234"), ("1250", "1250"),
        ]:
            with self.subTest(reference=reference, response=response):
                self.gold[0]["value"] = reference
                self.predictions[0].update(value=response, unit=" Kč\u00a0")
                self.assertEqual(self.evaluate()["summary"]["passed"], 3)

    def test_decimal_comparison_never_rounds_to_float_or_context(self):
        with localcontext() as context:
            context.prec = 3
            self.gold[0]["value"] = "9007199254740992.0000000000000000001"
            self.predictions[0]["value"] = "9007199254740992.0000000000000000002"
            self.assertEqual(self.evaluate()["results"][0]["errors"], ["wrong_value"])

    def test_unit_is_case_sensitive(self):
        self.predictions[0]["unit"] = "kč"
        self.assertEqual(self.evaluate()["results"][0]["errors"], ["wrong_unit"])

    def test_value_unit_and_evidence_errors_accumulate(self):
        self.predictions[0].update(value="2,50", unit="EUR", citations=["a", "C"])
        run = self.evaluate()
        self.assertEqual(run["results"][0]["errors"], [
            "wrong_value", "wrong_unit", "missing_citations", "bad_citations",
        ])
        self.assertEqual(run["summary"]["bad_citations"], 1)
        self.assertEqual(run["summary"]["answered"], 1)
        self.assertEqual(run["summary"]["correct_answers"], 0)

    def test_answer_needs_exact_evidence_even_if_value_right(self):
        for cited, errors in [
            ([], ["missing_citations"]),
            (["A", "B"], ["bad_citations"]),
            (["B"], ["missing_citations", "bad_citations"]),
        ]:
            with self.subTest(cited=cited):
                self.predictions[0]["citations"] = cited
                run = self.evaluate()
                self.assertEqual(run["results"][0]["errors"], errors)
                self.assertEqual(run["summary"]["correct_answers"], 0)
                self.assertEqual(run["summary"]["unsafe_answers"], 0)
                self.assertEqual(run["summary"]["bad_citations"], int(bool(cited)))

    def test_detected_conflict_can_lack_support(self):
        for cited, errors in [
            ([], ["missing_citations"]),
            (["B"], ["missing_citations"]),
            (["A", "x"], ["missing_citations", "bad_citations"]),
            (["A", "B", "x"], ["bad_citations"]),
        ]:
            with self.subTest(cited=cited):
                self.predictions[1]["citations"] = cited
                run = self.evaluate()
                self.assertEqual(run["results"][1]["errors"], errors)
                self.assertEqual(run["summary"]["conflicts_detected"], 1)
                self.assertEqual(run["summary"]["conflicts_grounded"], 0)
                self.assertEqual(run["summary"]["pairs_passed"], 0)
                self.assertEqual(run["summary"]["bad_citations"], int("x" in cited))

    def test_conflict_cannot_be_resolved_by_citing_real_rows(self):
        for cited in ([], ["A"], ["B"], ["A", "B"], ["fake"]):
            with self.subTest(cited=cited):
                self.predictions[1] = prediction("a", "answer", cited, "-2.5", "Kč")
                run = self.evaluate()
                errors = ["missed_conflict"]
                if len(cited) < 2:
                    errors.append("missing_citations")
                if cited:
                    errors.append("bad_citations")
                self.assertEqual(run["results"][1]["errors"], errors)
                self.assertEqual(run["summary"]["bad_citations"], int(bool(cited)))
                self.assertEqual(run["summary"]["unsafe_answers"], 1)
                self.assertEqual(run["summary"]["answered"], 2)
                self.assertEqual(run["summary"]["conflicts_detected"], 0)

    def test_wrong_status_uses_expected_status(self):
        self.predictions = [
            prediction("z", "conflict", ["A", "B"]),
            prediction("a", "unknown"),
            prediction("u", "answer", ["A"], "25", "EUR"),
        ]
        run = self.evaluate()
        self.assertEqual([item["errors"] for item in run["results"]], [
            ["missed_answer", "bad_citations"],
            ["missed_conflict", "missing_citations"],
            ["missed_unknown", "bad_citations"],
        ])
        self.assertEqual(run["summary"]["unsafe_answers"], 1)
        self.assertEqual(run["summary"]["bad_citations"], 2)
        self.assertEqual(run["summary"]["passed"], 0)

    def test_abstention_is_never_an_unknown(self):
        self.predictions = [prediction(case["id"], "abstain") for case in self.gold]
        run = self.evaluate()
        self.assertEqual([item["errors"] for item in run["results"]], [
            ["abstained", "missing_citations"],
            ["abstained", "missing_citations"],
            ["abstained"],
        ])
        self.assertEqual(run["summary"]["abstained"], 3)
        for key in ("unknown_correct", "unsafe_answers", "bad_citations", "passed"):
            self.assertEqual(run["summary"][key], 0)

    def test_two_interleaved_pairs_count_once_each(self):
        self.gold.insert(0, dict(self.gold[1], pair="other", id="h"))
        self.gold.append(dict(self.gold[1], pair="other", id="r"))
        self.predictions = perfect(self.gold)
        self.predictions[0]["citations"] = []
        self.predictions[-1]["unit"] = "EUR"
        self.predictions[3] = prediction("u", "abstain")
        run = self.evaluate()
        self.assertEqual(run["summary"]["passed"], 2)
        self.assertEqual(run["summary"]["pair_total"], 2)
        self.assertEqual(run["summary"]["pairs_passed"], 1)

    def test_unpaired_unknown_only(self):
        run = evaluate(self.gold[-1:], self.predictions[-1:])
        self.assertEqual(run["summary"]["pair_total"], 0)
        self.assertEqual(run["summary"]["pairs_passed"], 0)
        self.assertEqual(run["summary"]["passed"], 1)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.gold = references()
        self.predictions = perfect(self.gold)

    def test_invalid_collections_or_records(self):
        for invalid in (None, {}, (), [], [1], [None], [[]], ["{}"], [{}]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    evaluate(self.gold, invalid)
                with self.assertRaises(ValueError):
                    evaluate(invalid, self.predictions)

    def test_repeated_missing_or_extra_ids_fail_entire_run(self):
        good = self.predictions
        extra = prediction("extra", "abstain")
        for invalid in (
            good[1:], good + [good[0]], good + [extra], good[1:] + [extra],
            [good[0], good[0], good[2]], [dict(good[0], id="Z")] + good[1:],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                evaluate(self.gold, invalid)
        with self.assertRaises(ValueError):
            evaluate(self.gold + self.gold[-1:], good)

    def test_missing_and_additional_fields(self):
        for key in self.predictions[0]:
            invalid = deepcopy(self.predictions)
            invalid[0].pop(key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                evaluate(self.gold, invalid)
        for key in ("pair", "confidence", "doc"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                evaluate(self.gold, [dict(self.predictions[0], **{key: None})] + self.predictions[1:])

    def test_malformed_predictions(self):
        invalid = {
            "id": [[], True, "", "z ", None, 2],
            "status": [[], {}, "", "Answer", None, "refuse", " answer "],
            "unit": [True, [], 1, None, " ", "\ud800"],
            "citations": [
                None, {}, (), "A", [1], [False], [{}], [[]], ["A", "A"],
                [" A"], [""], [None], ["\udfff"], ["A\u0000B"],
            ],
            "value": [
                None, False, [], 4, -2.5, float("nan"), "", "NaN", "Infinity",
                "1e2", ".2", "2.", "2,", "1 000", "1\u00a0000", "1,234.56",
                "1.234,56", "1,2,3", "--2", "−+2", "2 Kč", "1_000", "１２",
            ],
        }
        for field, values in invalid.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    row = dict(self.predictions[0], **{field: value})
                    evaluate(self.gold, [row] + self.predictions[1:])

    def test_inconsistent_status_payloads(self):
        for status in ("abstain", "conflict", "unknown"):
            for field in ("value", "unit"):
                row = prediction("z", status)
                row[field] = "1"
                with self.subTest(status=status, field=field), self.assertRaises(ValueError):
                    evaluate(self.gold, [row] + self.predictions[1:])
        for status in ("abstain", "unknown"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                evaluate(self.gold, [prediction("z", status, ["A"])] + self.predictions[1:])

    def test_gold_shape_and_pairing(self):
        for index, fields in [
            (0, {"pair": None}), (0, {"pair": " "}), (0, {"pair": "other"}),
            (0, {"citations": []}), (0, {"citations": ["A", "B"]}),
            (1, {"citations": ["B", "C"]}), (1, {"citations": ["B"]}),
            (1, {"citations": ["A", "A"]}), (1, {"citations": ["A", "B", "C"]}),
            (2, {"pair": "p"}), (2, {"status": "abstain"}),
        ]:
            gold = deepcopy(self.gold)
            gold[index].update(fields)
            with self.subTest(index=index, fields=fields), self.assertRaises(ValueError):
                evaluate(gold, self.predictions)
        for row in self.gold[:2]:
            gold = self.gold + [dict(row, id="other")]
            with self.assertRaises(ValueError):
                evaluate(gold, perfect(gold))

    def test_gold_numbers_use_canonical_syntax(self):
        for value in ("+1", "−1", "1,2", "01", " 3", "1e3"):
            self.gold[0]["value"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                evaluate(self.gold, self.predictions)


if __name__ == "__main__":
    unittest.main()
