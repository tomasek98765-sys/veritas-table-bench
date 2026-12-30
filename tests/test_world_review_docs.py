"""Follow the documented walkthrough offline, using the original 1.6 recordings only."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.verify_release import check_places
from veritas.world import engine, trial

ROOT = Path(__file__).resolve().parents[1]
FERRY = "runs/anchor/A/ferries"
COMMANDS = (
    "python -BS -m experiments.anchor.verify --out runs/anchor",
    f"python -BS -m veritas.world review {FERRY}/en/test.json --out runs/one",
    f"python -BS -m veritas.world review {FERRY}/en/test.json {FERRY}/cs/test.json --out runs/two",
    'python -BS -c "from pathlib import Path; from veritas.world.cli import main; '
    "raise SystemExit(main(['review', *sorted(map(str, Path('runs/anchor').glob('*/*/*/test.json'))), "
    "'--out', 'runs/whole']))\"",
    "python -BS -m veritas.world trial --table examples/review/places.csv --columns code place count unit "
    "--qualifier state --language en --mode all --reader local-01 --out runs/prepared",
)


class ReviewGuideTests(unittest.TestCase):
    def test_both_languages_teach_the_same_verified_offline_commands(self):
        for suffix in ("", ".cs"):
            doc = (ROOT / f"docs/review{suffix}.md").read_text(encoding="utf-8")
            self.assertEqual(tuple(line for line in doc.splitlines() if line.startswith("python ")), COMMANDS)
            for detail in ("14/360", "20/360", "1/180", "9/180", "13/180", "11/180",
                           "f08", "0 km", "**65**", "**33**", "**32**", "1.6"):
                self.assertIn(detail, doc)

    def test_replay_csv_and_matched_grid_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            relative = Path("examples/review/places.csv")
            (work / relative).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / relative, work / relative)
            # Never execute user-editable Markdown. The literal commands are checked separately.
            for command in COMMANDS:
                result = subprocess.run([sys.executable, *shlex.split(command)[1:]], cwd=work,
                                        env=dict(os.environ, PYTHONPATH=str(ROOT)),
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
                self.assertEqual(result.returncode, 0, (command, result.stdout[-500:], result.stderr[-500:]))
            dest = work / "runs"
            self.assertEqual(len(list((dest / "anchor").glob("*/*/*/test.json"))), 30)
            for sub, count in (("one", 12), ("two", 24), ("whole", 360)):
                report = dest / sub
                parts = ("review.cs.md", "review.json", "review.md")
                self.assertEqual({p.name for p in report.iterdir()}, {"SHA256SUMS", *parts})
                self.assertEqual((report / "SHA256SUMS").read_text(encoding="ascii"),
                                 "".join(f"{sha256((report / p).read_bytes()).hexdigest()}  {p}\n" for p in parts))
                data = json.loads((report / "review.json").read_bytes())
                paired = data["comparison"]
                self.assertEqual(paired["total"]["n"], count)
                for name in parts:
                    raw = (report / name).read_bytes().lower()
                    for marker in (b"smollm", b"qwen", b"ferries", b"th-538"):
                        self.assertNotIn(marker, raw)
            self.assertEqual((len(data["readers"]), len(data["cells"]), paired["selectors"]), (5, 30, 36))
            self.assertEqual(paired["total"], dict(n=360, a=14, b=20, gains=8, losses=2, net=6))
            self.assertEqual(paired["slices"]["language"]["cs"], dict(n=180, a=1, b=9, gains=8, losses=0, net=8))
            self.assertEqual(paired["slices"]["language"]["en"], dict(n=180, a=13, b=11, gains=0, losses=2, net=-2))
            self.assertEqual(paired["action"], "inspect")
            self.assertIn("mixed", paired["reasons"])
            for name, count in dict(new_unsupported=65, previously_visible=33, previously_unreadable=32,
                                    new_visible=32, resolved_to_invalid=10, new_wrong_source=32).items():
                self.assertEqual(paired["flags"][name], count)
            # This command prepares an empty test. It never requests or supplies a prediction.
            blank = (dest / "prepared" / "test.json").read_bytes()
            plan, runs = trial.restore(blank)
            self.assertEqual(len(plan.base.cases), 12)
            self.assertEqual(len(runs), 2)
            self.assertTrue(all(not r["replies"] and r["name"] == "local-01" for r in runs))
            self.assertEqual(engine.standard(plan.base.rows),
                             (ROOT / "experiments/places/aurora.csv").read_text(encoding="utf-8"))

    def test_pinned_design_and_all_evidence_files_are_checked_without_running_them(self):
        records = {p.relative_to(ROOT).as_posix(): p.read_bytes()
                   for p in (ROOT / "experiments/places").rglob("*")
                   if p.suffix in {".json", ".jsonl", ".csv", ".md", ".py", ".cjs"} or p.name == "SHA256SUMS"}
        example = "examples/review/places.csv"
        records[example] = (ROOT / example).read_bytes()
        check_places(records)
        with self.assertRaisesRegex(ValueError, "walkthrough CSV"):
            check_places({**records, example: b"another table"})
        self.assertEqual(len([n for n in records if n.endswith("/journal.jsonl")]), 3)
        for name in records.keys() - {example}:
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "Places-72"):
                    check_places({k: v for k, v in records.items() if k != name})
                with self.assertRaisesRegex(ValueError, "Places-72"):
                    check_places({**records, name: records[name] + b" "})
        for extra in ("more.jsonl", "original/L/retry.jsonl"):
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "Places-72"):
                check_places({**records, "experiments/places/" + extra: b"altered"})
        with self.assertRaisesRegex(ValueError, "preview"):
            check_places(records, design_only=True)
