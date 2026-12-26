"""Contract checks for the self-contained tutorial and answer-free return handoff."""

from base64 import b64encode
from copy import deepcopy
from hashlib import sha256
from html import escape
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from tools import collection_links, first_steps, queue_app, return_app, verify_release

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = (("cs", ".cs"), ("en", ""))


class FirstSteps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = first_steps.build()

    def test_equal_numbers_conflict_and_absence_use_the_study_metric(self):
        self.assertEqual(self.data["schema"], "veritas-first-steps-v1")
        self.assertEqual([r["id"] for r in self.data["rows"]], ["K-17", "K-22", "K-36", "K-45"])
        self.assertEqual(len(self.data["lessons"]), 3)
        seen = set()
        for lang, _ in LANGUAGES:
            for lesson, expected, status, cites in zip(self.data["lessons"], [1, 2, 0],
                    ["answer", "conflict", "unknown"], [["K-22"], ["K-22", "K-36"], []], strict=True):
                choices = lesson[lang]["choices"]
                self.assertEqual(len(choices), 3)
                ids = {c["reply"]["id"] for c in choices}
                self.assertEqual(len(ids), 1)
                self.assertFalse(seen & ids)
                seen.update(ids)
                self.assertEqual([i for i, c in enumerate(choices) if c["passed"]], [expected])
                self.assertEqual([i for i, c in enumerate(choices) if not c["errors"]], [expected])
                self.assertEqual((choices[expected]["reply"]["status"], choices[expected]["reply"]["citations"]),
                                 (status, cites))
            a, b, _ = self.data["lessons"][0][lang]["choices"]
            self.assertEqual(a["reply"]["value"], b["reply"]["value"])
            self.assertEqual(a["reply"]["unit"], b["reply"]["unit"])
            self.assertEqual(set(a["errors"]), {"bad_citations", "missing_citations"})
        self.assertEqual(len(seen), 6)

    def test_reference_and_choice_drift_fail_before_publication(self):
        for field in ("REQUESTS", "REFERENCES"):
            with patch.object(first_steps, field, "0" * 64), self.assertRaisesRegex(ValueError, "different tutorial"):
                first_steps.build()
        a, b, c = first_steps.EXERCISES
        double = (a[0], a[1], (a[2][1], a[2][1], a[2][2]), a[3])
        with patch.object(first_steps, "EXERCISES", (double, b, c)), self.assertRaisesRegex(ValueError, "one exact"):
            first_steps.build()
        with self.assertRaisesRegex(ValueError, "cs or en"):
            first_steps.render("other", self.data)

    def test_csp_covers_exact_bytes_static_answers_match_and_no_resource_is_loaded(self):
        for lang, suffix in LANGUAGES:
            expected = (ROOT / f"docs/demo/FirstSteps{suffix}.html").read_bytes()
            self.assertEqual(first_steps.render(lang, self.data), expected)
            nav = collection_links.Navigation(expected)
            self.assertEqual((nav.lang, nav.scripts, nav.links), (lang, 1, []))
            raw = expected.decode()
            self.assertIn("default-src 'none'", raw)
            self.assertNotIn("'unsafe-inline'", raw)
            for tag in ("script", "style"):
                body, = re.findall(f"<{tag}>(.*?)</{tag}>", raw, re.S)
                pin = b64encode(sha256(body.encode()).digest()).decode()
                self.assertIn(f"{tag}-src 'sha256-{pin}'", raw)
            fallback = raw.split('<div id="fallback">')[1].split('</div>')[0]
            self.assertEqual(fallback.count("<details>"), 3)
            for key, case in zip("BCA", self.data["lessons"], strict=True):
                self.assertIn(escape(case[lang]["question"]), fallback)
                self.assertIn(f"{key} · " + escape(case[lang]["reason"]), fallback)
            for token in ("fetch(", "localStorage", "sessionStorage", "innerHTML", "document.cookie", "eval("):
                self.assertNotIn(token, raw)

    def test_untrusted_markup_remains_text(self):
        other = deepcopy(self.data)
        other["lessons"][0]["cs"]["reason"] = "</script><script>alert(1)</script>&"
        data = first_steps.render("cs", other)
        self.assertEqual(collection_links.Navigation(data).scripts, 1)
        self.assertIn(b"&lt;/script&gt;", data)
        self.assertIn(b"\\u003c/script\\u003e", data)


class StableContents(unittest.TestCase):
    def setUp(self):
        self.source = return_app.parts()
        self.program = "share/" + return_app.PROGRAM
        self.files = {self.program: return_app.build()}
        self.share()
        for lang, suffix in LANGUAGES:
            intro = "FirstSteps" + suffix + ".html"
            self.source["docs/demo/" + intro] = (ROOT / "docs/demo" / intro).read_bytes()
            self.files["explore/" + intro] = self.source["docs/demo/" + intro]
            targets = [self.program, "explore/" + intro]
            for topic, sample in (("compatibility", "verify.py --strict"), ("returns", "--return-sha256")):
                guide = f"guides/{topic}{suffix}.html"
                self.files[guide] = f'<html lang="{lang}">{sample}</html>'.encode()
                targets.append(guide)
            self.files["index" + suffix + ".html"] = "".join(f'<a href="{t}">link</a>' for t in targets).encode()

    def share(self):
        self.files["share/SHA256SUMS"] = verify_release.inventory({return_app.PROGRAM: self.files[self.program]})

    def test_only_the_reviewed_modules_are_permitted(self):
        verify_release.check_stable(self.files, self.source)
        for key in ("tools/return_check.py", "__main__.py", "veritas/territories.py", "answers.json"):
            with self.subTest(key=key):
                self.files[self.program] = queue_app.archive({**return_app.parts(), key: b"replaced"})
                self.share()
                with self.assertRaises(ValueError):
                    verify_release.check_stable(self.files, self.source)

    def test_each_localized_guide_page_and_menu_is_required(self):
        for key in self.files:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_release.check_stable({**self.files, key: b""}, self.source)
        for _, suffix in LANGUAGES:
            files, source = self.files.copy(), self.source.copy()
            intro = "FirstSteps" + suffix + ".html"
            files["explore/" + intro] = source["docs/demo/" + intro] = b"changed consistently"
            with self.assertRaisesRegex(ValueError, "tutorial"):
                verify_release.check_stable(files, source)
