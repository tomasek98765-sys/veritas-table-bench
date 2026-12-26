"""Check a second implementation of the fixed-study arithmetic in isolation."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import audit_study as audit, evidence


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "examples/study"

    def copy_inputs(self):
        self.root.mkdir(parents=True)
        for name in ("models", "evidence", "depots", "wording"):
            shutil.copytree(audit.ROOT / name, self.root / name)

    def test_isolated_script_needs_neither_a_model_runtime_nor_the_package(self):
        self.copy_inputs()
        tools = self.base / "tools"
        tools.mkdir()
        program = tools / "audit_study.py"
        shutil.copyfile(audit.__file__, program)
        args = [sys.executable, "-IBS", str(program), "--case", "0035", "--json"]
        data = json.loads(subprocess.check_output(args, cwd=self.base))
        for task, n, expected in (("depots", 864, (574, 524)), ("wording", 5184, (3473, 3209))):
            for name, passes in zip(("bayes", "tree"), expected, strict=True):
                counts = data[task]["runs"][name]["counts"]
                self.assertEqual((counts["total"], counts["passed"]), (n, passes))
        record = data["example"]
        self.assertEqual(len(record["table"]), 12)
        self.assertEqual(record["expected"], "unknown")
        self.assertEqual(sum(row["original"] for row in record["forms"].values()), 1)
        self.assertTrue(record["forms"]["direct"]["replies"]["tree"]["passed"])
        wrong = record["forms"]["replacement"]["replies"]["tree"]
        self.assertFalse(wrong["passed"])
        self.assertEqual(wrong["answer"]["citations"], ["DP07-100"])
        self.assertEqual(wrong["answer"]["value"], "-22.36")
        self.assertEqual([data["wording"]["runs"][n]["affected"] for n in audit.READERS], [72, 142])

    def test_edited_table_fails_even_without_python_assertions(self):
        self.copy_inputs()
        file = self.root / "evidence/tables.csv"
        table = file.read_bytes()
        self.assertIn(b"-22.36", table)
        file.write_bytes(table.replace(b"-22.36", b"-22.35", 1))
        tool = self.base / "tools/audit_study.py"
        tool.parent.mkdir()
        shutil.copyfile(audit.__file__, tool)
        proc = subprocess.run([sys.executable, "-IBSO", str(tool)], cwd=self.base, capture_output=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn(b"reconstructed requests differ", proc.stderr)
        self.assertEqual(proc.stdout, b"")

    def test_each_walkthrough_quotes_a_real_failure_and_the_two_correct_source_rows(self):
        for lang, guide, number in (("en", "docs/walkthrough.md", "0035"), ("cs", "docs/walkthrough.cs.md", "0048")):
            with self.subTest(guide=guide):
                text = (audit.ROOT.parents[1] / guide).read_text(encoding="utf-8")
                self.assertIn(f"tools/audit_study.py --case {number}", text)
                example = audit.audit(number=number)["example"]
                form = example["forms"]["replacement"]
                self.assertIn("> " + form["question"], text.splitlines())
                self.assertEqual(example["language"], lang)
                self.assertEqual(example["expected"], "unknown")
                self.assertEqual(example["citations"], [])
                self.assertNotIn(example["requested_label"], [r["label"] for r in example["table"]])
                result = form["replies"]["tree"]
                self.assertFalse(result["passed"])
                wrong = result["answer"]
                cited, = wrong["citations"]
                self.assertNotEqual(cited, example["requested_id"])
                rows = {r["id"]: r for r in example["table"]}
                for field in ("value", "unit"):
                    self.assertEqual(wrong[field], rows[cited][field])
                for code in (cited, example["requested_id"]):
                    row = rows[code]
                    value = row["value"].replace("-", "−")
                    if lang == "cs":
                        value = value.replace(".", ",")
                    self.assertIn(f"| {code} | {row['label']} | {value} {row['unit']} |", text.splitlines())
                    if code == cited:
                        self.assertIn(f"**{value} {row['unit']}**", text)

    def test_corrupt_aggregate_and_substituted_response_both_fail(self):
        self.copy_inputs()
        source = self.root / "depots/study.json"
        original = source.read_bytes()
        data = json.loads(original)
        data["runs"][0]["by_language"]["cs"]["passed"] += 1
        source.write_bytes(audit.encode(data))
        with self.assertRaisesRegex(ValueError, "language counts"):
            audit.audit(self.root)
        source.write_bytes(original)
        outputs = self.root / "depots/bayes/responses.jsonl"
        outputs.write_bytes((outputs.parent.parent / "tree/responses.jsonl").read_bytes())
        with self.assertRaisesRegex(ValueError, "checksum"):
            audit.audit(self.root)

    def test_editing_a_group_count_cannot_change_the_verified_result(self):
        self.copy_inputs()
        path = self.root / "wording/styles.json"
        data = json.loads(path.read_bytes())
        data["runs"][0]["unsupported_histogram"].reverse()
        path.write_bytes(audit.encode(data))
        with self.assertRaisesRegex(ValueError, "wording analysis"):
            audit.audit(self.root)

    def test_reviewer_export_has_only_table_rows_questions_and_instructions(self):
        folder = self.base / "snapshot"
        shutil.copytree(evidence.ARCHIVE, folder)
        evidence.check_copy(folder)
        with (folder / "instructions-en.txt").open("ab") as stream:
            stream.write(b"extra instructions")
        with self.assertRaisesRegex(ValueError, "instructions-en"):
            evidence.check_copy(folder)
        (folder / "unexpected").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            evidence.check_copy(folder)

    def test_case_selector_cannot_refer_to_an_external_path(self):
        for case in ("0", "../1", "01000", "0000", "0865", "abcd"):
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "four-digit"):
                audit.audit(self.root, number=case)
