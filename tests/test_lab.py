"""End-to-end tests for local rehearsals and data-only imports. No external model or human review."""

from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import assigned_example, assigned_reader, lab, lab_page, lab_project as project, lab_result as result
from tools import collection_links, return_check, verify_release
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from .test_key_review import decisions


def cli(*args, expected=0):
    log = StringIO()
    with redirect_stdout(log), redirect_stderr(log):
        try:
            status = lab.main(list(map(str, args)))
        except SystemExit as exc:
            status = exc.code
    if status != expected:
        raise AssertionError((expected, status, log.getvalue()))
    return log.getvalue()


def snapshot(root):
    return {f.relative_to(root).as_posix(): digest(f.read_bytes()) for f in root.rglob("*") if f.is_file()}


class Practice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.start, cls.registration = project.create(cls.root / "begin", practice=True)
        cls.paused = cls.root / "pause"
        shutil.copytree(cls.start.folder, cls.paused)
        paused = project.load(cls.paused, cls.start.sha256)
        sessions, outcome = result.collect(paused, cls.registration, limit=7)
        if outcome or [p.recorded for p in sessions] != [7, 7]:
            raise AssertionError("incorrect pause")
        cls.final = cls.root / "finish"
        shutil.copytree(cls.paused, cls.final)
        cls.options = ("--project", cls.final, "--sha256", cls.start.sha256)
        cls.finished = cli("resume", *cls.options, "--lang", "cs")
        cls.out = cls.final / "result"
        cls.pin = digest((cls.out / "result.json").read_bytes())

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name) / "copy"

    def test_exact_inputs_and_separate_assignments(self):
        a, b = [self.start.plan / name for name in project.POSITIONS]
        self.assertEqual(self.registration["questions"], 24)
        self.assertEqual(self.registration["language_pairs"]["pairs"], 12)
        for folder in (a, b):
            self.assertEqual(project.names(folder), {"Reader.zip", "assignment.json"})
            with ZipFile(folder / "Reader.zip") as packet:
                self.assertEqual(set(packet.namelist()), {"Reader/requests.jsonl", "Reader/TASK.txt",
                                                          "Reader/packet.json"})
                for line in packet.read("Reader/requests.jsonl").splitlines():
                    item = json.loads(line)
                    self.assertEqual(set(item), {"id", "prompt_sha256", "prompt"})
                    message = json.loads(item["prompt"].split("\n")[-2])
                    self.assertEqual(set(message), {"document", "rows", "questions"})
                    self.assertEqual(set(message["questions"][0]), {"doc", "lang", "question", "id"})
        self.assertEqual((a / "Reader.zip").read_bytes(), (b / "Reader.zip").read_bytes())
        self.assertNotEqual((a / "assignment.json").read_bytes(), (b / "assignment.json").read_bytes())
        self.assertNotIn(str(self.root), (self.start.folder / project.LOCK).read_text())

    def test_only_remaining_attempts_collected_and_correct_denominators(self):
        self.assertEqual(self.finished.count("24/24 nových 17"), 2)
        original = snapshot(self.paused)
        current = snapshot(self.final)
        for name, pin in original.items():
            if not name.endswith("/latest"):
                self.assertEqual(current[name], pin)
        runs = json.loads((self.out / "audit/study.json").read_bytes())["runs"]
        self.assertEqual([r["counts"]["passed"] for r in runs], [12, 24])
        self.assertEqual([r["counts"]["answer_passed"] for r in runs], [8, 8])
        self.assertEqual([r["counts"]["number_in_cited_row_but_failed"] for r in runs], [12, 0])
        self.assertEqual([r["counts"]["unsupported_number"] for r in runs], [12, 0])
        self.assertEqual(len([v for v in current if v.endswith(".reply")]), 48)
        self.assertIn(self.pin, self.finished)

    def test_verify_uses_only_saved_outcomes_and_all_files(self):
        before = snapshot(self.final)
        with patch.object(assigned_example, "respond", side_effect=AssertionError):
            text = cli("verify", *self.options, "--result-sha256", self.pin, "--fail-on", "regression")
        self.assertIn(self.pin, text)
        self.assertEqual(snapshot(self.final), before)
        files = json.loads((self.out / "result.json").read_bytes())["files"]
        observed = snapshot(self.out)
        del observed["result.json"]
        self.assertEqual(observed, files)

    def test_result_replacement_and_extra_files_are_detected(self):
        shutil.copytree(self.final, self.work)
        saved = self.work / "result"
        p = project.load(self.work, self.start.sha256)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            result.verify(p, saved, "0" * 64)
        (saved / "index.cs.html").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "index.cs.html"):
            result.verify(p, saved, self.pin)
        (saved / "extra").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            project.check_tree(self.out, saved)

    def test_reject_edited_attempt_even_when_saved_result_unchanged(self):
        shutil.copytree(self.final, self.work)
        p = project.load(self.work, self.start.sha256)
        entry = next((self.work / "reader-2/collection/attempts").glob("*.reply"))
        entry.write_bytes(entry.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            result.verify(p, p.results, self.pin)

    def test_pending_second_attempt_blocks_both_without_another_call(self):
        shutil.copytree(self.paused, self.work)
        p = project.load(self.work, self.start.sha256)
        a, work, options, _ = list(p.inputs(self.registration))[1]
        with self.assertRaises(InterruptedError):
            assigned_reader.run(a, work, self.interrupt, **options, resume=True, limit=1)
        sessions = result.inspect(p, self.registration)
        self.assertTrue(sessions[1].pending)
        before = snapshot(p.folder)
        with patch.object(assigned_example, "respond", side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, sessions[1].pending):
                result.collect(p, self.registration)
        self.assertEqual(snapshot(p.folder), before)

    @staticmethod
    def interrupt(_):
        raise InterruptedError

    def test_deleted_log_never_restarts_a_reader(self):
        shutil.copytree(self.paused, self.work)
        p = project.load(self.work, self.start.sha256)
        shutil.rmtree(self.work / "reader-2/collection")
        with patch.object(assigned_example, "respond", side_effect=AssertionError):
            with self.assertRaises((ValueError, OSError)):
                result.collect(p, self.registration)
        self.assertFalse((self.work / "reader-2/collection").exists())

    def test_exact_csv_suite_pin_and_scope_required(self):
        shutil.copytree(self.paused, self.work)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            project.load(self.work, "a" * 64)
        with self.assertRaisesRegex(ValueError, "scope"):
            project.load(self.work, self.start.sha256, additional=("new",))
        for name in ("source.csv", "suite/gold.jsonl", "suite/documents/custom.csv", "project.json"):
            file = self.work / name
            original = file.read_bytes()
            file.write_bytes(original + b"\n")
            with self.assertRaises(ValueError, msg=name):
                project.load(self.work, self.start.sha256)
            file.write_bytes(original)
        (self.work / "suite/unexpected").touch()
        with self.assertRaisesRegex(ValueError, "unexpected"):
            project.load(self.work, self.start.sha256)

    def test_standalone_pages_are_bilingual_script_free_and_local(self):
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            page = (self.out / f"index{suffix}.html").read_bytes()
            nav = collection_links.Navigation(page)
            self.assertEqual(nav.lang, lang)
            self.assertEqual(nav.scripts, 0)
            self.assertNotIn("Olše".encode(), page)
            self.assertIn((f"Pairs{suffix}.html", None), nav.links)
            self.assertIn(("audit/review.html", None), nav.links)
            for link, _ in nav.links:
                self.assertTrue((self.out / link).is_file())
                self.assertTrue((self.out / link).resolve().is_relative_to(self.out.resolve()))

    def test_system_metadata_is_escaped(self):
        audit = json.loads((self.out / "audit/study.json").read_bytes())
        paired = json.loads((self.out / "paired.json").read_bytes())
        audit["runs"][0]["manifest"]["system"]["provider"] = "<img onerror=alert(1)>"
        page = lab_page.render(audit, paired, self.start.sha256, False, "en")
        self.assertNotIn(b"<img", page)
        self.assertIn(b"&lt;img", page)
        self.assertEqual(collection_links.Navigation(page).scripts, 0)

    def test_invalid_cli_and_output_boundaries(self):
        cli("practice", "--limit", 0, "--out", self.work, expected=2)
        self.assertFalse(self.work.exists())
        cli("verify", *self.options, "--result", self.out, "--result-sha256", self.pin, expected=2)
        cli("score", *self.options, "--run", "a", "--run", "b", "--out", self.work, expected=2)
        self.assertFalse(self.work.exists())
        with self.assertRaises(ValueError):
            project.create(self.final, practice=True)
        with self.assertRaises(ValueError):
            result.collect(project.load(self.final, self.start.sha256), self.registration)
        with self.assertRaises(ValueError):
            project.separate(self.work / "a", [self.work])
        with self.assertRaises(ValueError):
            project.separate(self.work, [self.work / "a"])

    def test_protocol_rejects_malformed_and_oversized_csv_atomically(self):
        table = self.work.parent / "bad.csv"
        for data in (b"secret\n", b"id,label,value,unit\nL,x,1,g\n",
                     project.SAMPLE.replace(b"K-22", b"K-17"), b"x" * (project.MAX_TABLE + 1)):
            table.write_bytes(data)
            cli("practice", "--out", self.work, "--table", table, expected=2)
            self.assertFalse(self.work.exists())

    def test_launch_file_must_match_source_and_guides(self):
        files = {"Lab.py": b"approved"}
        source = {"tools/lab_entry.py": b"approved"}
        for name in ("lab", "lab_page", "lab_project", "lab_result"):
            source[f"tools/{name}.py"] = b"trusted"
        for suffix in ("", ".cs"):
            key = "guides/lab" + suffix + ".html"
            files["index" + suffix + ".html"] = f'href="{key}"'.encode()
            files[key] = b"Lab.py practice Lab.py verify"
        verify_release.check_lab(files, source)
        with self.assertRaises(ValueError):
            verify_release.check_lab({**files, "Lab.py": b"different"}, source)
        with self.assertRaises(ValueError):
            verify_release.check_lab({**files, "guides/lab.cs.html": b""}, source)


class Planned(unittest.TestCase):
    def test_registered_comparison_replays_external_returns_and_preserves_a_failed_gate(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            table, form, locked = root / "data.csv", root / "forms", root / "registration"
            table.write_bytes(b"id,label,value,unit\nL-888,Lime,18.1,kg\nL-999,Apricot,9,kg\nL-1000,Apple,10.8,kg\n")
            cli("review", "--table", table, "--out", form, "--lang", "cs")
            study = Study.create(suites(str(form / "suite")))
            review = root / "fixture.json"
            review.write_bytes(encoded(decisions(study)) + b"\n")
            args = ["plan", "--table", table, "--key-review", review, "--out", locked]
            runs = []
            for method in ("both", "id"):
                path = root / (method + ".json")
                path.write_bytes(encoded(example_system(method)) + b"\n")
                args.extend(["--system", path])
                runs.append(root / method)
            with patch.object(assigned_example, "respond", side_effect=AssertionError):
                cli(*args)
            pin = digest((locked / project.LOCK).read_bytes())
            p = project.load(locked, pin)
            with self.assertRaises(ValueError):
                list(p.inputs({}))
            for method, folder in zip(("both", "id"), runs, strict=True):
                folder.mkdir()
                example(study.packet, method).write(folder)
            out = root / "scores"
            params = ("--project", locked, "--sha256", pin)
            cli("score", *params, "--run", runs[1], "--run", runs[0], "--out", out, expected=2)
            self.assertFalse(out.exists())
            assignments = [p.plan / name for name in project.POSITIONS]
            receipts = [return_check.inspect(a, digest((a / "assignment.json").read_bytes()), run)[0]
                        for a, run in zip(assignments, runs, strict=True)]
            score = ("score", *params, "--run", runs[0], "--run", runs[1], "--out", out)
            cli(*score, "--return-sha256", receipts[0], expected=2)
            cli(*score, "--return-sha256", receipts[1], "--return-sha256", receipts[0], expected=2)
            self.assertFalse(out.exists())
            pins = ("--return-sha256", receipts[0], "--return-sha256", receipts[1])
            log = cli(*score, *pins, "--fail-on", "regression", expected=1)
            for name, receipt in zip(project.POSITIONS, receipts, strict=True):
                self.assertEqual(digest((out / "handoff" / (name + ".json")).read_bytes()), receipt)
            self.assertIn("Triggered regression", log)
            for folder in runs:
                shutil.rmtree(folder)
            rp = digest((out / result.LOCK).read_bytes())
            verify = ("verify", *params, "--result", out, "--result-sha256", rp)
            cli(*verify, "--return-sha256", receipts[0], "--return-sha256", "0" * 64, expected=2)
            text = cli(*verify, *pins, "--fail-on", "new-unsupported", expected=1)
            self.assertIn("Both operator digests match", text)
            self.assertIn(rp, cli(*verify))
            self.assertIn("Triggered new-unsupported", text)

    def test_external_plan_rejects_the_tutorial_even_after_a_value_edit(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            table = folder / "test.csv"
            table.write_bytes(project.SAMPLE.replace(b"12.5", b"42.5"))
            systems = [example_system(m) for m in project.METHODS]
            with self.assertRaisesRegex(ValueError, "overlap"):
                project.create(folder / "project", table=table, systems=systems)
            self.assertFalse((folder / "project").exists())


if __name__ == "__main__":
    unittest.main()
