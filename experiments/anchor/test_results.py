"""Cross-check the published evidence, receipts, scores, exports and deep links."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import shlex
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from veritas.protocol import digest
from veritas.world import cli, trial, trial_cli

from . import receipts, tables, verify
from .test_ui import check_browser


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = verify.checked()
        cls.summary = cls.result["summary"]
        cls.rows = cls.result["verdicts"]
        cls.docs = verify.documents(cls.result)

    def test_complete_preregistered_blocks_and_no_score_drift(self):
        self.assertEqual(self.summary["plan_sha256"], receipts.PLAN)
        self.assertEqual(self.summary["registration"], receipts.REGISTRATION)
        self.assertEqual(digest(self.docs["results.json"]), verify.RESULTS_SHA256)
        self.assertEqual(set(self.summary["originals"]), set(receipts.FILES))
        self.assertEqual(len(self.rows), 360)
        self.assertEqual(len({(v["model"], v["case"], v["language"]) for v in self.rows}), 360)
        self.assertEqual(len({v["case"] for v in self.rows}), 36)
        for field in ("model", "language", "table", "target"):
            by_key = self.summary["by_" + field]
            for k, block in by_key.items():
                group = [v for v in self.rows if v[field] == k]
                self.assertEqual(len(group), block["pairs"])
                self.assertEqual(len(group) * len(by_key), 360)
                counts = Counter(v["transition"] for v in group)
                for key in ("bothPass", "fixed", "lost", "bothFail"):
                    self.assertEqual(counts[key], block["changes"][key])
                for a in "AB":
                    self.assertEqual(block[a]["exact"], [sum(v[a]["exact"] for v in group), len(group)])
                    self.assertEqual(block[a]["invalid"], [sum(bool(v[a]["failure"]) for v in group), len(group)])
        self.assertEqual(self.summary["total"]["A"]["unsafe"][1], 240)
        self.assertEqual(self.summary["total"]["B"]["right_number"][1], 120)
        self.assertEqual(self.summary["bilingual"]["A"][1], 180)
        c = self.summary["total"]["changes"]
        self.assertEqual(c["new_unsafe"], sum(r["new_unsafe"] for r in self.rows))
        self.assertEqual(c["resolved_to_invalid"], sum(r["resolved_unsafe"] and
                                                       bool(r["B"]["failure"]) for r in self.rows))
        self.assertEqual(self.summary["decision"]["recommend_default"],
                         all(self.summary["decision"]["conditions"].values()))

    def test_same_number_can_reappear_when_only_the_question_id_changes(self):
        self.assertEqual(tables.inspect_transitions(self.result),
                         dict(new=65, invalid=65, visible=33, malformed=32, same_value=27, only_id=8))
        self.assertEqual(Counter(r["B"]["failure"] for r in self.rows if r["resolved_unsafe"]),
                         Counter(invalid_format=9, wrong_id=1))
        _, n, row = next(item for item in tables.examples(self.rows) if item[0] == "new")
        self.assertEqual((n, row["model"], row["case"], row["language"]), (23, "A", "f08", "en"))
        raw = (receipts.HOME / "original/A/journal.jsonl").read_bytes().splitlines()
        a, b = [json.loads(json.loads(raw[row[k]["journal_line"] - 1])["output"]) for k in "AB"]
        self.assertEqual(a, dict(id="RV-804", status="answer", value="0", unit="km", citations=[]))
        self.assertEqual(dict(a, id=row["id"]), b)
        self.assertEqual(row["transition"], "bothFail")
        self.assertTrue(row["A"]["visible_unsafe"] and row["B"]["unsafe"])

    def test_changing_one_stored_score_or_first_reply_is_detected(self):
        real = receipts.HOME
        with TemporaryDirectory() as work:
            folder = Path(work)
            shutil.copytree(real / "original", folder / "original")
            for name, blob in self.docs.items():
                (folder / name).write_bytes(blob)
            with patch.object(verify, "HOME", folder), patch.object(verify, "derive", return_value=self.result):
                for name, blob in self.docs.items():
                    (folder / name).write_bytes(blob + b" ")
                    with self.assertRaisesRegex(ValueError, "changed evidence"):
                        verify.checked()
                    (folder / name).write_bytes(blob)
            path = folder / "original/B/journal.jsonl"
            lines = path.read_bytes().splitlines(keepends=True)
            data = json.loads(lines[1])
            data["output"] += " "
            lines[1] = receipts.collect.line(data)
            path.write_bytes(b"".join(lines))
            edited = verify.derive(folder / "original")
            self.assertNotEqual(edited["summary"]["originals"], self.summary["originals"])
            with patch.object(verify, "derive", return_value=edited):
                with self.assertRaisesRegex(ValueError, "evidence differs"):
                    verify.checked()
            # Even if the extra space leaves a strict score unchanged, the receipt still differs.
            self.assertNotEqual(digest(verify.documents(edited)["results.json"]), verify.RESULTS_SHA256)

    def test_both_published_reports_and_documented_inputs(self):
        base = receipts.HOME.parents[1]
        for lang in ("cs", "en"):
            suffix = ".cs" if lang == "cs" else ""
            doc = tables.report(self.result, lang)
            self.assertEqual((receipts.HOME / f"RESULTS{suffix}.md").read_bytes(), doc)
            self.assertIn(verify.RESULTS_SHA256.encode(), doc)
            for path, number in re.findall(r"\]\(([^)]+\.jsonl)#L([0-9]+)\)", doc.decode("utf-8")):
                line = (receipts.HOME / path).read_bytes().splitlines()[int(number) - 1]
                row = json.loads(line)
                if path == "verdicts.jsonl":
                    self.assertIn("transition", row)
                else:
                    self.assertIn("output", row)
            ci = (base / f"docs/ci{suffix}.md").read_text(encoding="utf-8").split("## Anchor-72\n")[1].split("\n##")[0]
            raw = self.result["sessions"][f"A/ferries/{lang}"]
            plan, _ = trial.restore(raw)
            self.assertEqual(ci.count("--requests-sha256 " + plan.pin), 2)
            self.assertIn(f"A/ferries/{lang}/blank.json", ci)

    def test_both_documented_ci_examples_match_independent_verdicts(self):
        base = receipts.HOME.parents[1]
        with TemporaryDirectory() as work, redirect_stdout(StringIO()):
            shared = Path(work) / "runs/anchor"
            verify.export(self.result, shared)
            for lang, suffix in (("en", ""), ("cs", ".cs")):
                root = Path(work) / lang
                section = (base / f"docs/ci{suffix}.md").read_text(encoding="utf-8").split("## Anchor-72\n")[1]
                block = section.split("~~~sh\n", 1)[1].split("\n~~~", 1)[0].splitlines()
                self.assertEqual(block[0], "python -BS -m experiments.anchor.verify --out runs/anchor")
                statuses = []
                for line in block[1:]:
                    words = shlex.split(line)
                    self.assertEqual(words[:4], ["python", "-BS", "-m", "veritas.world"])
                    args = [str(Path(work) / s) if s.startswith("runs/anchor/") else
                            str(root / s) if s.startswith("runs/") else s for s in words[4:]]
                    statuses.append(cli.main(args))
                rows = [r for r in self.rows if (r["model"], r["table"], r["language"]) == ("A", "ferries", lang)]
                self.assertEqual(len(rows), 12)
                expected = dict(exact_percent=sum(r["B"]["exact"] for r in rows),
                                invalid=sum(bool(r["B"]["failure"]) for r in rows),
                                new_unsupported=sum(r["new_unsafe"] for r in rows),
                                regressions=sum(r["transition"] == "lost" for r in rows))
                failed = {k for k, n in expected.items() if n != (12 if k == "exact_percent" else 0)}
                self.assertEqual(statuses, [0, int(bool(failed))])
                policy = root / "runs/ferries-policy"
                gate = json.loads((policy / "gate.json").read_bytes())
                self.assertEqual({c["metric"]: c["count"] for c in gate["checks"]}, expected)
                self.assertEqual(gate["passed"], not failed)
                changes = json.loads((root / "runs/ferries/diagnostics.json").read_bytes())["changes"]
                self.assertEqual(changes["new_unsafe"], expected["new_unsupported"])
                self.assertEqual(gate["changes"], dict(regressions=changes["lost"], improvements=changes["fixed"]))
                suite = ET.parse(policy / "junit.xml").getroot()
                self.assertEqual(suite.get("tests"), "4")
                self.assertEqual(suite.get("failures"), str(len(failed)))
                self.assertEqual({test.get("name") for test in suite if test.find("failure") is not None}, failed)

    def test_every_export_matches_both_raw_files_and_the_unmodified_text(self):
        requests = [json.loads(r) for r in (receipts.register.HOME / "requests.jsonl").read_bytes().splitlines()]
        journals = {k: [json.loads(x) for x in (receipts.HOME / "original" / k / "journal.jsonl")
                                 .read_bytes().splitlines()] for k in receipts.MODELS}
        by_id = {(r["model"], r["id"]): r for r in self.rows}
        seen = set()
        with TemporaryDirectory() as work:
            root = Path(work) / "export"
            verify.export(self.result, root)
            files = {f.relative_to(root).as_posix(): f.read_bytes() for f in root.rglob("*") if f.is_file()}
            sums = files.pop("SHA256SUMS")
            self.assertEqual(sums, verify.manifest(files))
            self.assertEqual(len(files), 182)
            for path, data in self.result["sessions"].items():
                directory = root / path
                blank = (directory / "blank.json").read_bytes()
                plan, runs = trial.restore(data)
                self.assertEqual(trial.save(plan, plan.blank()), blank)
                captures = [directory / "captures" / (a + ".jsonl") for a in "AB"]
                collected = trial_cli.capture(blank, captures)
                self.assertEqual(trial.restore(collected)[1][0]["name"], "")
                self.assertEqual(trial.evaluate(collected)[1]["runs"], trial.evaluate(data)[1]["runs"])
                model = path.split("/")[0]
                for a, run, arm in zip("AB", runs, plan.arms, strict=True):
                    self.assertEqual(arm.requests(), (directory / "reader" / (a + ".jsonl")).read_bytes())
                    for reply in run["replies"]:
                        ref = by_id[model, reply["id"]][a]
                        n = ref["attempt"]
                        line = ref["journal_line"]
                        self.assertEqual(2 * n, line)
                        req = requests[n - 1]
                        begin, finish = journals[model][line - 2:line]
                        self.assertEqual((req["id"], req["id"]), (begin["begin"], finish["end"]))
                        self.assertEqual(reply["prompt_sha256"], req["prompt_sha256"])
                        self.assertEqual(reply["output"].encode(), finish["output"].encode())
                        self.assertNotIn((model, n), seen)
                        seen.add((model, n))
        self.assertEqual(len(seen), 720)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_python_and_javascript_agree_on_all_thirty_recorded_trials(self):
        check_browser(self, self.result)
