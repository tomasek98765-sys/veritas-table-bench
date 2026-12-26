"""Verify the documented workflow and sources without trusting a packaged executable."""

from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import queue_app, queue_demo, verify_release
from veritas.review import review_queue
from veritas.protocol import digest

ROOT = Path(__file__).resolve().parents[1]


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, files = queue_demo.review()
        cls.files = {"review/" + k: v for k, v in files.items()}
        for suffix, lang in (("", "en"), (".cs", "cs")):
            path = "guides/queue" + suffix + ".html"
            cls.files[path] = f'<html lang="{lang}">'.encode()
            cls.files["index"+suffix+".html"] = f'<a href="{path}">'.encode()
        cls.source = {p: (ROOT / p).read_bytes() for p in queue_app.parts() if p != "__main__.py"}
        cls.source["veritas/review/excluded_rows.json"] = (ROOT / "veritas/review/excluded_rows.json").read_bytes()

    def test_published_comparison_matches_both_guides(self):
        for suffix in ("", ".cs"):
            guide = (ROOT / f"docs/queue{suffix}.md").read_text(encoding="utf-8")
            self.assertIn(self.info["plan_sha256"], guide)
            self.assertIn(self.info["readers"]["gru"]["profile"]["queue_sha256"], guide)
            for name, display in (("gru","GRU"), ("window","Window 6")):
                for step, mode in enumerate(("whole", "profile"), 1):
                    trial = self.info["readers"][name][mode]
                    text = (f"| {display} · {step} | {trial['findings']} | {trial['aside']} | {trial['review']} | "
                            f"{trial['caught']} / {trial['front']} | {trial['by_id']} | {trial['missed']} |")
                    self.assertIn(text, guide)
                    path = f"review/{name}/{mode}/queue.json"
                    self.assertEqual(digest(self.files[path]), trial["queue_sha256"])
                    self.assertFalse(json.loads(self.files[path])["reference_used"])

    def test_single_case_in_the_guide_is_in_the_first_group(self):
        import contextlib
        from io import StringIO
        guide = (ROOT / "docs/queue.md").read_text(encoding="utf-8")
        args, = re.findall(r"^python -BS -m veritas\.review (inspect .+)$", guide, re.M)
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()):
            params = args.split()
            for flag in ("--packet","--profile","--run"):
                i = params.index(flag)+1
                params[i] = str(ROOT / params[i])
            params[-1] = str(Path(work) / "one")
            self.assertEqual(review_queue.main(params), 0)
            private = json.loads((Path(params[-1]) / "private-record.json").read_bytes())
            self.assertEqual(private["decision"]["rank"], 1)
            self.assertEqual(private["decision"]["group"], "unknown_to_review")

    def test_source_application_and_language_guides_must_agree(self):
        verify_release.check_queue(self.files, self.source)
        for key in ("review/gru/whole/queue.json", "review/positions.jsonl",
                    "guides/queue.cs.html", "review/exclusions.json"):
            with self.assertRaises(ValueError):
                verify_release.check_queue(dict(self.files, **{key: b""}), self.source)
        for name in ("__main__.py", "veritas/territories.py", "veritas/review/queue_rules.py", "extra.py"):
            packet = BytesIO()
            with ZipFile(packet, "w") as archive:
                for path, body in dict(queue_app.parts(), **{name:b"# changed"}).items():
                    archive.writestr(path, body)
            with self.assertRaises(ValueError):
                verify_release.check_queue(dict(self.files, **{"review/"+queue_app.PROGRAM:packet.getvalue()}),
                                           self.source)
