"""Cross-engine tests run without a browser or external services."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veritas.world import LANGUAGES
from veritas.world.engine import SAMPLE, build, parse_csv
from tools.world.page import interface, tutorial
from tools.world.portable import HERE, PROGRAM, core, program
from veritas.world.results import practice, report, rules, save
from veritas.protocol import digest, encoded

NODE = shutil.which("node")


def packet_case(csv, codes, track, prompts, comma=False, corrupted=False):
    p = build(parse_csv(csv, comma=comma), codes, track=track, prompts=prompts)
    if corrupted:
        captured = []
        preds = rules(p, "both")
        for i, (req, pred) in enumerate(zip(p.packet.records, preds, strict=True)):
            item = dict(id=req["id"], prompt_sha256=req["prompt_sha256"],
                        outcome="response", output=encoded(pred).decode())
            if i < 4:
                item.update(outcome=("timeout", "refusal", "transport_error", "context_limit")[i], output=None)
            elif i < 10:
                item["output"] = ("  ", "null", '{"id":"x","id":"y"}', "bad\nline", "\ufeff{}",
                                  encoded(preds[0]).decode())[i - 4]
            elif i == 10:
                item["output"] = encoded(dict(pred, value=None, unit=None, status="abstain", citations=[])).decode()
            elif i % 13 == 0 and pred["status"] == "answer":
                item["output"] = encoded(dict(pred, unit="?", value="−0,00001")).decode()
            elif i % 3 == 0 and pred["status"] == "answer":
                item["output"] = encoded(dict(pred, value=pred["value"].replace(".", ","))).decode()
            captured.append(item)
        sources = [dict(answers="".join(encoded(a).decode() + "\n" for a in captured)),
                   dict(answers="\ufeff" + "\r\n".join(encoded(a).decode() for a in reversed(preds)))]
    else:
        sources = practice()
    return dict(csv=csv, comma=comma, codes=codes, track=track, prompts=prompts, sources=sources,
                workspace=save(p, sources).decode(), packet=p.packet.sha256,
                report=digest(encoded(report(p, sources))))


class PortableLanguageTests(unittest.TestCase):
    @unittest.skipUnless(NODE, "Node is optional")
    def test_browser_language_fallback_shortcuts_storage_and_reset(self):
        test = Path(__file__).with_name("world_locale.cjs").read_text(encoding="utf-8")
        locale = (HERE / "locale.js").read_text(encoding="utf-8")
        script = "const WorldData={codes:" + json.dumps(LANGUAGES) + "};\n" + locale + "\n" + test
        run = subprocess.run([NODE, "-"], input=script.encode(), capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr[:1600])

    def test_complete_native_labels(self):
        ui = interface()
        self.assertEqual(list(ui), list(LANGUAGES))
        for code in LANGUAGES:
            self.assertEqual(len(ui[code]), 130)
            self.assertEqual(ui[code].keys(), ui["cs"].keys())
        self.assertEqual(len({t["lead"] for t in ui.values()}), len(LANGUAGES))
        self.assertEqual([next(i for i, c in enumerate(t["choices"]) if c["passed"])
                          for t in tutorial()["lessons"]], [1, 2, 0])

    def test_reproducible_stdlib_zipapp(self):
        self.assertEqual(program(), program())
        with TemporaryDirectory() as name:
            folder = Path(name)
            (folder / PROGRAM).write_bytes(program())
            for args in (["languages"], ["practice", "--out", "demo"],
                         ["verify", "demo/workspace.json", "--report", "demo/report.json",
                          "--requests", "demo/reader/requests.jsonl"]):
                run = subprocess.run([sys.executable, "-IBS", "-X", "utf8", PROGRAM, *args], cwd=folder,
                                     capture_output=True, timeout=60)
                self.assertEqual(run.returncode, 0, run.stderr)
            expected = build(parse_csv(SAMPLE))
            self.assertEqual((folder / "demo/reader/requests.jsonl").read_bytes(), expected.requests())
            self.assertEqual((folder / "demo/workspace.json").read_bytes(), save(expected, practice()))

    @unittest.skipUnless(NODE, "Node is optional")
    def test_browser_engine_matches_python(self):
        matrix = [packet_case(SAMPLE, LANGUAGES, track, mode, corrupted=track == "structured")
                  for track in ("text", "structured") for mode in ("match", "en", "ja")]
        special = ("id;label;value;unit\n"
                   "QX0;أحمر;−٠,٠;كغ\n"
                   "क१;東京;১,৫০০;kg\n"
                   "B;{id} </script> & <b>Тест</b>;９,０;ℓ\n"
                   "ع;میرا نام;۰,۰۲;mg\n")
        for code in LANGUAGES:
            matrix.append(packet_case(special, ["ja", "ar", "bn"], "text", code, True, True))
        matrix.append(packet_case(SAMPLE, ["de"], "structured", "ur"))
        for case in matrix:
            self.assertEqual(len(case["packet"]), 64)
        with TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "matrix.json").write_bytes(encoded(matrix))
            runner = Path(__file__).with_name("world_core.cjs").read_text(encoding="utf-8")
            before = 'Object.defineProperty(globalThis,"crypto",{value:undefined});\n'
            for prefix, options in (("", []), (before, ["--offline"])):
                with self.subTest(backend=options):
                    (folder / "test.cjs").write_bytes((prefix + core() + "\n" + runner).encode())
                    run = subprocess.run([NODE, "test.cjs", *options], cwd=folder,
                                         capture_output=True, timeout=90)
                    self.assertEqual(run.returncode, 0, run.stderr[:1600])
                    self.assertIn(b"21 cases", run.stdout)


if __name__ == "__main__":
    unittest.main()
