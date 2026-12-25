"""Exercise both extracted ZIPs without imports from the source checkout."""

from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import assign, package_operator as kit, territories
from veritas.protocol import Study, digest, encoded, suites
from veritas.study import example, example_system
from veritas import study_plan
from veritas.study_metrics import score
from veritas.submission import Submission
from veritas.territories import CREDIT, REFERENCES


class OperatorPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.out = cls.root / "Balíčky"
        kit.build(cls.out)
        cls.study = territories.prepare(cls.root / "original")
        cls.plan = cls.root / "plan"
        cls.plan.mkdir()
        cls.dev = [Study.create(suites("all")).references_sha256]
        cls.rules = [example_system("both"), example_system("id")]
        plan = study_plan.create(cls.study, cls.rules, cls.dev, None)
        cls.fingerprint = study_plan.write(cls.plan, plan)
        cls.plan = cls.plan / "plan.json"

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / "Nová zkouška"
        self.work.mkdir()

    def extract(self, name, target=None):
        folder = target or self.work
        with ZipFile(self.out / f"{name}.zip") as archive:
            archive.extractall(folder)
        return folder / name

    def cli(self, folder, *args, expected=0):
        result = subprocess.run([sys.executable, "-EBS", "-X", "utf8", *args],
                                cwd=folder, capture_output=True, timeout=45)
        self.assertEqual(result.returncode, expected, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode()

    def test_no_suites_reference_fingerprints_or_private_plan_in_runtime(self):
        path = self.extract(kit.OPERATOR)
        names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
        required = {"tools/__init__.py", "tools/assigned_reader.py", "tools/batch_input.py", "README.md", "README.cs.md",
                    "BATCH.md", "BATCH.cs.md", "OPEN-ME.txt", "SHA256SUMS", "LICENSE"}
        modules = ("__init__ baselines batches cli data datasets ingest packets prompts protocol "
                   "reader report scoring study_files study_zip submission territories").split()
        self.assertEqual(names, required | {f"veritas/{p}.py" for p in modules})
        for name in names:
            content = (path / name).read_bytes()
            self.assertNotIn(REFERENCES.encode(), content)
            self.assertNotIn(self.fingerprint.encode(), content)
            self.assertNotRegex(content, rb"q-[a-f0-9]{24}")
            self.assertNotIn(b"CZ0324", content)
            self.assertNotIn(b"DP11-120", content)
            self.assertNotIn(str(self.root).encode(), content)
        self.assertIn("--system", self.cli(path, "-m", "tools.assigned_reader", "--help"))
        self.assertIn("--assignment-sha256", self.cli(path, "-m", "tools.batch_input", "--help"))

    def test_practice_includes_only_one_fixed_task_outside_the_runtime(self):
        path = self.extract(kit.DEMO)
        extra = set(p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()) - set(kit.runtime())
        self.assertEqual(extra, {"tools/assigned_example.py", "tools/assignment_demo.py",
                                 "practice/Reader.zip", "practice/assignment.json", "practice-sha256.txt",
                                 "DATA.txt", "SHA256SUMS"})
        self.assertEqual(self.fingerprint, kit.PRACTICE_PLAN)
        self.assertEqual((path / "DATA.txt").read_bytes(), CREDIT.lstrip().encode())
        self.assertEqual((path / "practice/Reader.zip").read_bytes(),
                         (self.root / "original/Territories-80.zip").read_bytes())
        raw = (path / "practice/assignment.json").read_bytes()
        self.assertEqual(digest(raw), (path / "practice-sha256.txt").read_text().strip())
        self.assertNotIn(b"ID only", raw)
        with ZipFile(BytesIO((path / "practice/Reader.zip").read_bytes())) as z:
            self.assertEqual(sorted(z.namelist()), ["Reader/TASK.txt", "Reader/packet.json", "Reader/requests.jsonl"])
            self.assertIn(CREDIT.encode(), z.read("Reader/TASK.txt"))

    def test_batch_extension_does_not_change_frozen_operator_or_practice(self):
        baseline = kit.runtime()
        inventory = {name: digest(raw) for name, raw in baseline.items()}
        self.assertEqual(digest(encoded(inventory)),
                         "63ff865671cb19d8b15a1c1ab39fa476ca9eb8906e2f2e43f1769ace65d0be71")
        runtime = kit.operator_runtime()
        extra = {"tools/batch_input.py", "BATCH.md", "BATCH.cs.md"}
        self.assertEqual(set(runtime) - set(baseline), extra)
        self.assertEqual({name for name in baseline if runtime[name] != baseline[name]}, {"OPEN-ME.txt"})
        self.assertTrue(runtime["OPEN-ME.txt"].startswith(baseline["OPEN-ME.txt"]))
        demo = self.extract(kit.DEMO)
        self.assertFalse(any((demo / name).exists() for name in extra))

    def test_both_languages_run_the_exact_practice_commands_once(self):
        folder = self.extract(kit.DEMO)
        commands = re.findall(r"^python -BS -m tools\.assignment_demo(.*)$",
                              (folder / "OPEN-ME.txt").read_text(encoding="utf-8"), re.M)
        self.assertEqual(commands, ["", " --cs"])
        for name, extra in zip(("practice-run", "České pokusy"), commands, strict=True):
            args = ["-m", "tools.assignment_demo", *extra.split()]
            if extra:
                args.extend(["--work", name])
            text = self.cli(folder, *args)
            self.assertIn("73", text)
            self.assertIn("80 pokusů" if extra else "80 attempts", text)
            submission = folder / name / "collection/submission"
            result = Submission.load(self.study.packet, submission)
            self.assertEqual(result.bytes(), example(self.study.packet, "both").bytes())
            before = (submission / "responses.jsonl").read_bytes()
            self.cli(folder, *args, expected=2)
            self.assertEqual((submission / "responses.jsonl").read_bytes(), before)
        (folder / "practice-sha256.txt").write_bytes(b"0" * 64 + b"\n")
        self.cli(folder, "-m", "tools.assignment_demo", "--work", "different", expected=2)
        self.assertFalse((folder / "different").exists())

    def test_both_documented_adapters_work_in_isolated_runtime(self):
        collected = []
        for index, lang in enumerate(("", ".cs"), 1):
            parent = self.work / str(index)
            folder = self.extract(kit.OPERATOR, parent)
            task = parent / "task"
            fingerprint = assign.issue(self.study, self.plan, self.fingerprint, index, task, disjoint_from=("all",))
            (parent / "system.json").write_bytes(encoded(self.rules[index - 1]))
            text = (folder / ("README" + lang + ".md")).read_text(encoding="utf-8")
            other = "README.md" if lang else "README.cs.md"
            self.assertIn("](" + other + ")", text)
            command, = re.findall(r"^python -BS (.+)$", text, re.M)
            check = command.replace("EXPECTED_DIGEST", fingerprint).split()
            self.assertIn("No reader called", self.cli(folder, *check))
            self.assertFalse((parent / "private-run").exists())
            snippet, = re.findall(r"~~~python\n(.+?)\n~~~", text, re.S)
            (folder / "collect.py").write_text(snippet.replace("EXPECTED_DIGEST", fingerprint), encoding="utf-8")
            # The isolated local rule has no access to any evaluator answers.
            (folder / "trial.py").write_text(
                "from collect import first, continue_run, settings\n"
                "from pathlib import Path\n"
                "from veritas.baselines import predict\n"
                "import sys, json\n"
                "def callback(prompt):\n"
                "    data = json.loads(prompt.splitlines()[-1])\n"
                "    q, = data['questions']\n"
                "    reply = predict(q, data['rows'], use_label=settings['parameters']['method'] == 'both')\n"
                "    return json.dumps(reply, sort_keys=True, ensure_ascii=False, separators=(',', ':'))\n"
                "start = first(callback)\n"
                "end = continue_run(callback)\n"
                "assert start.recorded == 1 and end.added == 79\n"
                "for name, module in sys.modules.items():\n"
                "    if name.startswith(('tools', 'veritas')):\n"
                "        assert Path(module.__file__).resolve().is_relative_to(Path.cwd().resolve())\n"
                "print('read 80')\n", encoding="utf-8")
            self.assertIn("read 80", self.cli(folder, "trial.py"))
            self.assertIn("80/80", self.cli(folder, *check, "--inspect", "../private-run"))
            submission = parent / "private-run/collection/submission"
            run = Submission.load(self.study.packet, submission)
            reference = example(self.study.packet, ("both", "id")[index - 1])
            self.assertEqual(run.bytes(), reference.bytes())
            collected.append(run)
        receipt, _ = study_plan.verify(self.plan, self.fingerprint, self.study, self.dev, None, collected)
        self.assertEqual(receipt["sha256"], kit.PRACTICE_PLAN)
        report, _ = score(self.study, collected)
        self.assertEqual([r["counts"]["passed"] for r in report["runs"]], [32, 16])
        self.assertEqual([r["counts"]["unsupported_number"] for r in report["runs"]], [0, 16])
        with self.assertRaisesRegex(ValueError, "position"):
            study_plan.verify(self.plan, self.fingerprint, self.study, self.dev, None, collected[::-1])

    def test_reproducible_inventories_and_non_overwrite(self):
        other = self.work / "again"
        kit.build(other)
        manifest = (self.out / "SHA256SUMS").read_bytes()
        self.assertEqual(manifest, (other / "SHA256SUMS").read_bytes())
        for line in manifest.decode().splitlines():
            fingerprint, name = line.split("  ")
            self.assertEqual(digest((other / name).read_bytes()), fingerprint)
            self.assertEqual((self.out / name).read_bytes(), (other / name).read_bytes())
            with ZipFile(other / name) as archive:
                root = Path(name).stem + "/"
                sums = archive.read(root + "SHA256SUMS").decode().splitlines()
                self.assertEqual(len(sums), len(archive.infolist()) - 1)
                for item in sums:
                    checksum, member = item.split("  ")
                    self.assertEqual(checksum, digest(archive.read(root + member)))
        with self.assertRaisesRegex(ValueError, "already exists"):
            kit.build(other)
        self.assertEqual(manifest, (other / "SHA256SUMS").read_bytes())

    def test_another_plan_cannot_be_disguised_as_the_packaged_exercise(self):
        folder = self.extract(kit.DEMO)
        single = self.work / "alternative"
        single.mkdir()
        fingerprint = study_plan.write(single, study_plan.create(self.study, self.rules[:1], self.dev, None))
        expected = assign.issue(self.study, single / "plan.json", fingerprint, 1,
                                single / "other", disjoint_from=("all",))
        shutil.copyfile(single / "other/assignment.json", folder / "practice/assignment.json")
        (folder / "practice-sha256.txt").write_text(expected, encoding="ascii")
        self.cli(folder, "-m", "tools.assignment_demo", expected=2)
        self.assertFalse((folder / "practice-run").exists())
