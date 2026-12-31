"""Match conditions, retain the first attempt, distinguish gaps and prevent private leaks."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from veritas.studio import comparison as cp, reports, sessions, tables
from veritas.studio.cli import main
from veritas.studio.contracts import Invalid, canonical, loads, read
from veritas.studio.examples import task
from veritas.studio.model_cli import journal
from veritas.studio.report_cli import comparison_files

A = sessions.settings("fixture", "private-model-a", "private-runtime", revision="private-hash-a")
B = dict(A, revision="private-hash-b", model="private-model-b")
C = dict(A, instruction="Private reminder")
SECRET = "PRIVATE-CELL-DO-NOT-SHOW"
STAMP = "2026-12-31T12:00:00+00:00"


def sample(k=0):
    return tables.task([tables.row("PX3", SECRET+str(k), str(k), "tokens"),
                        tables.row("PX9", SECRET+str(k), str(k), "tokens")],
                       name="task"+str(k), selector="all", proof="one", exclude=["PX3"])


def answer(case, verdict="pass"):
    content = tables.solution(case)
    if verdict == "fail":
        content["citations"] = ["PX3"]

    def transport(messages, cfg, seed):
        if verdict == "incomplete":
            return sessions.completion(None, None, finish="timeout")
        if verdict == "invalid":
            return sessions.completion("PRIVATE REPLY", cfg["model"])
        return sessions.completion(canonical(content).decode(), cfg["model"])
    return transport


def trial(c, cfg, verdict="pass", repeat=1, **opts):
    return sessions.collect(c, cfg, answer(c, verdict), repeat=repeat, started=STAMP, **opts)


def item(k=0, left="pass", right="fail", cfg=B):
    c = sample(k)
    return cp.pair(c, [trial(c, A, left)], [trial(c, cfg, right)])


class PairTests(unittest.TestCase):
    def test_denominators_and_source_only_error(self):
        rows = [item(k, x, y) for k, (x, y) in enumerate((
            ("pass", "pass"), ("pass", "fail"), ("fail", "pass"), ("fail", "invalid"),
            ("incomplete", "pass"), ("invalid", "pass")))]
        result = cp.analyze(cp.bundle(rows))
        self.assertEqual(result["axis"], "model")
        self.assertEqual(result["difference"], "2")
        self.assertEqual(result["paired"], dict(both=1, left_only=1, right_only=2, neither=1, ungraded=1))
        self.assertEqual(result["left"]["scored"], 5)
        self.assertEqual(result["left"]["counts"]["pass"], 2)
        self.assertEqual(result["left"]["wilson95_bp"], cp.interval(2, 6))
        self.assertEqual(result["right"]["rows"][1]["first"], "excluded_citation")
        self.assertEqual(result["right"]["rows"][1]["value_ok"], True)
        self.assertEqual(result["right"]["rows"][1]["citations_ok"], False)
        self.assertEqual(cp.interval(0, 10), [0, 2775])
        self.assertEqual(cp.interval(5, 10), [2366, 7634])
        self.assertEqual(cp.interval(10, 10), [7225, 10000])
        for x, n in [(0, 0), (1, 0), (-1, 1), (True, 1)]:
            with self.assertRaises(Invalid):
                cp.interval(x, n)

    def test_original_first_repeats_are_not_extra_cases(self):
        c = sample()
        series = cp.pair(c, [trial(c, A, v, i) for i, v in enumerate(("fail", "pass", "pass"), 1)],
                         [trial(c, C, v, i) for i, v in enumerate(("pass", "fail", "fail"), 1)])
        report = cp.analyze(cp.bundle([series]))
        self.assertEqual([report[k] for k in ("axis", "total", "repeats")], ["instruction", 1, 3])
        self.assertEqual(report["paired"]["right_only"], 1)
        self.assertEqual(report["left"]["counts"]["pass"], 0)
        self.assertEqual(report["left"]["all_attempts"]["counts"]["pass"], 2)
        for key in ("left", "right"):
            for bad in [series[key][1:], series[key][::-1], [series[key][0]]*3]:
                with self.assertRaises(Invalid):
                    cp.bundle([{**series, key: bad}])

    def test_changed_budget_or_two_changes_cannot_pair(self):
        for different in [dict(B, instruction="one more thing"), dict(B, seed=39), dict(B, max_turns=3),
                          dict(B, engine="ollama"), dict(B, json_mode=True), dict(B, max_tokens=50),
                          dict(B, temperature="0.4"), dict(B, runtime="other"), dict(B, revision=None)]:
            with self.assertRaises(Invalid):
                cp.bundle([item(cfg=different)])
        with self.assertRaises(Invalid):
            cp.bundle([item(0), item(1, cfg=C)])

    def test_cannot_compare_different_tool_access(self):
        c = task("two")
        def stop(messages, cfg, seed):
            return sessions.completion('{"op":"finish","action":"clarify","id":null,"citations":[]}', cfg["model"])
        left = sessions.collect(c, A, stop)
        for option in (dict(clarification="F-184"), dict(failures=[2])):
            right = sessions.collect(c, B, stop, **option)
            with self.assertRaises(Invalid):
                cp.bundle([cp.pair(c, [left], [right])])
        no_observed_id = sessions.collect(c, B, lambda *_: sessions.completion("{}", None))
        with self.assertRaises(Invalid):
            cp.bundle([cp.pair(c, [left], [no_observed_id])])

    def test_incomplete_or_duplicate_recordings(self):
        one = item()
        for data in [[], [one, one], [dict(one, right=one["left"])], [dict(one, left=[])],
                     [dict(one, right=item(1)["right"])], [dict(one, left=[None])], [dict(one, secret="bad")]]:
            with self.assertRaises(Invalid):
                cp.bundle(data)
        altered = deepcopy(one)
        altered["right"][0]["turns"][0]["output"]["content"] = "{}"
        with self.assertRaises(Invalid):
            cp.bundle([altered])
        c = one["task"]
        other = dict(c, rows=c["rows"][::-1], id="variant")
        with self.assertRaises(Invalid):
            cp.bundle([one, cp.pair(other, [trial(other, A)], [trial(other, B)])])
        self.assertEqual(cp.analyze(cp.bundle([item(cfg=A)]))["axis"], "repeat")

    def test_redaction_is_allowlisted(self):
        sample_pair = item(8, "fail", "invalid", C)
        result = sample_pair["left"][0]["result"]
        _, out = comparison_files(cp.bundle([sample_pair]))
        for data in (*out.values(), *reports.files([result]).values()):
            for phrase in (b"PX3", b"private-", b"Private reminder", b"PRIVATE", b"2026-12-31", b"task8"):
                self.assertNotIn(phrase, data)
        self.assertEqual(ET.fromstring(out["a.junit.xml"]).attrib["failures"], "1")
        self.assertEqual(reports.ISSUES, set(reports.HINTS))
        for prop, secret in (("unit_ok", SECRET), ("task_state", SECRET), ("citations_ok", 1)):
            with self.assertRaises(Invalid):
                reports.files([dict(result, **{prop: secret})])
        for bad in [dict(result["first"], code=SECRET), dict(result["first"], step=SECRET)]:
            with self.assertRaises(Invalid):
                reports.files([dict(result, first=bad, issues=[bad])])

    @unittest.skipUnless(find_spec("reportlab") and find_spec("fitz"), "optional local PDF test")
    def test_pdf_contains_no_private_content_and_paginated(self):
        import fitz
        data = cp.bundle([item(i, "fail", "pass") for i in range(24)])
        _, two = comparison_files(data, pdf=True)
        single = reports.files([i["left"][0]["result"] for i in data["cases"]], pdf=True)
        self.assertEqual(two["comparison.pdf"], comparison_files(data, pdf=True)[1]["comparison.pdf"])
        for blob in (two["comparison.pdf"], single["report.pdf"]):
            with fitz.open(stream=blob, filetype="pdf") as doc:
                self.assertEqual(len(doc), 2)
                text = "\n".join(p.get_text() for p in doc)
                self.assertEqual(text.count("excluded citation"), 24)
                self.assertNotIn("PX3", text)
                self.assertNotIn("PRIVATE", text)
                self.assertNotIn("private-model", text)
                self.assertIn("2 of 2", text)
                self.assertFalse(any(p.get_links() for p in doc))
                for p in doc:
                    for w in p.get_text("words"):
                        self.assertTrue(p.rect.contains(fitz.Rect(w[:4])))

    def test_cli_independent_raw_journals(self):
        with tempfile.TemporaryDirectory() as work, redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            root = Path(work)
            c = sample()
            left, right, pub, private = [root / n for n in ("A", "B", "summary", "private")]
            journal(c, A, answer(c, "fail"), left)
            journal(c, C, answer(c), right)
            def cli(*args):
                return main(list(map(str, args)))
            self.assertEqual(cli("compare", left, right, "--private-out", private, "--out", pub), 0)
            self.assertEqual(cli("compare", left, right, "--out", pub), 2)
            review = private / "review.json"
            self.assertEqual(len(read(review, cp.PAIR)["cases"]), 1)
            self.assertIn(SECRET, review.read_text())
            self.assertEqual(cli("review", review, "--out", root/"again"), 0)
            for path in pub.iterdir():
                self.assertEqual(path.read_bytes(), (root/"again"/path.name).read_bytes())
            self.assertEqual(cli("report", left/"case.json", left/"attempt-001/session.json",
                                 "--out", root/"report"), 1)
            self.assertEqual(loads((root/"report/summary.json").read_bytes())["counts"]["fail"], 1)
            self.assertEqual(cli("compare", left, left, "--out", root/"bad"), 2)
            self.assertEqual(cli("compare", left, right, "--out", left/"share2"), 2)
            (left/"attempt-001/reply-01.json").unlink()
            self.assertEqual(cli("compare", left, right, "--out", root/"bad"), 2)
            self.assertFalse((root/"bad").exists())


if __name__ == "__main__":
    unittest.main()
