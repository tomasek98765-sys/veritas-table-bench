"""Cross-check the independent audit on the all-ones development fixture."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import audit_tables, table_changes, table_evidence, table_trial
from veritas.protocol import encoded
from veritas.study import example


class TableAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        work = Path(temp.name)
        study, families = table_changes.draw(work / "draw", "1" * 32)
        cls.names = ("id", "both")
        readers = [example(study.packet, name) for name in cls.names]
        pin = table_trial.plan(study, families, [r.system for r in readers], work / "plan")
        record = work / "plan/tables-plan.json"
        cls.source = work / "archive"
        cls.stored = table_trial.compare(study, families, readers, record, pin, cls.source)
        table_evidence.export(study, families, cls.source / "evidence")
        (cls.source / "tables-plan.json").write_bytes(record.read_bytes())
        for name, reader in zip(cls.names, readers, strict=True):
            (cls.source / name).mkdir()
            reader.write(cls.source / name)
        cls.packet = (work / "draw/packet/requests.jsonl").read_bytes()

    def setUp(self):
        from shutil import copytree
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = copytree(self.source, Path(tmp.name) / "archive")

    def recount(self):
        packet, cases, groups = audit_tables.rebuild(self.folder / "evidence")
        return packet, audit_tables.compare(cases, groups, self.folder, self.names, audit_tables.fingerprint(packet))

    def test_all_prompts_groups_and_metrics(self):
        packet, (runs, changes, _, _) = self.recount()
        self.assertEqual(packet, self.packet)
        self.assertEqual(runs, self.stored["runs"])
        self.assertEqual(changes, self.stored["comparisons"][0])

    def test_corrupt_report_with_same_primary_totals_fails(self):
        for target in ("counts", "by_lang", "groups", "comparisons"):
            with self.subTest(target=target):
                row = deepcopy(self.stored)
                first = row["runs"][0]
                if target == "counts":
                    first[target]["unsupported_in_cited_row"] -= 1
                elif target == "by_lang":
                    first[target]["cs"]["affected"] += 1
                elif target == "groups":
                    first[target][-1]["values_both"] = 5
                else:
                    row[target][0]["candidate_only"] -= 1
                (self.folder / "tables.json").write_bytes(encoded(row) + b"\n")
                with self.assertRaisesRegex(ValueError, "results|outcomes"):
                    self.recount()

    def test_one_cell_of_an_unrelated_table_has_changed(self):
        path = self.folder / "evidence/tables.csv"
        lines = path.read_text(encoding="utf-8").splitlines()
        row = lines[1].split(",")
        row[-2] = "214.11"
        lines[1] = ",".join(row)
        path.write_text("\n".join(lines)+"\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.recount()

    def test_swapped_raw_answers_and_different_plan_fail(self):
        path = self.folder / "id/responses.jsonl"
        before = path.read_bytes()
        path.write_bytes((self.folder / "both/responses.jsonl").read_bytes())
        with self.assertRaisesRegex(ValueError, "metadata"):
            self.recount()
        path.write_bytes(before)
        original = self.folder / "tables-plan.json"
        original.write_bytes(original.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "plan"):
            self.recount()
