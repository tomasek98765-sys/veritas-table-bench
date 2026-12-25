"""Public-only review sheets and round trips. No actual reviewer participated."""

from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import territories
from tools.collection_links import Navigation
from tools.key_review import compare, questions
from tools.key_sheet import render
from veritas.protocol import Requests, Study, encoded, suites
from .test_key_review import ASK, command, make, decisions

ROOT = Path(__file__).resolve().parents[1]
SIGNAL = ROOT / "experiments" / "signal48" / "frozen"


class ReviewSheet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "review.html"

    def test_packet_only_no_queries_and_lang_independent(self):
        one = make(self.root / "first")
        other = make(self.root / "second", label="East")
        self.assertNotEqual(one.references_sha256, other.references_sha256)
        packet = self.root / "reader.zip"
        one.packet.write_zip(packet)
        with patch("tools.key_review.suites", side_effect=AssertionError("read the key")):
            command("prepare", "--packet", packet, "--requests-sha256", one.packet.sha256, "--out", self.path)
        result = self.path.read_bytes()
        expected = questions(other.packet)
        self.assertEqual(render(expected), result)
        self.assertNotIn(b"private-name-455", result)
        self.assertNotIn(b'"query":', result)
        self.assertNotIn(one.references_sha256.encode(), result)
        for lang in ("cs", "en"):
            page = render(expected, lang)
            nav = Navigation(page)
            self.assertEqual((nav.lang, nav.links, nav.scripts), (lang, [], 2))
            raw = page.split(b'type="application/json">')[1].split(b"</script>")[0]
            self.assertEqual(json.loads(raw), expected)
        self.assertFalse(any(frag in result for frag in (b".innerHTML", b"fetch(", b"localStorage",
                                                        b"XMLHttpRequest", b"sessionStorage", b"document.cookie")))

    def test_trust_boundaries_exclusive_output_and_mismatched_pin(self):
        path = self.root / "packet"
        path.mkdir()
        Requests.load(SIGNAL / "Signal-48.zip").write(path)
        root = ("prepare", "--packet", path, "--out")
        command(*root, self.path, "--requests-sha256", "0" * 64, expected=2)
        self.assertFalse(self.path.exists())
        for output in (path / "review.html", self.root / "form.js"):
            command(*root, output, expected=2)
            self.assertFalse(output.exists())
        self.path.write_bytes(b"keep")
        command(*root, self.path, expected=2)
        self.assertEqual(self.path.read_bytes(), b"keep")
        with self.assertRaises(ValueError):
            render({}, "bad")

    def test_csp_covers_executable_bytes_and_embedded_data_remains_inert(self):
        payload = "</script><img src=x onerror=alert(1)> $script <!-- & \u0160"
        study = make(self.root / "escape", text=ASK + " " + payload)
        html = render(questions(study.packet))
        self.assertNotIn(b"<img", html)
        self.assertNotIn(payload.encode(), html)
        self.assertIn(b"default-src 'none'", html)
        self.assertEqual(html.count(b"</script>"), 2)
        task = json.loads(html.split(b'type="application/json">')[1].split(b"</script>")[0])
        self.assertEqual(task["cases"][0]["question"], ASK + " " + payload)
        for tag in (b"style", b"script"):
            body = re.search(b"<" + tag + b">(.*?)</" + tag + b">", html, re.DOTALL)[1]
            self.assertIn(tag + b"-src 'sha256-" + b64encode(sha256(body).digest()) + b"'", html)

    def test_builtin_credit_preserved_in_projection(self):
        task = questions(territories.prepare(self.root / "study").packet)
        self.assertIn("130072-25", task["credit"])

    @unittest.skipUnless(shutil.which("node"), "Node.js for the offline sheet validator")
    def test_complete_label_fixture_validates_in_js_and_returns_through_private_checker(self):
        for name in (str(SIGNAL / "suite"), "all"):
            study = Study.create(suites(name))
            html = render(questions(study.packet), "cs", practice=True)
            data = encoded(dict(html=html.decode(), review=decisions(study)))
            run = subprocess.run(["node", str(Path(__file__).with_name("key_sheet.cjs"))],
                                 input=data, capture_output=True, timeout=30)
            self.assertEqual(run.returncode, 0, run.stderr.decode()[-1500:])
            report, issues = compare(study, run.stdout)
            self.assertEqual(issues, [])
            self.assertEqual(report["matched"], len(study.packet.records))
