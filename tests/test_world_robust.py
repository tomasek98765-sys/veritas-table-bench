"""Tests for current and previous guided sessions. Controls here are deterministic rules."""
from __future__ import annotations

import contextlib
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.world.portable import core, script_data
from veritas.protocol import encoded, digest
from veritas.world import LANGUAGES, cli, guided, gate, results, robust
from veritas.world.engine import parse_csv

ROOT = Path(__file__).resolve().parents[1]
TABLE = 'id,label,value,unit\n01,{id} Hill,4.0,L\n1,Valley {label},4.0,L\n6,Slope,-3.5,L\n'


def control(p, strategy):
    answers = results.rules(p, "id" if strategy == "id" else "both")
    replies = []
    for case, req, answer in zip(p.cases, p.packet.records, answers, strict=True):
        if strategy != "wrong":
            answer["id"] = case.get("echo", case["id"])
        response = dict(id=req["id"], prompt_sha256=req["prompt_sha256"], outcome="response",
                        output=encoded(answer).decode())
        v = case.get("variant", 0)
        if strategy == "flips" and v & 1:
            response.update(output=encoded(dict(answer, status="abstain", value=None, unit=None,
                                                citations=[])).decode())
        if strategy == "gaps" and v & 2:
            response.update(output=None, outcome="timeout")
        replies.append(response)
    return dict(name=strategy, replies=replies)


class Robustness(unittest.TestCase):
    def test_registered_projection_and_constant_echo(self):
        exp = ROOT / "experiments/relay"
        rows = parse_csv((exp / "relays.csv").read_text(encoding="utf-8"))
        packet = b""
        for code in ("cs", "en"):
            p = guided.select(rows, code, "stress-all")
            self.assertEqual(len(p.cases), 48)
            packet += p.requests()
            self.assertEqual(len({case["echo"] for case in p.cases}), 12)
            for case, request in zip(p.cases, p.packet.records, strict=True):
                body = json.loads(request["prompt"].splitlines()[-1])
                self.assertEqual(body["questions"][0]["id"], case["echo"])
                self.assertNotIn(request["id"], request["prompt"])
                self.assertEqual(body["rows"], rows[::-1] if case["variant"] & 1 else rows)
        self.assertEqual(packet, (exp / "requests.jsonl").read_bytes())

    def test_crossed_groups_and_failures(self):
        self.assertEqual(set(robust.ALTERNATE), set(LANGUAGES))
        p = guided.select(parse_csv(TABLE), "ar", "stress")
        runs = [control(p, key) for key in ("both", "id", "flips", "gaps", "wrong")]
        data = guided.save(p, "stress", runs)
        self.assertIn(guided.V2.encode(), data)
        self.assertNotIn(b'"gold"', data)
        scored = guided.evaluate(data)[1]["runs"]
        self.assertEqual(scored[0]["stability"]["all_passed"], 3)
        self.assertEqual(scored[2]["stability"]["order"],
                         dict(total=6, comparable=6, changed=6, losses=6, gains=0))
        self.assertEqual(scored[2]["stability"]["mixed"], 3)
        gap = scored[3]["stability"]["wording"]
        self.assertEqual((gap["losses"], gap["changed"], gap["comparable"]), (6, 0, 0))
        self.assertEqual(scored[4]["summary"]["invalid"], 12)
        self.assertEqual({x["failure"] for x in scored[4]["items"].values()}, {"wrong_id"})
        self.assertEqual(scored[4]["stability"]["none_passed"], 3)
        self.assertEqual(gate.assess(data)["candidate"], "E")
        only = guided.save(p, "stress", runs[:3])
        self.assertTrue(gate.assess(only, min_exact=50, max_order_flips=6, max_wording_flips=0)["passed"])
        self.assertFalse(gate.assess(only, min_exact=50, max_order_flips=5)["passed"])
        self.assertEqual(gate.assess(only)["changes"], {"regressions": 6, "improvements": 0})
        with self.assertRaises(ValueError):
            guided.save(p, "stress", runs + runs[:1])
        with self.assertRaises(ValueError):
            robust.summarize(p.cases[:-1], scored[0]["items"])
        with self.assertRaises(ValueError):
            guided.save(p, "quick", runs)
        # A different routing ticket or prompt SHA cannot be used with the same visible ID.
        tampered = json.loads(data)
        a = tampered["runs"][0]["replies"]
        index = next(i for i, c in enumerate(p.cases) if i and c["echo"] == p.cases[0]["echo"])
        a[0], a[index] = a[index], a[0]
        del tampered["sha256"]
        with self.assertRaises(ValueError):
            guided.restore(encoded(dict(tampered, sha256=digest(encoded(tampered)))) + b"\n")

    def test_join_old_and_new_only_with_exact_alignment(self):
        p = guided.select(parse_csv(TABLE), "cs", "all")
        a, b = [control(p, key) for key in ("both", "id")]
        single, pair = [guided.save(p, "all", group) for group in ([a], [b, a])]
        self.assertEqual(json.loads(single)["schema"], "veritas-guided-test-v1")
        self.assertEqual(json.loads(pair)["schema"], "veritas-guided-test-v1")
        three = guided.combine(single, pair)
        five = guided.combine(three, pair)
        self.assertEqual(guided.restore(five)[2], [a, b, a, b, a])
        self.assertEqual(guided.save(*guided.restore(five)), five)
        with self.assertRaises(ValueError):
            guided.combine(five, single)
        with self.assertRaises(ValueError):
            guided.combine(single, guided.save(p, "all", [dict(name="", replies=[])]))
        other = guided.select(parse_csv(TABLE), "en", "all")
        with self.assertRaises(ValueError):
            guided.combine(single, guided.save(other, "all", [control(other, "id")]))
        with self.assertRaises(ValueError):
            gate.assess(five, max_order_flips=0)

    def test_cli_build_and_ingest(self):
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()), contextlib.redirect_stderr(StringIO()) as err:
            base = Path(work)
            cmd = ["guide", "--demo", "--language", "cs", "--mode", "stress"]
            self.assertEqual(cli.main(cmd + ["--out", str(base / "input")]), 0)
            p, _, _ = guided.restore((base / "input/test.json").read_bytes())
            self.assertEqual(p.requests(), (base / "input/reader/requests.jsonl").read_bytes())
            self.assertNotIn(b'"gold"', p.requests())
            paths = []
            for i, k in enumerate(("id", "both", "gaps", "flips", "both")):
                path = base / f"{i}.jsonl"
                path.write_bytes(b"".join(encoded(row) + b"\n" for row in control(p, k)["replies"]))
                paths.append(str(path))
            args = cmd + ["--answers", *paths, "--requests-sha256", p.packet.sha256, "--out", str(base / "out")]
            self.assertEqual(cli.main(args), 0)
            data = (base / "out/test.json").read_bytes()
            self.assertEqual(guided.evaluate(data)[1], json.loads((base / "out/report.json").read_bytes()))
            self.assertTrue(gate.assess(data, max_order_flips=0, max_wording_flips=0)["passed"])
            for edit in (lambda: args, lambda: args[:-3] + ["f"*64, "--out", str(base / "bad")]):
                self.assertEqual(cli.main(edit()), 2)
            Path(paths[0]).write_text("PRIVATE_INPUT", encoding="utf-8")
            self.assertEqual(cli.main(args[:-1] + [str(base / "bad")]), 2)
            self.assertNotIn("PRIVATE_INPUT", err.getvalue())
            self.assertFalse((base / "bad").exists())

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_five_readers_in_fourteen_languages(self):
        fixtures = []
        rows = parse_csv(TABLE)
        for code in LANGUAGES:
            for mode in robust.MODES:
                p = guided.select(rows, code, mode)
                runs = [control(p, k) for k in ("both", "id", "flips", "gaps", "wrong")]
                raw = guided.save(p, mode, runs)
                fixtures.append([code, mode, p.packet.sha256, digest(raw), digest(encoded(guided.evaluate(raw)[1]["runs"]))])
        body = core() + "\nconst fixture=" + script_data([rows, fixtures]) + ";\n"
        body += (ROOT / "tests/world_robust.cjs").read_text(encoding="utf-8")
        check = subprocess.run(["node", "-"], input=body.encode(), capture_output=True, timeout=100)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace")[:2000])
        self.assertEqual(check.stdout.strip(), b"28")
