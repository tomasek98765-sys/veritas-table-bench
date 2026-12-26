"""Verify the optional offline view against the measured archive and exercise filtered matching in JS."""

from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools import value_inspect as view, value_probe
from veritas.protocol import digest, encoded

MARKER = b'<script type="application/json" id="payload">'


def decode(raw):
    return json.loads(raw.split(MARKER)[1].split(b"</script>")[0])


class ValueInspection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.out = Path(temp.name) / "demo"
        cls.folder = cls.out / "report"
        cls.summary = value_probe.demo(cls.out, inspect_language="cs")
        cls.raw = (cls.folder / "Inspect.html").read_bytes()
        cls.data = decode(cls.raw)

    def test_scripted_rule_and_controls_are_identified(self):
        self.assertTrue(self.data["practice"])
        self.assertEqual(value_probe.gate(self.summary, fail_on_follow=True), 1)
        self.assertEqual(value_probe.gate(self.summary, require_stable=True), 0)
        self.assertEqual(value_probe.gate(self.summary, require_exact=True), 1)
        self.assertEqual(value_probe.gate(self.summary), 0)
        observations = json.loads((self.folder / "observations.json").read_bytes())
        self.assertEqual([r["counts"] for r in observations["readers"]], [r["counts"] for r in self.data["readers"]])
        self.assertTrue(observations["practice"])
        self.assertEqual(observations["plan_sha256"], self.summary["plan_sha256"])
        self.assertNotIn('"raw":', json.dumps(observations))

    def test_all_192_attempts_are_visible_and_attached_to_the_correct_question(self):
        self.assertEqual(len(self.data["questions"]), 24)
        for n, reader in enumerate(self.data["readers"], 1):
            self.assertEqual(reader["counts"]["total"]["exact"], 96 if n==1 else 80)
            raw = (self.out / f"reader-{n}" / "responses.jsonl").read_bytes()
            self.assertEqual(reader["responses_sha256"], digest(raw))
            rows = {r["id"]:r for r in map(json.loads, raw.splitlines())}
            for q, g in zip(self.data["questions"], reader["groups"], strict=True):
                for i, item in enumerate(g["answers"]):
                    r = rows.pop(q["ids"][i])
                    self.assertEqual(r["output"], item["raw"])
                    self.assertEqual(r["prompt_sha256"], q["hashes"][i])
                    self.assertEqual(item["passed"], n==1 or i<2 or q["expected"]!="answer")
            self.assertFalse(rows)

    def test_one_file_offline_policy_binds_style_and_executable_script(self):
        for lang in ("cs", "en"):
            page = view.render(self.data, lang).decode("utf-8")
            self.assertIn(f'<html lang="{lang}">', page)
            self.assertIn("default-src 'none'", page)
            self.assertIn("connect-src 'none'", page)
            self.assertNotIn("unsafe-inline", page)
            self.assertNotRegex(page, r"<(?:img|link|iframe|form)\b|<script\s+src=")
            for tag in ("style", "script"):
                content, = re.findall(f"<{tag}>(.*?)</{tag}>", page, flags=re.DOTALL)
                self.assertIn(f"{tag}-src 'sha256-{view.integrity(content)}'", page)
        self.assertEqual(self.raw, view.render(self.data, "cs"))
        with self.assertRaises(ValueError):
            view.render(self.data, "fr")

    def test_display_treats_arbitrary_strings_as_text_and_never_assembles_markup_from_them(self):
        data = deepcopy(self.data)
        literal = '</script><img src="local-test">@@JS@@ & \u2028\u2029\n\t € 47,5000'
        data["readers"][0]["groups"][0]["answers"][0]["raw"] = literal
        data["questions"][1]["table"][1]["label"] = literal
        out = view.render(data, "en")
        self.assertEqual(decode(out), data)
        self.assertNotIn(b"<img", out)
        self.assertEqual(out.count(b"</script>"), 2)
        script = out.split(b"<script>")[-1]
        for api in (b"innerHTML", b"outerHTML", b"insertAdjacentHTML", b"localStorage", b"fetch(", b"eval("):
            self.assertNotIn(api, script)

    def test_failed_controls_have_no_invented_answer(self):
        q = self.data["questions"][0]
        record = {"outcome": "timeout", "id": q["ids"][0], "output": None}
        mark = dict(failure="timeout", passed=False, unsupported_number=False, weak_checks_passed=[])
        out = view.outcome(record, q["table"], q["gold"], mark)
        self.assertIsNone(out["status"])
        self.assertIsNone(out["raw"])
        self.assertEqual(out["failure"], "timeout")
        self.assertFalse(any(out["weak"].values()))
        with self.assertRaisesRegex(ValueError, "primary verdict"):
            view.outcome(record, q["table"], q["gold"], dict(mark, passed=True))

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_all_filter_intersections_and_direct_search_by_id(self):
        js = (view.ROOT / "value_inspect.js").read_text(encoding="utf-8")
        program = js + r"""
const assert = require("node:assert/strict");
const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
assert.deepEqual(Object.keys(copy.cs).sort(),Object.keys(copy.en).sort());
const base={reader:"all",language:"all",expected:"all",filter:"all",search:""};
let results=[];
for (const language of ["all","cs","en"]) for (const expected of ["all","answer","conflict","unknown"])
 for (const reader of ["all","0","1"]) for (const filter of choice)
  results.push([language,expected,reader,filter,included(d,{...base,language,expected,reader,filter})]);
for (const lang of ["cs","en"]){
  const q=d.questions[start(d,lang)];
  assert.equal(q.lang,lang);assert.equal(q.expected,"answer");
}
for (const [i,q] of d.questions.entries()) {
  assert.equal(paired(d,paired(d,i)),i);
  assert.notEqual(d.questions[paired(d,i)].lang,q.lang);
  for (let j=0;j<4;j++) for (const k of [q.ids[j],q.cases[j]]) {
    assert.deepEqual(included(d,{...base,search:k}),[i]);
    assert.equal(searchArm(q,k),j);
  }
}
assert.equal(normalized(" Jeřáb "), "jerab");
console.log(JSON.stringify(results));
"""
        proc = subprocess.run(["node", "-e", program], input=encoded(self.data), capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode(errors="replace")[-500:])
        results = json.loads(proc.stdout)
        self.assertEqual(len(results), 9*3*4*3)
        for lang, state, reader, mode, found in results:
            expected = []
            for n, q in enumerate(self.data["questions"]):
                if lang not in ("all", q["lang"]) or state not in ("all", q["expected"]):
                    continue
                groups = [r["groups"][n] for i, r in enumerate(self.data["readers"]) if reader in ("all", str(i))]
                answers = [a for g in groups for a in g["answers"]]
                if (mode == "all" or (mode == "wrong" and any(not a["passed"] for a in answers))
                        or (mode == "weak" and any(a["cited_but_wrong"] for a in answers))
                        or (mode == "unsupported" and any(a["unsupported"] for a in answers))
                        or (mode in ("follow","loss") and any(g["flags"]["lost"] for g in groups))
                        or (mode == "incomplete" and any(a["failure"] for a in answers))):
                    expected.append(n)
            self.assertEqual(found, expected, (lang, state, reader, mode))
