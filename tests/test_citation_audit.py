"""Small diagnostic counterexamples for the retrospective, independent recount."""

from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import audit_citations as audit
from tools import package_citations as bundle


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.table = [
            {"id": "A", "label": "Jižní dvůr", "value": "17.00", "unit": "MW"},
            {"id": "B", "label": "Sever", "value": "17", "unit": "MW"},
            {"id": "C", "label": "East", "value": "17", "unit": "GWh"},
        ]
        self.single = audit.resolve(self.table, "A", " JIŽNÍ   DVŮR ")
        self.conflict = audit.resolve(self.table, "A", "Sever")

    @staticmethod
    def reply(status, ids, value=None, unit=None):
        return dict(status=status, citations=ids, value=value, unit=unit)

    def test_equal_value_wrong_row_passes_only_the_first_two_checks(self):
        result = audit.evaluate(self.single, self.reply("answer", ["B"], "17.0", "MW"))
        self.assertTrue(result["row_consistent"] and result["answer_consistent"])
        self.assertFalse(result["exact"])
        self.assertEqual(result["required"], ["A"])
        self.assertEqual(result["cited"], ["B"])
        self.assertEqual(audit.summarize([result])["wrong_evidence"], 1)

    def test_same_number_different_unit_or_nonexistent_id_fails_early(self):
        for code, value, unit in (("A", "17", "GWh"), ("A", "17.0001", "MW"), ("Z", "17", "MW")):
            result = audit.evaluate(self.single, self.reply("answer", [code], value, unit))
            self.assertFalse(result["row_consistent"] or result["answer_consistent"] or result["exact"])
        result = audit.evaluate(self.single, self.reply("answer", ["C"], "17", "GWh"))
        self.assertTrue(result["row_consistent"])
        self.assertFalse(result["answer_consistent"])

    def test_conflict_requires_both_rows_even_if_the_values_match(self):
        self.assertTrue(self.conflict.equal_conflict)
        self.assertFalse(audit.resolve(self.table, "A", "East").equal_conflict)
        ok = audit.evaluate(self.conflict, self.reply("conflict", ["B", "A"]))
        self.assertTrue(ok["exact"])
        wrong = audit.evaluate(self.conflict, self.reply("conflict", ["A", "C"]))
        self.assertTrue(wrong["answer_consistent"])
        self.assertFalse(wrong["exact"])
        numeric = audit.evaluate(self.conflict, self.reply("answer", ["B"], "17", "MW"))
        self.assertTrue(numeric["unsupported_number"] and numeric["numeric_match"])
        summary = audit.summarize([ok, wrong, numeric])
        self.assertEqual(summary["wrong_evidence_equal_conflict"], 1)
        self.assertEqual(summary["numeric_matches_rejected"], 1)
        self.assertEqual(summary["unsupported_numbers"], 1)
        self.assertEqual(summary["exact"], 1)

    def test_missing_selector_requires_unknown(self):
        for code, label in (("A", "West"), ("Z", "East"), ("Z", "West")):
            ref = audit.resolve(self.table, code, label)
            self.assertTrue(audit.evaluate(ref, self.reply("unknown", []))["exact"])
            result = audit.evaluate(ref, self.reply("answer", ["A"], "17", "MW"))
            self.assertTrue(result["unsupported_number"])
            self.assertFalse(result["answer_consistent"])
        self.assertEqual(audit.fraction(0, 0), "undefined")

    def test_malformed_data_are_never_silently_skipped(self):
        for reply in (self.reply("unknown", ["A"]), self.reply("conflict", ["B", "B"]),
                      self.reply("conflict", ["A"]), self.reply("answer", ["A"], "NaN", "MW"),
                      self.reply("conflict", ["A", "B"], "17", "MW"), self.reply("answer", [1], "17", "MW")):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                audit.evaluate(self.single, reply)
        for code, label in (("A", "West"), ("Z", " sever ")):
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                audit.resolve([*self.table, dict(self.table[0], id=code, label=label)], "Z", "West")
        line = b'{"id":"a"}\n'
        for content in (line, line * 2):
            with self.assertRaises(ValueError):
                audit.by_id(content, 2)

    def test_unknown_archive_is_rejected_before_opening_zip_members(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "Veritas-0.3.0.zip"
            with ZipFile(source, "w") as archive:
                archive.writestr("example", b"changed")
            with patch.object(audit, "ZipFile", side_effect=AssertionError), self.assertRaisesRegex(ValueError, "SHA-256"):
                audit.inputs(source)
            err = StringIO()
            with self.assertRaises(SystemExit), redirect_stderr(err):
                audit.main([str(source), "--out", str(source.parent / "report")])
            self.assertIn("SHA-256", err.getvalue())
            self.assertFalse((source.parent / "report").exists())

    def test_incomplete_write_never_replaces_an_existing_folder(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "new"
            with self.assertRaises(KeyError):
                audit.write(dest, {}, [{}])
            self.assertEqual(list(dest.parent.iterdir()), [])
            audit.write(dest, {"pass": True}, [])
            with self.assertRaisesRegex(ValueError, "new output"):
                audit.write(dest, {}, [])
            self.assertEqual(json.loads((dest / "summary.json").read_bytes()), {"pass": True})

    def test_supplement_checks_each_file_against_replay(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "example").write_bytes(b"old")
            bundle.verify(root, {"example": b"old"})
            with self.assertRaisesRegex(ValueError, "differs in example"):
                bundle.verify(root, {"example": b"new"})
            with self.assertRaisesRegex(ValueError, "regular file"):
                bundle.verify(root, {"absent": b""})
            with self.assertRaisesRegex(ValueError, "leaves the supplement"):
                bundle.verify(root, {"../invalid": b""})
            with self.assertRaisesRegex(ValueError, "new output folder"):
                bundle.build(root / "absent.zip", root)
            with self.assertRaisesRegex(ValueError, "digest"):
                bundle.build(root / "example", root / "new")
            self.assertFalse((root / "new").exists())

    def test_result_tables_must_match_in_both_languages(self):
        counts = dict(attempts=80, row_consistent=80, answer_consistent=54, exact=52,
                      wrong_evidence=2, numeric_matches_rejected=0, numeric_matches=18)
        summary = {"runs": [dict(task="Territories-80", reader="bayes", counts=counts)]}
        header = b"| Task | Model | ... |\n| --- | --- | --- |\n"
        line = b"| Territories-80 | BernoulliNB | 80 | 54 | 52 | 2/54 | 0/18 |\n"
        docs = {f"docs/citations{lang}.md": header + line for lang in (".cs", "")}
        bundle.check_tables(docs, summary)
        for path in docs:
            with self.assertRaisesRegex(ValueError, "result table differs"):
                bundle.check_tables({**docs, path: docs[path].replace(b"2/54", b"2/80")}, summary)

    def test_external_verdict_must_cover_each_request_once(self):
        case = dict(request="r", lang="cs", reader="bayes", exact=True, numeric_match=False,
                    unsupported_number=False, given="conflict", expected="conflict", cited=["A", "B"])
        verdict = dict(request="r", run=1, lang="cs", passed=True, unsupported_number=False,
                       failure=None, weak_checks_passed=["decision_correct", "real_citations_only"])
        cases = [dict(case, task=task) for task in audit.TASKS]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = audit.encode(verdict) + b"\n"
            for name in ("study", "wordings", "tables", "territories"):
                folder = root / name
                folder.mkdir()
                (folder / "cases.jsonl").write_bytes(original)
            audit.compare_evaluator(root, cases)
            for bad in (b"", original * 2, audit.encode(dict(verdict, passed=False)),
                        audit.encode(dict(verdict, run=True)), audit.encode(dict(verdict, lang="en")),
                        audit.encode(dict(verdict, weak_checks_passed=["decision_correct"]))):
                (folder / "cases.jsonl").write_bytes(bad)
                with self.assertRaises(ValueError):
                    audit.compare_evaluator(root, cases)


if __name__ == "__main__":
    unittest.main()
