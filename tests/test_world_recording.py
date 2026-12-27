"""Pin the handoff between a public study, the browser and the visitor's AI."""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from unittest.mock import patch

from experiments.constrained.verify import FROZEN, ORIGINAL
from tools.world import recording
from tools.world.portable import HERE, core, script_data
from tools.world.review_page import review
from veritas.protocol import Study, digest, encoded, suites
from veritas.scoring import _errors
from veritas.submission import parse_reply
from veritas.world import LANGUAGES

NODE = shutil.which("node")


def variants(sample):
    gold = {k: v for k, v in sample["item"]["gold"].items() if k != "pair"}
    correct = encoded(gold).decode()
    for reply in sample["replies"].values():
        yield reply["output"]
    yield correct
    yield "\t " + correct + "\r\n"
    for change in (
        {"value": "99,320"}, {"value": "99.31999999999999999"}, {"value": 99.32},
        {"unit": "Pa"}, {"unit": " kPa "}, {"value": None}, {"citations": []},
        {"citations": ["SVP-672"]}, {"citations": ["SVP-861", "SVP-672"]},
        {"citations": ["SVP-861", "SVP-861"]}, {"citations": ["SVP-792"]},
        {"citations": ["<img onerror=alert(1)>"]}, {"id": "s09"}, {"id": "wrong"},
        {"status": "conflict", "value": None, "unit": None, "citations": ["SVP-861", "SVP-672"]},
        {"status": "abstain", "value": None, "unit": None, "citations": []},
        {"status": "unknown", "value": None, "unit": None, "citations": []},
    ):
        yield encoded(dict(gold, **change)).decode()
    yield ""
    yield "{}"
    yield "\ufeff" + correct
    yield correct + "\n" + correct
    yield '{"unit":"mbar",' + correct[1:]
    yield '{"\\u0075nit":"kPa",' + correct[1:]
    yield correct[:-1] + ',"explanation":"ok"}'
    yield chr(96) * 3 + "json\n" + correct + "\n" + chr(96) * 3
    yield "<svg onload='alert(1)'>"


class RecordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = recording.build()
        cls.samples = cls.data["cases"]

    def test_exact_frozen_reader_inputs_no_answer_key(self):
        task = Study.create(suites(str(FROZEN / "suite")))
        task.verify(FROZEN / "Signal-48.zip")
        self.assertEqual(list(self.samples), ["s09", "s10"])
        for case, lang, line, pin in [
            ("s09", "cs", 9, "d150acc86c755d2799363a9a2358a5657a4575180e0edc0006f75515b1c9d556"),
            ("s10", "en", 10, "1c8908240cbc3444f0a99f19e4319e668fbb0fd45b4f032d767572dac01a66b8"),
        ]:
            sample = self.samples[case]
            request, item = sample["request"], sample["item"]
            self.assertEqual(sample["line"], line)
            self.assertEqual(request["id"], task.ids["custom", case])
            self.assertIn(request, task.packet.records)
            self.assertEqual(digest(request["prompt"].encode()), pin)
            self.assertEqual(request["prompt_sha256"], pin)
            payload = json.loads(request["prompt"].splitlines()[-1])
            self.assertEqual(set(payload), {"document", "questions", "rows"})
            q, = payload["questions"]
            self.assertEqual(q, dict(id=request["id"], lang=lang, question=item["question"], doc="signal-pressure"))
            self.assertEqual(len(payload["rows"]), 10)
            selected = [r for r in payload["rows"] if r["value"] == "99.32" and r["unit"] == "kPa"]
            self.assertEqual([r["id"] for r in selected], sample["tied"])
            self.assertEqual([r["label"] for r in selected], ["Felta 451 B", "Jorsa 451"])
            self.assertEqual(item["gold"]["citations"], ["SVP-861"])
            self.assertEqual(item["id"], item["gold"]["id"])
            self.assertNotIn('"query":', request["prompt"])
            self.assertNotIn('"gold":', request["prompt"])

    def test_original_first_replies_line_links_and_four_distinct_verdicts(self):
        expected = {
            "s09": {"qwen": ["missing_citations", "bad_citations"], "smol": ["missing_citations"]},
            "s10": {"qwen": [], "smol": ["invalid_format"]},
        }
        for case, sample in self.samples.items():
            self.assertEqual(set(sample["replies"]), set(expected[case]))
            for model, reply in sample["replies"].items():
                line = 25 if case == "s09" else 16
                self.assertEqual(reply["line"], line)
                source = ORIGINAL / model / "responses.jsonl"
                self.assertEqual(self.data["models"][model]["path"], "experiments/constrained/original/"
                                 + model + "/responses.jsonl")
                record = json.loads(source.read_bytes().splitlines()[line - 1])
                self.assertEqual(record["id"], sample["request"]["id"])
                self.assertEqual(record["output"], reply["output"])
                self.assertEqual(reply["errors"], expected[case][model])
                self.assertEqual(reply["passed"], not expected[case][model])
                self.assertEqual(reply["failure"], parse_reply(record)[1])

    def test_modified_study_cannot_silently_change_the_recording(self):
        with patch.dict(recording.JOURNALS, qwen="0" * 64):
            with self.assertRaisesRegex(ValueError, "pinned source"):
                recording.build()
        report, results = recording.calculate()
        results["cases.jsonl"] += b" "
        with patch.object(recording, "calculate", return_value=(report, results)):
            with self.assertRaisesRegex(ValueError, "verified study"):
                recording.build()

    def test_localized_copy_and_review_have_the_same_vocabulary(self):
        text = review().decode()
        labels = self.data["labels"]
        self.assertEqual(set(labels), set(LANGUAGES))
        for code, row in labels.items():
            self.assertEqual(set(row), recording.FIELDS | set(recording.REUSE))
            self.assertLess(row["brief"].index("SVP-861"), row["brief"].index("SVP-672"), code)
            self.assertIn("null", row["invalid"])
            self.assertIn(row["play"], text)
            self.assertIn(row["same"], text)
        self.assertEqual(len({r["play"] for r in labels.values()}), len(LANGUAGES))

    @unittest.skipUnless(NODE, "Node.js is optional")
    def test_single_replies_match_the_study_parser_and_scorer(self):
        expected, groups = [], []
        for sample in self.samples.values():
            group = list(variants(sample))
            self.assertEqual(len(group), 30)
            groups.append([sample, group])
            for output in group:
                prediction, failure = parse_reply(dict(id=sample["request"]["id"],
                                                        outcome="response", output=output))
                errors = [failure] if failure else _errors(sample["item"]["gold"], prediction)
                expected.append([not errors, failure, errors, prediction])
        source = "\n".join((core(), (HERE / "single.js").read_text(encoding="utf-8"),
                            "const groups=" + script_data(groups) + ";", """
          const items=groups.flatMap(([sample,inputs])=>inputs.map(text=>{
            const r=checkSingle(sample,text);
            return [r.passed,r.failure,r.errors,r.prediction];
          }));
          process.stdout.write(JSON.stringify(items));
        """))
        run = subprocess.run([NODE, "-"], input=source.encode(), capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr[:500])
        self.assertEqual(json.loads(run.stdout), expected)


if __name__ == "__main__":
    unittest.main()
