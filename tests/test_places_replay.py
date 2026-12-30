"""Verify every public Places trial and its independent JS replay, without a model."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from experiments.places import collect, register, replay, report, verify
from tools.world import anchor, places, portable
from veritas.world import trial_cli

ROOT = register.HOME
RECORDS = {"original/" + k for k in replay.ORIGINALS} | {"results.json", "verdicts.jsonl"}


def copy_records(folder):
    for name in sorted(RECORDS | {"SHA256SUMS"}):
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)


class PlacesReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = replay.checked()
        cls.summary = cls.result["summary"]
        cls.rows = cls.result["verdicts"]

    def test_offline_export_matches_the_registered_evaluator_byte_for_byte(self):
        parts = verify.documents(replay.reconstruct(ROOT / "original"))
        self.assertEqual(len([s for s in parts if s.endswith("/test.json")]), 18)
        public = {key: data for key, data in parts.items() if key in RECORDS}
        self.assertEqual(set(public), RECORDS)
        self.assertEqual(len(RECORDS), 9)
        self.assertEqual((ROOT / "SHA256SUMS").read_bytes(), trial_cli.inventory(public))
        self.assertEqual(sha256(public["results.json"]).hexdigest(), replay.RESULTS_SHA256)
        self.assertTrue(all((ROOT / name).read_bytes() == value for name, value in public.items()))
        self.assertEqual(self.summary["evidence"]["completed"], dict(S=144, M=144, L=144))
        self.assertEqual(self.summary["evidence"]["observation"]["revision"], replay.REGISTRATION)
        with tempfile.TemporaryDirectory() as work:
            out = Path(work) / "study"
            run = [sys.executable, "-BS", "-m", "experiments.places.replay", "--out", str(out)]
            first = subprocess.run(run, capture_output=True, timeout=90, cwd=ROOT.parents[1])
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn(replay.RESULTS_SHA256.encode(), first.stdout)
            self.assertIn(self.summary["decision"]["next_step"].encode(), first.stdout)
            again = subprocess.run(run, capture_output=True, timeout=90, cwd=ROOT.parents[1])
            self.assertEqual(again.returncode, 2)
            self.assertNotIn(b"Verified", again.stdout)
            self.assertNotIn(b"Traceback", again.stderr)
            actual = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file()}
            self.assertEqual(actual, {**parts, "SHA256SUMS": trial_cli.inventory(parts)})

    def test_nested_study_output_is_private_atomic_and_confined(self):
        parts = {"tests/S/aurora/cs/test.json": b"{}",
                 "tests/S/aurora/en/test.json": b"{}",
                 "original/S/journal.jsonl": b""}
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            out = folder / "first"
            trial_cli.deliver(out, parts)
            self.assertEqual((out / "SHA256SUMS").read_bytes(), trial_cli.inventory(parts))
            for name, body in parts.items():
                self.assertEqual((out / name).read_bytes(), body)
            if os.name == "posix":
                for path in [out, *out.rglob("*")]:
                    self.assertEqual(path.stat().st_mode & 0o077, 0)
            for unsafe in ("../escape", "tests/S/../../escape", str(folder / "escape")):
                with self.assertRaises(ValueError):
                    trial_cli.deliver(folder / "blocked", {**parts, unsafe: b""})
                self.assertEqual(list(folder.iterdir()), [out])

    def test_no_missing_or_duplicate_files_and_no_silent_repair(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            copy_records(folder)
            original = folder / "original"
            self.assertEqual(set(replay.originals(original)), replay.ORIGINALS)
            for name in ("extra.json", "M/another.jsonl"):
                path = original / name
                path.touch()
                with self.assertRaises(ValueError):
                    replay.originals(original)
                path.unlink()
            for name in replay.ORIGINALS:
                path = original / name
                data = path.read_bytes()
                path.unlink()
                with self.subTest(name=name), self.assertRaises(ValueError):
                    replay.originals(original)
                path.write_bytes(data)
            pending = original / "L/journal.jsonl"
            lines = pending.read_bytes().splitlines(keepends=True)
            pending.write_bytes(b"".join(lines[:-1]))
            with self.assertRaisesRegex(ValueError, "incomplete"):
                replay.reconstruct(original)
            pending.write_bytes(b"".join(lines[2:4] + lines[:2] + lines[4:]))
            with self.assertRaises(ValueError):
                replay.reconstruct(original)

    def test_different_registration_forged_outputs_or_replaced_checksums_fail_closed(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            copy_records(folder)
            marker = folder / "original/observation.json"
            record = json.loads(marker.read_bytes())
            for key, value in (("revision", "d" * 40), ("observed", "2026-01-01T00:00:00+00:00")):
                marker.write_bytes(collect.line({**record, key: value}))
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "registration"):
                    replay.reconstruct(folder / "original")
            marker.write_bytes(collect.line(record))
            for name in ("results.json", "verdicts.jsonl", "SHA256SUMS", "original/M/journal.jsonl"):
                path = folder / name
                if name.endswith("/journal.jsonl"):
                    records = [json.loads(v) for v in path.read_bytes().splitlines()]
                    records[-1]["output"] += " "
                    path.write_bytes(b"".join(map(collect.line, records)))
                    (folder / "SHA256SUMS").write_bytes(trial_cli.inventory(
                        {n: (folder / n).read_bytes() for n in RECORDS}))
                else:
                    path.write_bytes(path.read_bytes() + b"\n")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    replay.checked(folder, out=folder / "rejected")
                self.assertFalse((folder / "rejected").exists())
                self.assertEqual(set(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()),
                                 RECORDS | {"SHA256SUMS"})
                copy_records(folder)

    def test_inputs_links_models_and_display_labels_keep_their_own_identity(self):
        packed = places.pack(self.result)
        self.assertEqual(packed["order"], ["S", "M", "L"])
        self.assertEqual(packed["tables"], ["aurora", "clayton", "ward"])
        self.assertEqual(packed["ties"], dict(aurora="a12", clayton="c12", ward="w05"))
        self.assertEqual(packed["comparison"], self.result["review"]["comparison"])
        self.assertEqual(packed["comparison"]["total"]["n"], 216)
        self.assertEqual(len(self.rows), 216)
        self.assertEqual(len(self.result["sessions"]), 18)
        self.assertEqual(len(set(places.ROUTES.values())), 3)
        self.assertFalse(set(places.ROUTES.values()) & set(anchor.ROUTES.values()))
        for i, code in enumerate(packed["order"], 1):
            values = packed["comparison"]["slices"]["reader"][f"R{i}"]
            name = collect.MODELS[code][0]
            self.assertEqual(packed["readers"][code], name)
            group = self.summary["groups"]["model"][name]
            self.assertEqual([values["a"], values["b"]], [group[k]["exact"][0] for k in "AB"])
            for arm in "AB":
                attempts = [r[arm]["attempt"] for r in self.rows if r["model"] == name]
                self.assertEqual(len(set(attempts)), 72)
            self.assertEqual(sorted(r[k]["attempt"] for r in self.rows if r["model"] == name for k in "AB"),
                             list(range(1, 145)))
        broken = deepcopy(self.result)
        broken["sessions"]["S/aurora/en"] = broken["sessions"]["M/aurora/en"]
        with self.assertRaises(ValueError):
            places.pack(broken)
        broken = deepcopy(self.result)
        broken["review"]["comparison"]["total"]["a"] += 1
        with self.assertRaises(ValueError):
            places.pack(broken)

    def test_every_example_opens_both_original_lines_and_the_matching_verdict(self):
        examples = list(report.examples(self.rows))
        self.assertTrue(set(register.TABLES) <= {kind for kind, _, _ in examples})
        self.assertEqual(len(examples), len({n for _, n, _ in examples}))
        for lang, name in (("cs", "RESULTS.cs.md"), ("en", "RESULTS.md")):
            contents = report.generate(self.result, lang)
            self.assertEqual(contents, (ROOT / name).read_bytes())
            text = contents.decode()
            for literal in (replay.REGISTRATION, replay.RESULTS_SHA256, "216", "432", "Q4_K_M"):
                self.assertIn(literal, text)
            self.assertEqual(text.count("](verdicts.jsonl#L"), len(examples))
            for _, n, r in examples:
                self.assertEqual(self.rows[n - 1], r)
                self.assertIn(f"](verdicts.jsonl#L{n})", text)
                self.assertIn(report.link(r, lang), text)
                model = report.CODES[r["model"]]
                sub = f"original/{model}/journal.jsonl"
                raw = (ROOT / sub).read_bytes().splitlines()
                for arm in "AB":
                    line = r[arm]["journal_line"]
                    self.assertIn(f"]({sub}#L{line})", text)
                    self.assertEqual(json.loads(raw[line - 1])["end"], r[arm]["ticket"])

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_aurora_example_in_the_guides_matches_the_first_two_answers(self):
        pair, = (r for r in self.rows if r["model"] == "Qwen3 8B" and r["table"] == "aurora"
                 and r["case"] == "a09" and r["language"] == "cs")
        self.assertEqual(pair["transition"], "fixed")
        self.assertEqual(pair["A"]["errors"], ["bad_citations"])
        self.assertEqual(pair["B"]["errors"], [])
        journal = (ROOT / "original/L/journal.jsonl").read_bytes().splitlines()
        key = (ROOT / "reference.jsonl").read_bytes().splitlines()
        for arm, line in (("A", 82), ("B", 142)):
            record = json.loads(journal[line - 1])
            target = json.loads(key[line // 2 - 1])
            self.assertEqual(record["end"], target["id"])
            self.assertEqual(pair[arm]["journal_line"], line)
            self.assertEqual(pair[arm]["ticket"], target["id"])
            self.assertEqual(target["query"], {"id": "2702872", "label": "Aurora city (Minnesota)"})
            self.assertEqual(target["expected"]["citations"], ["2702872"])
            answer = json.loads(record["output"])
            self.assertEqual((answer["value"], answer["unit"]), ("1643", "people"))
            self.assertEqual(answer["citations"], ["2702872", "4804672"] if arm == "A" else ["2702872"])
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            root = ROOT.parents[1]
            link = report.link(pair, lang)
            for path in (root / f"README{suffix}.md", root / f"docs/research{suffix}.md"):
                self.assertEqual(path.read_text(encoding="utf-8").count(link), 1)
            guide = (root / f"docs/research{suffix}.md").read_text(encoding="utf-8")
            for name in ("original/L/journal.jsonl#L82", "original/L/journal.jsonl#L142",
                         "reference.jsonl#L41"):
                self.assertIn(f"(../experiments/places/{name})", guide)

    def test_all_432_replies_in_the_independent_browser_evaluator(self):
        script = portable.core() + "\n"
        for name, block in (("AnchorData", anchor.build()), ("PlacesData", places.pack(self.result))):
            script += "const " + name + "=" + portable.script_data(block) + ";\n"
        for name in ("insights.js", "anchor_ui.js"):
            script += (portable.HERE / name).read_text(encoding="utf-8") + "\n"
        script += (ROOT / "check_browser.cjs").read_text(encoding="utf-8")
        check = subprocess.run(["node", "-"], input=script.encode(), capture_output=True, timeout=90)
        self.assertEqual(check.returncode, 0, check.stderr[:1000])
        data = json.loads(check.stdout)
        self.assertEqual(data["tests"], self.summary["sessions"])
        full = {}
        for r in self.rows:
            key = "/".join([report.CODES[r["model"]], r["table"], r["language"], r["case"]])
            full[key] = [r["id"], r["A"]["exact"], r["B"]["exact"], r["new_unsafe"], r["resolved_unsafe"]]
        self.assertEqual(data["cases"], full)
