"""Independent checks for public development data, controls and observed failures."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.values import verify
from tools import value_probe_demo, values_release, verify_release
from veritas.protocol import unpack


class ValueDemonstration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet, cls.runs = verify.original()

    def test_exact_example_used_in_both_guides(self):
        uid = "q-2aaae0cbf8f5a86d3dcb8d57"
        self.assertEqual(value_probe_demo.TABLE, verify.TABLE.read_bytes())
        q, rows = unpack(next(r for r in self.packet.records if r["id"] == uid))
        self.assertIn("Pine", q["question"])
        self.assertEqual(verify.selectors(q,rows), ("unknown",set(),"M-11","M-22"))
        self.assertEqual([x["label"] for x in rows], ["Alder","Birch","Cedar"])
        audit = verify.input_audit(self.packet)
        for run in self.runs:
            row = run.responses[uid]
            self.assertIn('"M-22"', row["output"])
            self.assertIn("12.40", row["output"])
            self.assertEqual(verify.verdict(row, audit[uid]),
                             dict(lang="cs", expected="unknown", passed=False, invalid=False,
                                  cited=True, unsupported=True))
        for suffix in ("",".cs"):
            page = (verify.HERE/f"README{suffix}.md").read_text(encoding="utf-8")
            self.assertIn(uid,page)
            self.assertIn("52/96",page)
            self.assertIn("48/96",page)

    def test_rejects_relabelled_exclusion_or_another_source(self):
        q, rows = unpack(self.packet.records[0])
        alternate = deepcopy(rows)
        alternate[-1]["label"] = "Another"
        with self.assertRaises(ValueError):
            verify.selectors(q, alternate)
        with self.assertRaises(ValueError):
            verify.selectors(dict(q, question=q["question"].replace("Vynech","Použij")), rows)

    def test_reconstructed_examples_and_original_responses_must_match(self):
        files = {}
        with TemporaryDirectory() as work:
            values_release.append(files, Path(work))
        for lang, suffix in (("en",""),("cs",".cs")):
            links = ("guides/value-probe","explore/Practice","explore/Values-96")
            files["index"+suffix+".html"] = "".join(f'<a href="{key}{suffix}.html">' for key in links).encode()
            files["guides/value-probe"+suffix+".html"] = f'<html lang="{lang}">'.encode()
        root = verify.TABLE.parents[1]
        source = {p.relative_to(root).as_posix():p.read_bytes() for p in
                  (verify.TABLE, verify.HERE/"first.json", verify.FROZEN/"value-plan.json",
                   *(f for f in verify.ORIGINAL.rglob("*") if f.is_file()))}
        verify_release.check_values(files, source)
        with self.assertRaises(ValueError):
            verify_release.check_values(dict(files, **{"explore/Practice.html": files["explore/Values-96.html"]}), source)
        with self.assertRaises(ValueError):
            verify_release.check_values(files, dict(source, **{"experiments/values/original/window/responses.jsonl":b""}))
