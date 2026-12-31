"""Recompute saved Studio results and reject disconnected or mislabelled captures."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from veritas.studio.cli import main
from veritas.studio.contracts import Invalid, canonical, loads, seal, unseal, write
from veritas.studio.examples import sample
from veritas.studio.projects import LEDGER_PROJECT, MAPPED_PROJECT, TABLE_PROJECT, manual, project, restore
from veritas.studio.table_variants import variant
from veritas.studio.tables import response, row, solution, task


def case():
    return task([row("I", "松", "3", "g"), row("B", "Aloe", "3", "g")], selector="id", match="B")


class Projects(unittest.TestCase):
    def test_variant_and_bad_manual_answer_survive_exactly(self):
        parent = case()
        record = variant(parent, "new_source")
        c = record["task"]
        bad = '{"value":"2", "value":"3"}'
        data = project(c, [response(c, manual(bad)), response(c, solution(c), "scripted")],
                       parent=parent, variant=record)
        data["records"][0]["raw"] = bad
        restored, results = restore(unseal(loads(canonical(seal(data)))))
        self.assertEqual(restored, c)
        self.assertEqual([x["status"] for x in results], ["fail", "pass"])
        restored["rows"].clear()
        self.assertTrue(data["task"]["rows"])
        for attr, value in (("variant", None), ("parent", case() | {"id": "other"}), ("records", [None])):
            with self.assertRaises(Invalid):
                restore(dict(data, **{attr: value}))
        for raw in [True, " " * 65537, '{"other":1}']:
            altered = deepcopy(data)
            altered["records"][0]["raw"] = raw
            with self.assertRaises(Invalid):
                restore(altered)

    def test_unused_links_stay_only_in_private_project(self):
        c = case()
        extra = [dict(id="J", key="A", label="Other")]
        data = project(c, mapping=extra)
        restored, _ = restore(data)
        self.assertEqual(restored["links"], [])
        self.assertEqual(data["mapping"], extra)
        with self.assertRaises(Invalid):
            restore(dict(data, mapping=[dict(extra[0], id="B")]))
        with self.assertRaises(Invalid):
            restore(dict(data, verdict="pass"))

    def test_detached_mapping_keeps_only_valid_private_bans(self):
        c = case()
        extra = [dict(id="J", key="A", label="Other"), dict(id="K", key="A", label="Other")]
        r = response(c, solution(c))
        private = project(c, [r], mapping=extra, mapping_exclude=["J"])
        self.assertEqual(private["schema"], MAPPED_PROJECT)
        task_copy, scores = restore(unseal(loads(canonical(seal(private)))))
        self.assertEqual(task_copy, c)
        self.assertEqual(scores[0]["status"], "pass")
        self.assertEqual(project(c, mapping=extra)["schema"], TABLE_PROJECT)
        for banned in (["J", "J"], [], ["I"], ["missing"], [None], None, "K", True):
            with self.subTest(banned=banned), self.assertRaises(Invalid):
                restore(dict(private, mapping_exclude=banned))
        for wrong in (dict(private, schema=TABLE_PROJECT), dict(private, mapping=[]),
                      {k: v for k, v in private.items() if k != "mapping_exclude"}):
            with self.assertRaises(Invalid):
                restore(wrong)
        joined = task(c["rows"], selector="join", match="Other", links=extra)
        with self.assertRaises(Invalid):
            project(joined, mapping_exclude=["K"])

    def test_cli_replays_agents_and_table_workspaces(self):
        ledger, trace = sample("rollback")
        c = case()
        with tempfile.TemporaryDirectory() as drive:
            for i, (data, expected) in enumerate((
                (dict(schema=LEDGER_PROJECT, task=ledger, trace=trace), 1),
                (project(c), 3),
                (project(c, [response(c, solution(c))]), 0),
                (project(c, [response(c, None)]), 3),
            )):
                p = Path(drive) / f"case{i}.json"
                out = Path(drive) / f"report{i}"
                write(p, data)
                buf = StringIO()
                with redirect_stdout(buf):
                    rc = main(["project", str(p), "--out", str(out)])
                self.assertEqual(rc, expected)
                if i == 1:
                    self.assertFalse(out.exists())
                else:
                    self.assertEqual(json.loads(buf.getvalue()), json.loads((out / "summary.json").read_bytes()))
