"""Cross-check paired totals independent of file order, raw text and movement estimates."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import compare_pairs as app, language_pairs, pair_page
from tools.collection_links import Navigation
from tools.prices import order_suite
from veritas.protocol import Study, digest, encoded
from veritas.study import example_system
from veritas.submission import Submission


class ArchivedComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = app.compare(example=True)

    def test_hotspots_and_identifiers_from_districts(self):
        data = self.data
        self.assertEqual(data["coverage"]["pairs"], 288)
        self.assertEqual([x["strict"] for x in data["readers"]], [401, 432])
        self.assertEqual([x["unsupported"] for x in data["readers"]], [9, 51])
        self.assertEqual([x["counts"]["both"] for x in data["readers"]], [142, 178])
        self.assertEqual(data["changes"], dict(fixed=63, regressed=32, new_unsupported=42,
                                              resolved_unsupported=0, new_invalid=19, resolved_invalid=32))
        self.assertEqual((data["gained_both"], data["lost_both"], data["swapped_single"]), (45, 9, 2))
        self.assertEqual(data["by_language"]["en"]["new_unsupported"], 37)
        self.assertEqual(data["by_language"]["cs"]["regressed"], 7)
        row, = [r for r in data["pairs"] if r["en"] == "q-e244dc6b6159b9d4ea0d4082"]
        self.assertEqual((row["expected"], row["before"], row["after"]), ("unknown", "both", "cs_only"))
        self.assertEqual(row["events"], {"cs": [], "en": ["regressed", "new_unsupported"]})
        self.assertEqual(len({r[k] for r in data["pairs"] for k in ("cs", "en")}), 576)
        self.assertEqual(digest(encoded(data)+b"\n"), "1b30fa10acd996cfca91d5a2070335724bb9bb3ef2bbd45fa5ca55f00fd819ca")

    def test_pages_are_static_and_every_active_filter_links_to_a_group(self):
        for lang in ("cs", "en"):
            raw = pair_page.render(self.data, lang)
            nav = Navigation(raw)
            self.assertEqual((nav.lang, nav.scripts), (lang, 0))
            links = {item[1:] for item, _ in nav.links if item.startswith("#show-")}
            self.assertTrue(links <= nav.ids)
            self.assertIn("show-en_only-cs_only", links)
            self.assertNotIn("show-both-en_only", links)
            self.assertEqual(raw.count(b"<li "), 288)
            self.assertEqual(raw.count(b"<code>q-"), 576)
            self.assertNotIn(b"<script", raw)
        bad = deepcopy(self.data)
        bad["transitions"]["both"]["both"] -= 1
        with self.assertRaisesRegex(ValueError, "matrix cell"):
            pair_page.render(bad)
        with self.assertRaisesRegex(ValueError, "cs or en"):
            pair_page.render(self.data, "de")

    def test_cannot_inject_outside_runs_into_the_original_example(self):
        with self.assertRaisesRegex(ValueError, "outside inputs"):
            app.compare(example=True, candidate=Path("elsewhere"))
        with patch.object(app, "ARCHIVE", (("window", "0"*64), app.ARCHIVE[-1])), \
                self.assertRaisesRegex(ValueError, "different archived"):
            app.compare(example=True)


class PairedCLI(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.suite = order_suite(self.root / "suite")
        self.study = Study.create({"custom": self.suite})
        self.mapping = language_pairs.align(self.study, complete=True)
        self.packet = self.root / "reader.zip"
        self.study.packet.write_zip(self.packet)
        self.answer = {self.study.ids["custom", x["id"]]: {k: v for k, v in x.items() if k != "pair"}
                       for x in self.suite.gold}

    def save(self, name, changes, **metadata):
        target = self.root / name
        target.mkdir()
        rows = []
        for record in reversed(self.study.packet.records):
            uid = record["id"]
            raw = changes.get(uid, encoded(dict(self.answer[uid], id=uid)).decode())
            rows.append(dict(id=uid, prompt_sha256=record["prompt_sha256"],
                             output=raw, outcome="timeout" if raw is None else "response"))
        system = dict(example_system("both"), **metadata)
        Submission.create(self.study.packet, system, rows).write(target)
        return target

    def options(self, a, b):
        return dict(suite=self.suite.root, packet=self.packet, baseline=a, candidate=b)

    def test_equal_totals_do_not_erase_swaps_or_newly_invalid_replies(self):
        cs, en = (self.mapping["pairs"][0][k] for k in ("cs", "en"))
        a = self.save("a", {cs: "<script>private-output</script>"})
        b = self.save("b", {en: None})
        report = self.root / "report"
        data = app.output(report, **self.options(a,b))
        self.assertEqual([r["strict"] for r in data["readers"]], [59, 59])
        self.assertEqual((data["swapped_single"], data["gained_both"], data["lost_both"]), (1,0,0))
        self.assertEqual(data["changes"]["regressed"], 1)
        self.assertEqual(data["by_language"]["en"]["new_invalid"], 1)
        self.assertEqual(data["by_language"]["cs"]["resolved_invalid"], 1)
        self.assertFalse(data["identical_responses"])
        for f in report.iterdir():
            self.assertNotIn(b"private-output", f.read_bytes())
        for line in (report/"SHA256SUMS").read_text().splitlines():
            pin, path = line.split("  ")
            self.assertEqual(pin, digest((report/path).read_bytes()))
        with self.assertRaisesRegex(ValueError, "already exists"):
            app.output(report, **self.options(b,a))
        self.assertEqual(data, json.loads((report/"paired.json").read_bytes()))

    def test_flag_new_unsupported_number_even_if_previously_wrong(self):
        case = next(p for p in self.mapping["pairs"] if p["expected"] != "answer")
        uid = case["en"]
        raw = encoded(dict(id=uid, status="answer", value="1.25", unit="kg", citations=["K1"])).decode()
        a, b = self.save("a", {uid: None}), self.save("b", {uid: raw})
        for i, (flag, expected) in enumerate((("--fail-on-regression", 0), ("--fail-on-new-unsupported", 1))):
            out = self.root / ("report" + str(i))
            cmd = ["compare_pairs", "--suite", str(self.suite.root), "--packet", str(self.packet),
                   "--baseline", str(a), "--candidate", str(b), flag, "--out", str(out)]
            with patch.object(sys, "argv", cmd), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                if expected:
                    with self.assertRaises(SystemExit) as exc:
                        app.main()
                    self.assertEqual(exc.exception.code, 1)
                else:
                    app.main()
            changes = json.loads((out/"paired.json").read_bytes())["changes"]
            self.assertEqual((changes["regressed"], changes["new_unsupported"]), (0, 1))

    def test_metadata_and_packet_cannot_be_substituted(self):
        a = self.save("a", {})
        for k, kwargs in enumerate(({"exposure": "unseen"}, {"exposure": "unknown"}, {"revision": None},
                                    {"interface": "another method"})):
            with self.subTest(settings=kwargs), self.assertRaises(ValueError):
                app.compare(**self.options(a,self.save("bad"+str(k), {}, **kwargs)))
        with self.assertRaisesRegex(ValueError, "same submission"):
            app.compare(**self.options(a,a))
        b = self.save("b", {}, revision="another")
        self.assertTrue(app.compare(**self.options(a,b))["identical_responses"])
        with self.assertRaisesRegex(ValueError, "outside"):
            app.output(a/"inside", **self.options(a,b))
        with self.assertRaisesRegex(ValueError, "outside"):
            app.output(self.suite.root/"inside", **self.options(a,b))
        (b/"responses.jsonl").write_bytes(b"{}\n")
        with self.assertRaises(ValueError):
            app.output(self.root/"partial", **self.options(a,b))
        self.assertFalse((self.root/"partial").exists())

    def test_partial_or_ambiguous_tasks_do_not_silently_drop_requests(self):
        with self.assertRaisesRegex(ValueError, "require-full-pairing"):
            app.compare(task="public-500", baseline=self.root/"missing1", candidate=self.root/"missing2")
        with self.assertRaisesRegex(ValueError, "matching"):
            app.compare(suite=self.suite.root, baseline=self.root/"missing1", candidate=self.root/"missing2")
        with self.assertRaisesRegex(ValueError, "provide"):
            app.compare(task="districts-576")
