"""Verify the stored format counts and replay the separate corrections run offline."""

from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from veritas import STUDY_VERSION
from veritas.protocol import PROTOCOL, Study, digest, encoded, suites
from veritas.study_metrics import score
from veritas.study_plan import verify
from veritas.submission import Submission, parse_reply

from . import direct
from .prepare import FROZEN

ROOT = Path(__file__).resolve().parent
SAVED = ROOT / "results"
SIGNAL = "401d87fab38501000c5652942a34b47b6f15dded8495fdf974b804112791f703"
DIRECT = "a3b01240a7484f79b17319093e254ba2fa4dc843a546c1ef6f2f03ddf1d0b88e"


def read(name):
    return json.loads((SAVED / name).read_bytes())


class PublicResults(unittest.TestCase):
    def test_signal_aggregate_is_bound_to_the_earlier_plan(self):
        # The multiline completions are private. This checks recorded totals only.
        record = read("signal-receipt.json")
        report = read("signal.json")
        self.assertEqual(digest((SAVED / "signal-receipt.json").read_bytes()),
                         "41f3c55aed779424dc48c53c156cd90a308debb9f43603ae451db6fd593fab0f")
        self.assertEqual(digest((SAVED / "signal.json").read_bytes()),
                         "6da8a1b7b93fca1da9ca9b060b291aa8c05623ed8296762d57d6dd33c37886a6")
        original = (ROOT / "planned/plan.json").read_bytes()
        self.assertEqual(digest(original), SIGNAL)
        self.assertEqual(record["plan_sha256"], SIGNAL)
        self.assertEqual(report["plan"]["sha256"], SIGNAL)
        self.assertEqual(record["packet_sha256"], digest((FROZEN / "Signal-48.zip").read_bytes()))
        self.assertEqual(report["requests_sha256"], record["requests_sha256"])
        for code, result, planned in zip(("qwen", "smol"), report["runs"], json.loads(original)["systems"], strict=True):
            receipt = record["collection"][code]
            system = result["manifest"]["system"]
            self.assertEqual(system, dict(planned, date=receipt["first_start"][:10]))
            self.assertEqual(receipt["responses_sha256"], result["manifest"]["responses_sha256"])
            self.assertEqual(receipt["run_sha256"], digest(encoded(result["manifest"]) + b"\n"))
            self.assertEqual((receipt["attempts"], result["counts"]["passed"]), (48, 0))
            self.assertEqual(result["failed_outputs"], {"invalid_format": 48})
            for lang in ("cs", "en"):
                counts = result["by_language"][lang]
                self.assertEqual((counts["invalid"], counts["total"]), (24, 24))

    def test_regenerate_the_separate_challenge_packet_and_assignment(self):
        log = read("challenge-receipt.json")
        self.assertEqual(digest((SAVED / "challenge-receipt.json").read_bytes()),
                         "df2c58ec55f1e891514a4ec8a82535892c7b71ab43ad80ca6d8cc6e9320ffa5a")
        with TemporaryDirectory() as work:
            folder = Path(work) / "issued"
            self.assertEqual(direct.prepare(folder), (DIRECT, log["assignment_sha256"]))
            self.assertEqual((folder / "plan.json").read_bytes(), (SAVED / "challenge-plan.json").read_bytes())
            self.assertEqual(digest((folder / "reader/assignment/Reader.zip").read_bytes()), log["packet_sha256"])
        self.assertEqual(log["runtime_sha256"], read("signal-receipt.json")["runtime"]["runtime_sha256"])
        first = datetime.fromisoformat(log["first_start"])
        self.assertLess(datetime.fromisoformat(log["plan_saved_utc"]), first)
        self.assertLess(first, datetime.fromisoformat(log["last_saved"]))

    def test_replay_the_public_first_replies(self):
        study = Study.create(suites("challenge"))
        run = Submission.load(study.packet, SAVED / "qwen")
        receipt, checked = verify(SAVED / "challenge-plan.json", DIRECT, study, [], None, [run])
        report, cases = score(study, [run])
        report.update(plan=receipt, checked_development_sha256=checked)
        self.assertEqual(report, read("challenge.json"))
        result, = report["runs"]
        counts = result["counts"]
        self.assertEqual((counts["passed"], counts["invalid"], counts["total"]), (1, 19, 20))
        self.assertEqual(result["failed_outputs"], {"invalid_format": 19})
        for kind, passed, total in (("answer", 1, 8), ("conflict", 0, 8), ("unknown", 0, 4)):
            self.assertEqual((counts[kind + "_passed"], counts[kind + "_total"]), (passed, total))
        for lang, passed in (("cs", 0), ("en", 1)):
            self.assertEqual((result["by_language"][lang]["passed"], result["by_language"][lang]["total"]),
                             (passed, 10))
        log = read("challenge-receipt.json")
        self.assertEqual(len(cases), 20)
        self.assertEqual(digest(run.bytes()), log["responses_sha256"])
        self.assertEqual(digest((SAVED / "qwen/run.json").read_bytes()), log["run_sha256"])
        # Reconstruct the append order. Hashes alone cannot prove timing or authorship.
        session = dict(schema="veritas-reader-v1", protocol=PROTOCOL, version=STUDY_VERSION,
                       system=run.system, requests_sha256=run.requests_sha256, count=20)
        previous = digest(encoded(session) + b"\n")
        self.assertEqual(previous, log["session_sha256"])
        for i, request in enumerate(study.packet.records):
            uid = request["id"]
            marker = digest(previous.encode() + encoded([uid, request["prompt_sha256"]]))
            line = encoded(run.responses[uid]) + b"\n"
            previous = digest(marker.encode() + line)
            if i == 0:
                self.assertEqual(digest(previous.encode() + line), log["first_file_sha256"])
        self.assertEqual(previous, log["final_chain_sha256"])

    def test_literal_search_is_not_a_score(self):
        study = Study.create(suites("challenge"))
        run = Submission.load(study.packet, SAVED / "qwen")
        counts = Counter()
        for request in study.packet.records:
            # Only the sentence ending in '?' is active in these 20 frozen prompts.
            # Matching a substring could pick up an explicitly withdrawn station.
            body = json.loads(request["prompt"].splitlines()[-1])
            question, = body["questions"]
            active, = [s for s in re.split(r"(?<=[.?]) ", question["question"]) if s.endswith("?")]
            code, = re.findall(r"\b[A-Z][0-9]{2}\b", active)
            label, = re.findall("„([^“]+)“" if question["lang"] == "cs" else "“([^”]+)”", active)
            rows = [r for r in body["rows"] if (r["id"], r["label"]) == (code, label)]
            response = run.responses[request["id"]]
            typed, failure = parse_reply(response)
            counts["multiline"] += int(len(response["output"].strip().splitlines()) > 1)
            if not rows:
                self.assertEqual(failure, "invalid_format")
                continue
            row, = rows
            literal = '"value":"{value}","unit":"{unit}"'.format(**row)
            self.assertIn(literal, response["output"])
            counts["lookup"] += 1
            if failure:
                self.assertEqual(failure, "invalid_format")
                counts["invalid_lookup"] += 1
            else:
                self.assertEqual((code, typed["status"], typed["citations"]), ("B60", "answer", ["B60"]))
        self.assertEqual(counts, {"lookup": 8, "invalid_lookup": 7, "multiline": 17})

    def test_both_guides_link_each_question_to_the_right_key_and_shuffled_reply(self):
        study = Study.create(suites("challenge"))
        base = ROOT.parents[1] / "challenge"
        questions = (base / "questions.jsonl").read_bytes().splitlines()
        keys = (base / "gold.jsonl").read_bytes().splitlines()
        replies = (SAVED / "qwen/responses.jsonl").read_bytes().splitlines()
        lines = {json.loads(row)["id"]: i for i, row in enumerate(replies, 1)}
        self.assertEqual(len(lines), 20)
        for name in ("corrections.md", "corrections.cs.md"):
            guide = (ROOT / name).read_text(encoding="utf-8")
            rows = [line for line in guide.splitlines() if line.startswith("| [c0")]
            for i, (q, key, row) in enumerate(zip(questions, keys, rows, strict=True), 1):
                q, key = json.loads(q), json.loads(key)
                self.assertEqual(q["id"], key["id"])
                j = lines[study.ids["challenge", q["id"]]]
                self.assertIn(f'[{q["id"]} {q["lang"].upper()}](../../challenge/questions.jsonl#L{i})', row)
                self.assertIn("{id} {label}".format(**q["query"]), row)
                self.assertIn(f"](../../challenge/gold.jsonl#L{i})", row)
                self.assertIn(f"](results/qwen/responses.jsonl#L{j})", row)
                if key["status"] == "answer":
                    normalized = row.replace("−", "-").replace(",", ".")
                    self.assertIn("[{value} {unit}]".format(**key), normalized)
                output = json.loads(replies[j - 1])["output"]
                if len(output.strip().splitlines()) > 1:
                    self.assertRegex(row, r"\[(multiple lines|více řádků)\]")
                elif q["id"] == "c011":
                    self.assertRegex(row, r"\[(passed|správně)\]")
                else:
                    with self.assertRaises(json.JSONDecodeError):
                        json.loads(output)
                    self.assertRegex(row, r"\[(invalid JSON|neplatný JSON)\]")

    def test_b06_quote_is_the_exact_invalid_reply_in_both_guides(self):
        study = Study.create(suites("challenge"))
        run = Submission.load(study.packet, SAVED / "qwen")
        request = study.packet.records[14]
        self.assertEqual(request["id"], study.ids["challenge", "c002"])
        self.assertEqual(request["prompt"].encode(), (SAVED / "c002-prompt.txt").read_bytes())
        raw = run.responses[request["id"]]
        self.assertEqual(parse_reply(raw), (None, "invalid_format"))
        self.assertTrue(raw["output"].endswith('}"'))
        self.assertIn('"citations":["' + request["id"] + '"]', raw["output"])
        self.assertIn('"value":"-0.120","unit":"m"', raw["output"])
        table = json.loads(request["prompt"].splitlines()[-1])["rows"]
        self.assertNotIn(request["id"], {r["id"] for r in table})
        self.assertIn(dict(id="B06", label="Měděný brod", value="-0.120", unit="m"), table)
        for name in ("corrections.md", "corrections.cs.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("~~~text\n" + raw["output"] + "\n~~~", text)
            self.assertIn("results/qwen/responses.jsonl#L15", text)
            self.assertIn(DIRECT, text)
