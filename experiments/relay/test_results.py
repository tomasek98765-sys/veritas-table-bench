"""Replay the released records end to end. This suite never generates model outputs."""
from __future__ import annotations

import contextlib
from io import StringIO
import json
import re
import shlex
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.world import relay
from tools.world.portable import HERE, core, script_data
from veritas.protocol import digest
from veritas.world import cli, guided
from . import tables, verify
from .receipts import HOME, LANGS, LETTERS


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = verify.checked()

    def test_registration_receipts_and_markdown(self):
        parts = verify.documents(self.result)
        self.assertEqual(len(self.result["checksums"]), 21)
        self.assertEqual(digest(parts["results.json"]), verify.RESULTS_SHA256)
        self.assertEqual(len(self.result["verdicts"]), 96)
        for language, suffix in (("en", ""), ("cs", ".cs")):
            doc = (HOME / f"RESULTS{suffix}.md").read_text(encoding="utf-8")
            self.assertEqual(doc.count("<!-- relay:begin -->"), 1)
            self.assertEqual(doc.count("<!-- relay:end -->"), 1)
            self.assertIn(tables.render(self.result["summary"], language), doc)
            self.assertIn(verify.RESULTS_SHA256, doc)

    def test_report_permalinks_select_the_corresponding_journal_lines(self):
        host = "https://tomasek98765-sys.github.io/veritas-table-bench/"
        for language, suffix in (("en", ""), ("cs", ".cs")):
            doc = (HOME / f"RESULTS{suffix}.md").read_text(encoding="utf-8")
            selected = [line for line in doc.splitlines() if "[JSONL](original/" in line]
            self.assertGreaterEqual(len(selected), 2)
            for line in selected:
                label, = re.findall(r"\[([A-E]) · (CS|EN) · (r\d\d)\]", line)
                letter, code, key = label
                url = f"{host}?guide=relay&set={code.lower()}&case={key}#{language}"
                self.assertIn(f"]({url})", line)
                record, = [r for r in self.result["verdicts"]
                           if r["case"] == key and r["language"] == code.lower()]
                number = 2 * (record["number"] + 48 * LANGS.index(code.lower()))
                self.assertIn(f"[JSONL](original/{letter}/journal.jsonl#L{number})", line)
                passed = record["readers"][letter]["passed"]
                label = ("správně", "pass") if passed else ("chyba", "fail")
                self.assertIn(f"| {label[language == 'en']} |", line)

    def test_every_visible_answer_matches_its_original_line(self):
        originals = {k: (HOME / "original" / k / "journal.jsonl").read_bytes().splitlines() for k in LETTERS}
        for pos, lang in enumerate(LANGS):
            project, mode, runs = guided.restore(self.result["sessions"][lang])
            self.assertEqual((len(runs), mode), (5, "stress-all"))
            for n, request in enumerate(project.packet.records):
                index = pos * 48 + n
                item = self.result["verdicts"][index]
                self.assertEqual((item["id"], item["language"], item["number"]), (request["id"], lang, n + 1))
                for k, reader in zip(LETTERS, runs, strict=True):
                    self.assertEqual(reader["name"], self.result["summary"]["readers"][k])
                    incoming = json.loads(originals[k][2 * index])
                    outgoing = json.loads(originals[k][2 * index + 1])
                    reply = reader["replies"][n]
                    self.assertEqual(reply["prompt_sha256"], incoming["pin"])
                    self.assertEqual(reply["output"], outgoing["output"])
                    self.assertEqual(reply["id"], outgoing["end"])
                    self.assertEqual(reply["id"], request["id"])

    def test_independent_capture_files_and_documented_replay(self):
        plan = json.loads((HOME / "plan.json").read_bytes())
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()):
            target = Path(work) / "runs/relay"
            verify.export(self.result, target)
            manifest = (target / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(manifest), 16)
            for entry in manifest:
                pin, path = entry.split("  ")
                self.assertEqual(digest((target / path).read_bytes()), pin)
            with self.assertRaises(ValueError):
                verify.export(self.result, target)
            for lang in LANGS:
                reader = target / lang / "reader"
                self.assertEqual([p.name for p in reader.iterdir()], ["requests.jsonl"])
                self.assertEqual(digest((reader / "requests.jsonl").read_bytes()), plan["languages"][lang])
                data = self.result["sessions"][lang]
                self.assertEqual((target / f"Relay-48-{lang}.json").read_bytes(), data)
                _, _, runs = guided.restore(data)
                for k, run in zip(LETTERS, runs, strict=True):
                    captures = (target / lang / "captures" / f"{k}.jsonl").read_bytes().splitlines()
                    self.assertEqual([json.loads(r) for r in captures], run["replies"])
                suffix = ".cs" if lang == "cs" else ""
                doc = (HOME / f"RESULTS{suffix}.md").read_text(encoding="utf-8")
                example, = re.findall(r"~~~sh\n(.*?)\n~~~", doc, re.S)
                first, second = example.splitlines()
                self.assertEqual(first, "python -BS -m experiments.relay.verify --out runs/relay")
                tokens = shlex.split(second)
                self.assertEqual(tokens[:5], ["python", "-BS", "-m", "veritas.world", "guide"])
                args = [str(Path(work) / t) if t.startswith("runs/") else
                        str(HOME / "relays.csv") if t == "experiments/relay/relays.csv" else t for t in tokens[4:]]
                self.assertIn(plan["languages"][lang], args)
                self.assertEqual(cli.main(args), 0)
                output = Path(work) / "runs" / f"pair-{lang}"
                reviewed = json.loads((output / "metrics.json").read_bytes())
                report = json.loads((output / "report.json").read_bytes())
                for k, row in zip("AB", reviewed["runs"], strict=True):
                    original = self.result["summary"][lang]["models"][k]
                    self.assertEqual(row["scores"], original["scores"])
                    self.assertEqual(row["stability"], original["stability"])
                self.assertEqual(report["runs"], guided.evaluate(data)[1]["runs"][:2])

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_javascript_replays_every_verdict_and_rejects_modified_captures(self):
        body = core() + "\n"
        for name in ("insights.js", "relay_ui.js"):
            body += (HERE / name).read_text(encoding="utf-8") + "\n"
        body += "const RelayData=" + script_data(relay.pack(self.result["sessions"])) + ";\n"
        body += "const rows=" + script_data(self.result["verdicts"]) + ";\n"
        body += (Path(__file__).with_name("test_replay.cjs")).read_text(encoding="utf-8")
        check = subprocess.run(["node", "-"], input=body.encode(), capture_output=True, timeout=60)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace")[:1800])
        self.assertEqual(check.stdout.strip(), b"480 replies OK")
