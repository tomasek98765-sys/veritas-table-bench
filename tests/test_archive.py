"""Saved reports are prediction sources, never scoring authorities."""

import json
from pathlib import Path
import tempfile
import unittest

from tools.replay import comparison
from veritas.archive import REPORT_VERSIONS, read_run
from veritas.data import load_suite
from veritas.report import build_report

ROOT = Path(__file__).resolve().parents[1]


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "report.json"
        self.suite = load_suite(ROOT / "challenge")
        self.predictions = [{k: v for k, v in g.items() if k != "pair"}
                            for g in self.suite.gold]
        self.report = build_report(self.suite, [("A", self.predictions)], track="structured")

    def read(self, report, **kwargs):
        self.path.write_text(json.dumps(report), encoding="utf-8")
        return read_run(self.path, self.suite, **kwargs)

    def test_infers_track_orders_items_and_ignores_saved_verdicts(self):
        run = self.report["runs"][0]
        run["items"] = dict(reversed(list(run["items"].items())))
        run["summary"] = {"passed": 0}
        for item in run["items"].values():
            item.update(passed=False, errors=["wrong_value"])
        track, name, predictions = self.read(self.report)
        self.assertEqual((track, name, predictions), ("structured", "A", self.predictions))
        rebuilt = build_report(self.suite, [(name, predictions)], track=track)
        self.assertEqual(rebuilt["runs"][0]["summary"]["passed"], len(predictions))
        self.assertTrue(all(i["passed"] for i in rebuilt["runs"][0]["items"].values()))

    def test_replay_legacy_report_requires_exact_stored_name(self):
        report = comparison("challenge")
        report["version"] = "0.2.0"
        for selector in (None, "ID and label", "id i název", ""):
            with self.subTest(selector=selector), self.assertRaisesRegex(ValueError, "ID i název"):
                self.read(report, run_name=selector)
        result = self.read(report, track="text", run_name="ID i název")
        expected = [item["prediction"] for item in report["runs"][1]["items"].values()]
        self.assertEqual(result, ("text", "ID i název", expected))
        report["runs"][0]["name"] = "ID i název"
        with self.assertRaisesRegex(ValueError, "duplicate run name"):
            self.read(report, run_name="ID i název")

    def test_checks_version_track_source_and_fingerprint(self):
        with self.assertRaisesRegex(ValueError, "track"):
            self.read(self.report, track="text")
        with self.assertRaisesRegex(ValueError, "unknown run"):
            self.read(self.report, run_name="B")
        for field, bad in (("track", "other"), ("source", "pdf"), ("version", "99"),
                           ("suite_sha256", "0" * 64), ("runs", [])):
            for value in (bad, None):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.read(dict(self.report, **{field: value}))

    def test_reads_all_prior_development_snapshots(self):
        for version in (f"0.3.0.dev{n}" for n in range(1, 18)):
            self.assertEqual(self.read(dict(self.report, version=version))[2], self.predictions)

    def test_restore_versions_cover_the_changelog_since_0_2(self):
        changes = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        versions = [line.split()[1] for line in changes.splitlines() if line.startswith(("## 0.", "## 1."))]
        supported = versions[:versions.index("0.2.0") + 1]
        self.assertEqual(tuple(reversed(supported)), REPORT_VERSIONS)
        for version in supported:
            with self.subTest(version=version):
                self.assertEqual(self.read(dict(self.report, version=version))[2], self.predictions)
        for other in ("0.1.0", "0.3.0rc99", "0.3.0.dev99", "0.3.0rc6 "):
            with self.subTest(version=other), self.assertRaisesRegex(ValueError, "report version"):
                self.read(dict(self.report, version=other))

    def test_invalid_run_names_are_never_inferred(self):
        run = self.report["runs"][0]
        for name in (None, [], "", " A", "A\nB"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "run name"):
                self.read(dict(self.report, runs=[dict(run, name=name)]))

    def test_embedded_evidence_must_match_even_with_expected_hash(self):
        for key in ("documents", "cases"):
            report = json.loads(json.dumps(self.report))
            if key == "documents":
                next(iter(report[key].values()))[0]["label"] = "edited"
            else:
                report[key][0]["gold"]["citations"] = []
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                self.read(report)

    def test_rejects_bad_items_and_swapped_ids(self):
        run = self.report["runs"][0]
        items = run["items"]
        a, b = list(items)[:2]
        invalid = dict(items[a]["prediction"], status="invalid")
        for changed in (None, {}, dict(items, extra=items[a]),
                        {**items, a: items[b], b: items[a]},
                        {**items, a: None}, {**items, a: {}},
                        {**items, a: {"prediction": invalid}}):
            with self.assertRaises(ValueError):
                self.read(dict(self.report, runs=[dict(run, items=changed)]))

    def test_malformed_json_is_an_input_error(self):
        raw = json.dumps(self.report)
        for text in ("", "[]", raw[:-1], raw.replace('"name":', '"name":"B","name":', 1),
                     '{"x":NaN,' + raw[1:], '{"x":1e999,' + raw[1:],
                     r'{"x":"\udfff",' + raw[1:], "[" * 5000):
            self.path.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "report.json"):
                read_run(self.path, self.suite)
