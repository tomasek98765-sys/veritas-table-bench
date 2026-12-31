"""Exercise the examples printed in both start guides with no network or optional dependencies."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.studio import landing
from veritas.studio import webpage

ROOT = Path(__file__).resolve().parents[1]
# This list is also the command allowlist. Do not execute arbitrary input from a markdown file.
STEPS = [
    (0, "example rollback --out runs/original"),
    (1, "replay runs/original/case.json runs/original/trace.json --out runs/summary"),
    (0, "reduce runs/original/case.json runs/original/trace.json --policy amount-first --repeats 3 --out runs/small"),
    (0, "run runs/small/case.json --policy exact --out runs/checked --private-out runs/capture"),
    (0, "regression runs/small/case.json runs/small/trace.json "
        "--separate examples/studio/invoice-transfer.json --out runs/kit"),
    (0, "regression experiments/studio_preview/original/table-case.json experiments/studio_preview/original/table.json "
        "--separate examples/studio/table-transfer.json --out runs/first-citation"),
    (0, "table examples/studio/prices.csv --selector label --match Aloe --proof one --exclude P1 --out runs/prices"),
    (1, "assess runs/prices/case.json --manual examples/studio/wrong-source.json examples/studio/correct-source.json "
        "--out runs/shared --private-out runs/detail"),
]


class Start(unittest.TestCase):
    def test_examples_are_in_both_guides(self):
        for suffix, total in (("", 6), (".cs", 8)):
            text = (ROOT / f"docs/studio{suffix}.md").read_text(encoding="utf-8")
            lines = re.findall(r"^python (?:-BS )?-m veritas\.studio (.+)$", text, re.MULTILINE)
            self.assertEqual(lines, [args for _, args in STEPS[:total]], suffix)
            for path in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
                if not path.startswith("https:"):
                    self.assertTrue((ROOT / "docs" / path).is_file(), path)
            for kit in ("kit", "first-citation"):
                self.assertIn(f"cd runs/{kit}\npython -BS -m unittest -v test_regression", text)

    def test_studio_links_and_local_launch(self):
        for suffix in ("", ".cs"):
            path = f"docs/studio{suffix}.md"
            self.assertIn(f"]({path})", (ROOT / f"README{suffix}.md").read_text(encoding="utf-8"))
            self.assertIn("python -BS -m veritas.studio.webpage ../Studio.html",
                          (ROOT / path).read_text(encoding="utf-8"))
        sources = [*ROOT.glob("docs/studio*.md"), *ROOT.glob("experiments/bench20/*.md"),
                   *ROOT.glob("experiments/studio_preview/*.md")]
        for doc in sources:
            for href in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
                if href.startswith("https:"):
                    continue
                target = (doc.parent / href).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc.name, href))

    def test_in_an_empty_copy(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            for name in ("examples/studio", "experiments/studio_preview/original", "veritas"):
                shutil.copytree(ROOT / name, base / name, ignore=shutil.ignore_patterns("__pycache__"))
            generated = base / "Studio.html"
            # Run the same command with the destination inside the disposable checkout.
            result = subprocess.run([sys.executable, "-EBS", "-m", "veritas.studio.webpage", generated.name],
                                    cwd=base, capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(generated.read_bytes(), webpage.build())
            for status, command in STEPS:
                result = subprocess.run([sys.executable, "-EBS", "-m", "veritas.studio", *command.split()],
                                        cwd=base, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, status, (command, result.stderr))
            for kit in ("kit", "first-citation"):
                result = subprocess.run([sys.executable, "-EBS", "-m", "unittest", "-v", "test_regression"],
                                        cwd=base / "runs" / kit, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"Ran 3 tests", result.stderr)
                self.assertNotIn(b"skipped", result.stderr)
            for path in ("summary/report.html", "shared/report.html", "detail/001/result.json"):
                self.assertTrue((base / "runs" / path).is_file(), path)
            scores = json.loads((base / "runs/shared/summary.json").read_bytes())
            self.assertEqual([r["citations_ok"] for r in scores["rows"]], [False, True])
            self.assertTrue(all(r["value_ok"] and r["unit_ok"] for r in scores["rows"]))

    def test_local_routes_from_both_pages(self):
        labels = webpage.labels()
        for code in landing.PAGES:
            html = landing.page(code).decode("utf-8")
            self.assertNotRegex(html, "(?i)<(?:script|iframe|base|object|img|link)\\b")
            self.assertNotIn("https:", html)
            self.assertIn("default-src 'none'", html)
            for lang in webpage.LOCALES:
                self.assertIn(f'href="{landing.APP}#{lang}"', html)
            self.assertIn(f'href="tryout/OBSERVER.html#{code}"', html)
            self.assertIn(f'href="tryout/{landing.PARTICIPANT}.zip" download', html)
            for mode in ("agent/rollback", "studio", "compare", "benchmark"):
                self.assertIn(f'href="{landing.APP}#{code}/{mode}"', html)
            guide = (ROOT / f"tools/studio/START-{code.upper()}.txt").read_text(encoding="utf-8")
            for key in ("nav_agent", "nav_studio", "nav_compare", "fix", "answer_trap", "save_project", "share"):
                self.assertIn(labels[code][key], guide, key)


if __name__ == "__main__":
    unittest.main()
