"""The quick path is a view of one real public request. It has no special scoring rules."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest

from tools.world.board import ARCHIVE, GROUPS, SIZE_ARCHIVE, group, studies
from tools.world.hosted import labels, single_cases
from tools.world.page import page, tutorial
from tools.world.portable import HERE, ROOT, core, script_data
from tools.world.results_page import files
from veritas.protocol import digest, encoded
from veritas.world import LANGUAGES
from veritas.world.engine import build
from veritas.world.results import rules, score

NODE = shutil.which("node")


def variants(answer):
    good = encoded(answer).decode()
    yield good
    yield " \t" + good + "\r\n"
    for change in (dict(citations=["K-36"]), dict(citations=[]),
                   dict(citations=["K-22", "K-36"]), dict(unit="g"), dict(value="12.4"),
                   dict(value="12.50"), dict(id="other"), dict(value=12.5),
                   dict(status="unknown", value=None, unit=None, citations=[])):
        yield encoded(dict(answer, **change)).decode()
    yield ""
    yield "{}"
    fence = chr(96) * 3
    yield fence + 'json\n' + good + '\n' + fence
    yield good + "\n" + good
    yield '{"unit":"kg",' + good[1:]
    yield good.removesuffix("}") + ',"explanation":"extra"}'
    yield "\ufeff" + good
    yield "🧪 <img src=x onerror=alert(1)>"


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lesson = tutorial()
        cls.cases = single_cases(cls.lesson)

    def test_exact_request_and_tied_values_in_every_language(self):
        self.assertEqual(list(self.cases), list(LANGUAGES))
        ids = set()
        for code, data in self.cases.items():
            project = build(self.lesson["rows"], [code])
            self.assertEqual(len(project.cases), 12)
            self.assertIn(data["item"], project.cases)
            req = data["request"]
            self.assertIn(req, project.packet.records)
            ids.add(req["id"])
            self.assertEqual(req["prompt_sha256"], digest(req["prompt"].encode()))
            payload = json.loads(req["prompt"].splitlines()[-1])
            self.assertEqual(set(payload), {"document", "questions", "rows"})
            q, = payload["questions"]
            self.assertEqual(set(q), {"doc", "lang", "question", "id"})
            self.assertEqual((q["lang"], q["id"]), (code, req["id"]))
            self.assertEqual(payload["rows"], self.lesson["rows"])
            ties = [r["id"] for r in payload["rows"] if (r["value"], r["unit"]) == ("12.5", "kg")]
            self.assertEqual(ties, ["K-22", "K-36"])
            self.assertEqual(data["item"]["gold"]["citations"], ["K-22"])
        self.assertEqual(len(ids), len(LANGUAGES))

    @unittest.skipUnless(NODE, "Node.js is optional")
    def test_one_reply_matches_raw_batch_including_rejections(self):
        expected, groups = [], []
        for code, data in self.cases.items():
            p = build(self.lesson["rows"], [code])
            target = data["request"]["id"]
            valid = {row["id"]: row for row in rules(p, "both")}
            inputs = list(variants(valid[target]))
            self.assertEqual(len(inputs), 19)
            groups.append([data, inputs])
            batch = {r["id"]: dict(id=r["id"], prompt_sha256=r["prompt_sha256"],
                                   outcome="response", output=encoded(valid[r["id"]]).decode())
                     for r in p.packet.records}
            for value in inputs:
                batch[target]["output"] = value
                text = "\n".join(encoded(row).decode() for row in batch.values())
                result = score(p, {"answers": text})["items"][target]
                expected.append([result[k] for k in ("passed", "failure", "errors", "prediction")])
        script = "\n".join((core(),
                            (HERE / "single.js").read_text(encoding="utf-8"),
                            "const groups=" + script_data(groups) + ";", """
          const items=groups.flatMap(([data,inputs])=>inputs.map(text=>{
            const r=checkSingle(data,text);
            return [r.passed,r.failure,r.errors,r.prediction];
          }));
          process.stdout.write(JSON.stringify(items));
        """))
        received = subprocess.run([NODE, "-"], input=script.encode(), capture_output=True, timeout=30)
        self.assertEqual(received.returncode, 0, received.stderr[:500])
        self.assertEqual(json.loads(received.stdout), expected)

    def test_hosted_only_labels_actions_and_private_inputs(self):
        copy = labels()
        self.assertEqual(set(copy), set(LANGUAGES))
        html = page(hosted=True).decode()
        script, = re.findall("<script>(.*?)</script>", html, re.S)
        for key in ("open", "wrongRow", "scope", "public", "sendCard", "png", "hint"):
            for code in LANGUAGES:
                self.assertIn(copy[code][key], script)
        self.assertNotIn("WebDemo", page().decode())
        self.assertNotIn("ResultCard", page().decode())
        for unsafe in ("innerHTML", "insertAdjacentHTML", "document.write(", "eval(", "new Function(",
                       "XMLHttpRequest", "fetch(", "document.cookie", "indexedDB", "sessionStorage",
                       "navigator.sendBeacon", "clipboard.read"):
            self.assertNotIn(unsafe, script)
        rest = script
        for storage in ("locale.js", "history_store.js"):
            module = (HERE / storage).read_text(encoding="utf-8")
            self.assertEqual(rest.count(module), 1)
            rest = rest.replace(module, "")
        self.assertNotIn("localStorage", rest)
        template = ROOT / ".github/ISSUE_TEMPLATE/bug_report.yml"
        self.assertIn("id: environment", template.read_text(encoding="utf-8"))
        self.assertIn('template:"bug_report.yml"', script)
        feedback = ROOT / ".github/ISSUE_TEMPLATE/demo_feedback.yml"
        self.assertIn("id: context", feedback.read_text(encoding="utf-8"))
        self.assertIn('template:"demo_feedback.yml"', script)
        for control in ("replay-feedback", "replay-subject", "replay-link-status", "replay-draft"):
            self.assertIn(control, script)
        self.assertNotIn('template:"demo_feedback.yml"', page().decode())


class StudyTableTests(unittest.TestCase):
    def test_published_tables_match_without_javascript(self):
        for path, content in files().items():
            self.assertEqual(path.read_bytes(), content)
            table = content.decode()
            self.assertEqual(table.count("| --- | ---: | ---: |"), len(GROUPS))
            for link in re.findall(r"\]\(([^)]+)\)", table):
                if link.startswith("https://"):
                    self.assertIn("github.io/veritas-table-bench/?models=1#", link)
                    continue
                target = (path.parent / link.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), link)

    def test_follow_each_public_source_and_recount_the_displayed_fractions(self):
        data = studies()
        self.assertEqual([row["name"] for row in data], list(GROUPS))
        self.assertEqual(set(GROUPS), {"districts", "signal48", "gguf", "constrained", "matched"})
        self.assertRegex(ARCHIVE, r"^[0-9a-f]{40}$")
        for study in data:
            name = study["name"]
            self.assertEqual(study["commit"], SIZE_ARCHIVE if name == "matched" else ARCHIVE)
            self.assertEqual("cases" in study, name in ("constrained", "matched"))
            if "cases" in study:
                self.assertEqual((ROOT / study["cases"]).read_bytes().count(b"| [s"), 48)
            report = json.loads((ROOT / study["report"]).read_bytes())
            for ext in (".md", ".cs.md"):
                self.assertTrue((ROOT / "experiments" / name / ("README" + ext)).is_file())
            self.assertEqual(len(study["models"]), 2)
            for model, run in zip(study["models"], report["runs"], strict=True):
                counts, values = run["counts"], model["values"]
                total = counts["total"]
                self.assertEqual(values["exact"], [counts["passed"], total])
                self.assertEqual(values["invalid"], [counts["invalid"], total])
                for code in ("cs", "en"):
                    self.assertEqual(values[code], [run["by_language"][code]["passed"], total // 2])
                if name == "gguf":
                    self.assertIsNone(model["source"])
                    self.assertEqual(values["invalid"], [48, 48])
                    self.assertIsNone(values["grounded"])
                    self.assertIsNone(values["unsupported"])
                else:
                    original = (ROOT / model["source"]).read_bytes()
                    self.assertEqual(len(original.splitlines()), total)
                    self.assertEqual(digest(original), run["manifest"]["responses_sha256"])
                    self.assertEqual(values["grounded"], [counts["grounded_decision"], counts["citation_cases"]])
                    self.assertEqual(values["unsupported"], [counts["unsupported_number"],
                                                             counts["conflict_total"] + counts["unknown_total"]])
        self.assertNotIn('"output":', json.dumps(data))

    def test_reject_mixed_packets_incompatible_runs_and_bad_counts(self):
        path = ROOT / "experiments/gguf/results/signal.json"
        for field in ("settings", "packet", "plan", "counts", "extra", "retry"):
            runs = json.loads(path.read_bytes())
            last = runs["runs"][-1]
            if field == "settings":
                last["manifest"]["system"]["parameters"]["seed"] = 42
            elif field == "packet":
                last["manifest"]["requests_sha256"] = "0" * 64
            elif field == "plan":
                runs["plan"]["sha256"] = "0" * 64
            elif field == "counts":
                last["by_language"]["cs"]["passed"] += 1
            elif field == "extra":
                runs["runs"].append(last)
            else:
                last["manifest"]["system"]["conditions"]["attempts"] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                group("gguf", runs)


if __name__ == "__main__":
    unittest.main()
