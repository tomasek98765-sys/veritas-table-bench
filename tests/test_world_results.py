from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.world.cli import main
from veritas.world.engine import SAMPLE, build, parse_csv
from veritas.world.results import practice, report, restore, rules, save, score
from veritas.protocol import encoded, object_from
from veritas.scoring import evaluate


def jsonl(data):
    return "".join(encoded(r).decode() + "\n" for r in data)


def capture(project):
    return [dict(id=r["id"], prompt_sha256=r["prompt_sha256"], outcome="response",
                 output=encoded(p).decode()) for r, p in zip(project.packet.records,
                                                             rules(project, "both"), strict=True)]


class WorldResults(unittest.TestCase):
    def setUp(self):
        self.p = build(parse_csv(SAMPLE), ["ur", "ja", "de"])

    def test_controls_match_original_scorer(self):
        p = build(self.p.rows)
        runs = report(p, practice())["runs"]
        self.assertEqual(len(runs), 2)
        for run, n in zip(runs, [84, 168], strict=True):
            self.assertEqual(run["summary"]["passed"], n)
            self.assertEqual(len(run["pairs"]), 91)
            self.assertTrue(all(v["passed"] == n // 14 for v in run["languages"].values()))
            self.assertTrue(all(v["comparable"] == v["total"] == 12 for v in run["pairs"]))
            official = evaluate([c["gold"] for c in p.cases], rules(p, run["kind"]))
            for field, value in official["summary"].items():
                self.assertEqual(run["summary"][field], value)
            for item in official["results"]:
                self.assertEqual({k: run["items"][item["id"]][k] for k in item}, item)
            self.assertEqual(sum(pair["different"] for pair in run["pairs"]), 0)
            from_file = score(p, {"answers": jsonl(list(reversed(rules(p, run["kind"]))))})
            self.assertEqual(from_file, dict(run, kind="predictions"))
            self.assertTrue(all(pair["same_failed"] == 12 - n // 14 for pair in run["pairs"]))

    def test_direction_evidence_and_decimals(self):
        replies = rules(self.p, "both")
        for c, a in zip(self.p.cases, replies, strict=True):
            if a["status"] == "conflict":
                a["citations"].reverse()
            if a["status"] == "answer":
                a["value"] = "+" + a["value"].replace(".", ",") + "00"
                if c["lang"] == "ja" and a["citations"] == ["K-22"]:
                    a["citations"] = ["K-36"]
                if c["lang"] == "ur" and a["citations"] == ["K-45"]:
                    a.update(value="23.0000000000000000000000001", unit="mg")
        r = score(self.p, {"answers": jsonl(replies)})
        self.assertEqual(r["summary"]["passed"], 34)
        self.assertEqual(r["summary"]["decision_correct"], 36)
        self.assertEqual(r["summary"]["grounded"], 23)
        self.assertEqual(r["summary"]["bad_citations"], 1)
        self.assertEqual(r["summary"]["pairs_passed"], 10)
        pair, = [v for v in r["pairs"] if v["left"] == "ja" and v["right"] == "ur"]
        for k in ("value_changed", "unit_changed", "citations_changed", "left_only", "right_only"):
            self.assertEqual(pair[k], 1)
        self.assertEqual(pair["different"], 2)
        self.assertEqual(pair["both_passed"], 10)

    def test_first_reply_failures_and_abstention(self):
        data = capture(self.p)
        data[0].update(output="{}")
        data[1].update(output="")
        data[2].update(output=data[3]["output"])
        data[3].update(outcome="timeout", output=None)
        data[4].update(outcome="refusal", output=None)
        data[5].update(output=encoded(dict(id=data[5]["id"], status="abstain", value=None,
                                           unit=None, citations=[])).decode())
        data[6].update(output='{"status":"answer",' + data[6]["output"][1:])
        r = score(self.p, {"answers": jsonl(data)})
        self.assertEqual(r["summary"]["passed"], 29)
        self.assertEqual(r["summary"]["invalid"], 6)
        self.assertEqual(r["summary"]["abstained"], 1)
        for i, err in enumerate(("invalid_format", "empty", "wrong_id", "timeout",
                                 "refusal", "abstained", "invalid_format")):
            item = r["items"][data[i]["id"]]
            self.assertIn(err, item["errors"])
            if err != "abstained":
                self.assertIsNone(item["prediction"])
                self.assertEqual(item["failure"], err)
        for pair in r["pairs"]:
            self.assertEqual(pair["total"], 12)
            self.assertLess(pair["comparable"], 12)
            self.assertEqual(pair["same_failed"], 0)

    def test_malformed_runs_never_switch_to_a_valid_subset(self):
        data = capture(self.p)
        predictions = rules(self.p, "both")
        for rows in (data[:-1], data + data[1:2], data[1:] + data[1:2],
                     [dict(data[0], prompt_sha256="bad")] + data[1:],
                     [dict(data[0], outcome="refusal")] + data[1:],
                     [dict(data[0], outcome="missing")] + data[1:],
                     [dict(data[0], output=None)] + data[1:],
                     [predictions[0]] + data[1:], predictions[1:] + predictions[1:2],
                     [dict(predictions[0], value=10)] + predictions[1:]):
            with self.assertRaises(ValueError):
                score(self.p, {"answers": jsonl(rows)})
        for raw in ("", " " * (2 * 1024 * 1024 + 1), jsonl(predictions) + "\n",
                    '{"id":"other",' + jsonl(predictions)[1:], '[bad]\n' + jsonl(predictions[1:])):
            with self.assertRaises(ValueError):
                score(self.p, {"answers": raw})

    def test_restore_cannot_hide_a_score(self):
        for sources in ([], practice(), [{"answers": jsonl(capture(self.p))}]):
            data = save(self.p, sources)
            self.assertEqual(restore(data), (self.p, sources))
            self.assertNotIn(b'"passed"', data)
            obj = object_from(data.decode(), "input")
            for edited in (data.removesuffix(b"\n"), data + b"\n", data.replace(b"K-22", b"K-99"),
                           data.replace(b'"de"', b'"cs"'), encoded(dict(obj, passed=True)) + b"\n"):
                with self.assertRaises(ValueError):
                    restore(edited)
        for wrong in ([{"rule": "id"}], [practice()[0], {"answers": ""}], practice() * 2, ["test"]):
            with self.assertRaises(ValueError):
                report(self.p, wrong)

    def test_offline_cli_and_non_overwrite(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            target = Path(tmp) / "demo"
            cmd = ["practice", "--languages", "de,ja,ur", "--out", str(target)]
            self.assertEqual(main(cmd), 0)
            workspace = str(target / "workspace.json")
            packet = target / "reader" / "requests.jsonl"
            self.assertEqual(packet.read_bytes(), self.p.requests())
            self.assertEqual(main(cmd), 2)
            verify = ["verify", workspace, "--requests", str(packet), "--report", str(target / "report.json")]
            self.assertEqual(main(verify), 0)
            self.assertEqual(main(["score", workspace, str(target / "practice-both.jsonl"),
                                   "--out", str(Path(tmp) / "review")]), 0)
            packet.write_bytes(packet.read_bytes() + b"\n")
            self.assertEqual(main(verify), 2)
            self.assertEqual(main(cmd), 2)
            self.assertNotEqual(packet.read_bytes(), self.p.requests())


if __name__ == "__main__":
    unittest.main()
