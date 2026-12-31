"""Versioned import must leave the original complete and the new table unscored."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.studio import bridge
from tests.test_world_guided import control, rows, seal
from veritas.world import engine, results, guided, trial
from veritas.studio import cli, legacy, projects
from veritas.studio.contracts import Invalid, digest, loads, unseal

ROOT = Path(__file__).resolve().parents[1]


def examples():
    table = rows()
    plain = engine.build(table, ["cs","en","ar","ja","bn"])
    yield results.save(plain, results.practice())
    yield results.save(plain, [])
    for lang in ("cs", "en", "ar", "ja"):
        quick = guided.select(table, lang, "quick")
        pending = control(quick)
        pending["replies"] = pending["replies"][:-1]
        yield guided.save(quick, "quick", [control(quick,"id"), pending])
        yield guided.save(quick, "quick", [control(quick,"id"), control(quick)])
        bigger = guided.select(table, lang, "stress")
        yield guided.save(bigger,"stress",[control(bigger,"id"),control(bigger),control(bigger)])
        plan = trial.design(table,lang,"six",["", "Double-check the cited row."])
        yield trial.save(plan,plan.blank())
        yield trial.save(plan,[control(arm) for arm in plan.arms])
        test = control(quick)
        test["replies"][0]["output"] = "Bad answer"
        yield guided.save(quick,"quick",[test])
    unicode_rows = [dict(table[0],id="Č1"),*table[1:]]
    p = engine.build(unicode_rows, ["cs"])
    yield results.save(p,results.practice())


def corruptions():
    valid = next(examples())
    data = json.loads(valid)
    yield b""
    yield b"{}"
    yield valid[:-1]
    yield b"\xef\xbb\xbf"+valid
    yield valid.replace(b'"schema":',b'"schema":"extra","schema":',1)
    yield valid.replace(b"071",b"072",1)
    yield seal(dict(data,score=100))
    yield seal(dict(data,project=dict(data["project"],requests_sha256="e"*64)))
    yield seal(dict(data,schema="veritas-ledger-project-v1"))
    p = guided.select(rows(),"en","quick")
    run = control(p)
    run["replies"][0]["id"] = "alien"
    yield seal(dict(json.loads(guided.save(p,"quick",[control(p)])),runs=[run]))


class Recovery(unittest.TestCase):
    def test_exact_input_answers_and_projection(self):
        for raw in examples():
            old = json.loads(raw)
            content = legacy.recover(raw)
            self.assertEqual(content["original.json"],raw)
            r = unseal(loads(content["recovery.json"]),legacy.RECEIPT)
            self.assertEqual(r["original_sha256"],sha256(raw).hexdigest())
            self.assertEqual(r["original_schema"],old["schema"])
            self.assertEqual(r["original_bytes"],len(raw))
            self.assertNotIn("PRIVATE_NAME", str(r))
            self.assertNotIn("Lunet",str(r))
            if "runs" in old:
                self.assertEqual(r["progress"], [len(item["replies"]) for item in old["runs"]])
                if any(n < r["questions"] for n in r["progress"]):
                    self.assertIsNone(r["passed"])
                else:
                    evaluate = trial.evaluate if old["schema"]==trial.SCHEMA else guided.evaluate
                    runs = evaluate(raw)[1]["runs"]
                    self.assertEqual(r["passed"], [run["summary"]["passed"] for run in runs])
            original = old["project"]["rows"]
            if original[0]["id"] == "Č1":
                self.assertIsNone(r["draft_sha256"])
                self.assertNotIn("studio.json",content)
                continue
            copy = unseal(loads(content["studio.json"]))
            self.assertEqual(digest(copy),r["draft_sha256"])
            case, scores = projects.restore(copy)
            self.assertEqual(scores, [])
            self.assertEqual(case["rows"],[dict(row, group=None) for row in original])
            self.assertEqual(case["query"]["match"],"071")

    def test_bad_data_and_no_overwrite(self):
        for raw in [*corruptions(), b" "*(legacy.MAX_SAVE+1)]:
            with self.assertRaises(Invalid):
                legacy.recover(raw)
        with TemporaryDirectory() as work, redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            src = Path(work)/"test.json"
            target = Path(work)/"copy"
            args = ["recover",str(src),"--out",str(target)]
            src.write_bytes(b"{}")
            self.assertEqual(cli.main(args),2)
            self.assertFalse(target.exists())
            data = next(examples())
            src.write_bytes(data)
            self.assertEqual(cli.main(args),0)
            self.assertEqual(cli.main(args),2)
            self.assertEqual(src.read_bytes(),data)
            self.assertEqual((target/"original.json").read_bytes(),data)
            self.assertTrue((target/"SHA256SUMS").is_file())

    def test_embedded_classic_is_pinned(self):
        bridge.check()
        self.assertNotIn(b"</script",bridge.generate().lower())

    @unittest.skipUnless(shutil.which("node"), "JavaScript parity requires Node.js")
    def test_browser_and_python_recovery_receipts_match(self):
        good = list(examples())
        bad = list(corruptions())
        values = [raw.decode() for raw in good+bad]
        expected = [dict(zip(("receipt","copy"),legacy.inspect(raw),strict=True)) for raw in good]
        for crypto in (True,False):
            job = subprocess.run(["node","tests/studio_legacy.cjs"],
                                 input=json.dumps(dict(values=values,crypto=crypto)).encode(),
                                 cwd=ROOT,timeout=90,capture_output=True)
            self.assertEqual(job.returncode,0,job.stderr.decode(errors="replace")[:2000])
            self.assertEqual(json.loads(job.stdout),expected+[None]*len(bad))


if __name__=="__main__":
    unittest.main()
