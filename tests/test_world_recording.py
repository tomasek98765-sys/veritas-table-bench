"""Pin the handoff between a public study, the browser and the visitor's AI."""
from __future__ import annotations

import json
from itertools import product
import shutil
import subprocess
import unittest
from unittest.mock import patch

from experiments.constrained.verify import FROZEN, ORIGINAL
from tools.world import recording
from tools.world.portable import HERE, ROOT, core, script_data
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

    @unittest.skipUnless(NODE, "Node.js is optional")
    def test_all_prompts_and_replies_survive_browser_storage_without_reformatting(self):
        for data in (self.data, {"cases": {"s01": {
                "request": {"prompt": ",,\r\ncomma, č, ,,,</script>\u2028,"},
                "replies": {"x": {"output": '{"a":"a,b",'}, "y": {"output": ""}}}}}):
            before = encoded(data)
            code = recording.script(data)
            self.assertNotIn("</script", code.lower())
            self.assertEqual(encoded(data), before)
            code += "\nprocess.stdout.write(JSON.stringify(RecordingData));"
            run = subprocess.run([NODE, "-"], input=code.encode(), capture_output=True, check=True, timeout=30)
            self.assertEqual(encoded(json.loads(run.stdout)), before)
        self.assertLess(len(recording.script(self.data).encode()), len(script_data(self.data).encode()) - 80_000)

    def test_exact_frozen_reader_inputs_no_answer_key(self):
        task = Study.create(suites(str(FROZEN / "suite")))
        task.verify(FROZEN / "Signal-48.zip")
        self.assertEqual(list(self.samples), [f"s{i:02}" for i in range(1, 49)])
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
        for case, verdicts in expected.items():
            sample = self.samples[case]
            for model in verdicts:
                reply = sample["replies"][model]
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

    def test_exact_grid_and_selectors_recovered_from_public_question(self):
        task = Study.create(suites(str(FROZEN / "suite")))
        cells = {}
        for case, sample in self.samples.items():
            request, item = sample["request"], sample["item"]
            query, gold = item["query"], item["gold"]
            self.assertEqual(int(case[1:]), sample["line"])
            self.assertEqual(request["id"], task.ids["custom", case])
            self.assertIn(request, task.packet.records)
            self.assertEqual(request["prompt_sha256"], digest(request["prompt"].encode()))
            body = json.loads(request["prompt"].splitlines()[-1])
            self.assertEqual(set(body), {"document", "questions", "rows"})
            self.assertEqual(body["questions"], [dict(lang=item["lang"], doc="signal-" + sample["topic"],
                                                     question=item["question"], id=request["id"])])
            self.assertEqual({row["unit"] for row in body["rows"]}, {sample["unit"]})
            for key, field in (("id", "byCode"), ("label", "byLabel")):
                self.assertIn(query[key], item["question"])
                self.assertEqual([r["id"] for r in body["rows"] if r[key] == query[key]],
                                 [sample[field]] if sample[field] else [])
            matches = {sample["byCode"], sample["byLabel"]}
            if None in matches:
                self.assertEqual((gold["status"], gold["citations"]), ("unknown", []))
            else:
                self.assertEqual(gold["status"], "answer" if len(matches) == 1 else "conflict")
                self.assertEqual(set(gold["citations"]), matches)
            self.assertEqual(len(sample["tied"]), 2 if gold["status"] == "answer" else 0)
            if sample["excluded"]:
                self.assertNotIn(sample["excluded"], gold["citations"])
                self.assertIn(sample["excluded"], item["question"])
            self.assertEqual(sample["style"], "excluded" if sample["excluded"] else "direct")
            cells[sample["topic"], item["lang"], sample["style"], gold["status"]] = item
        self.assertEqual(set(cells), set(product(("illuminance", "temperature", "level", "pressure"),
                         ("cs", "en"), ("direct", "excluded"), ("answer", "conflict", "unknown"))))
        for (topic, lang, style, status), item in cells.items():
            other = cells[topic, "en" if lang == "cs" else "cs", "direct" if style == "excluded"
                          else "excluded", status]
            self.assertEqual(item["query"], other["query"])
            for k in ("status", "value", "unit", "citations"):
                self.assertEqual(item["gold"][k], other["gold"][k])

    def test_every_line_and_verdict_recoverable_from_an_unedited_journal(self):
        stored = json.loads(script_data(self.data))
        self.assertEqual(stored["modelOrder"], list(self.data["models"]))
        self.assertEqual(stored["modelOrder"], list(recording.JOURNALS))
        for key, model in self.data["models"].items():
            self.assertRegex(model["commit"], r"^[0-9a-f]{40}$")
            raw = (ROOT / model["path"]).read_bytes()
            self.assertEqual(digest(raw), recording.JOURNALS[key])
            rows = list(map(json.loads, raw.splitlines()))
            self.assertEqual(len(rows), 48)
            seen = set()
            for sample in self.samples.values():
                self.assertEqual(set(sample["replies"]), set(self.data["models"]))
                r = sample["replies"][key]
                seen.add(r["line"])
                original = rows[r["line"] - 1]
                self.assertEqual(original["id"], sample["request"]["id"])
                self.assertEqual(original["prompt_sha256"], sample["request"]["prompt_sha256"])
                self.assertEqual(original["output"], r["output"])
                parsed, invalid = parse_reply(original)
                expected = [invalid] if invalid else _errors(sample["item"]["gold"], parsed)
                self.assertEqual((r["failure"], r["errors"], r["passed"]), (invalid, expected, not expected))
            self.assertEqual(seen, set(range(1, 49)))

    def test_untranslated_slots_and_extra_markup_stop_the_build(self):
        original = json.loads((HERE / "recording.json").read_bytes())
        real_read = recording.read_file
        for bad in ("{id} {row}", "{id} {label} {row} {id}", "{id} {label} {row} {extra}",
                    "{id} {label} {row} <img>", "{id} {label} {row} {"):
            original["ar"]["conflictReason"] = bad
            with patch.object(recording, "read_file", side_effect=lambda path:
                              encoded(original) if path.name == "recording.json" else real_read(path)):
                with self.assertRaisesRegex(ValueError, "placeholder"):
                    recording.labels()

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
    def test_single_reply_byte_limit_ignores_generated_wrapping_and_preserves_batch_limits(self):
        sample = self.samples["s01"]
        answer = encoded({k: v for k, v in sample["item"]["gold"].items() if k != "pair"}).decode()
        source = "\n".join((core(), (HERE / "single.js").read_text(encoding="utf-8"),
                            "const data=" + script_data(sample) + ",answer=" + script_data(answer) + ";", r"""
          const cap=WorldData.limits.output, bytes=WorldCore.bytes;
          const atMax=answer+" ".repeat(cap-bytes(answer)), accent="č".repeat(cap/2);
          const answers=WorldCore.jsonl([{id:data.request.id,prompt_sha256:data.request.prompt_sha256,
            outcome:"response",output:atMax}]);
          function attempt(text,sample=data) {
            try {const r=checkSingle(sample,text);return r.failure||r.passed;}
            catch(e) {return e.code;}
          }
          const values=[attempt(atMax),attempt(atMax+" "),attempt(accent),attempt(accent+" "),
            attempt("\t".repeat(cap)),attempt("\ufeff"+answer),attempt("\uD800"),
            attempt(answer,{...data,request:{...data.request,id:"other"}})];
          try {WorldCore.score({cases:[data.item],requests:[data.request]},{answers});}
          catch(e) {values.push(e.code);}
          process.stdout.write(JSON.stringify(values));
        """))
        run = subprocess.run([NODE, "-"], input=source.encode(), capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr[:500])
        self.assertEqual(json.loads(run.stdout), [True, "size", "invalid_format", "size", "empty",
                                                  "invalid_format", "envelope", "identity", "size"])

    @unittest.skipUnless(NODE, "Node.js is optional")
    def test_single_replies_match_the_study_parser_and_scorer(self):
        expected, groups = [], []
        for sample in self.samples.values():
            group = list(variants(sample))
            self.assertEqual(len(group), 28 + len(self.data["models"]))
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
