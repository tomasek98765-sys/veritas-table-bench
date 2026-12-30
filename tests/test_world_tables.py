"""Large, qualified table imports must agree across the app, CLI and saved projects."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.world.portable import core, script_data
from veritas.protocol import encoded
from veritas.world import cli, columns, engine, guided, trial

CSV = ("code;place;state;count;measure;spare\n"
       "2702872;Aurora city;Minnesota;1643;people;UNSELECTED\n"
       "4804672;Aurora city;Texas;1643;people;UNSELECTED\n"
       "4801324;Adrian city;Texas;136;people;UNSELECTED\n"
       "2700262;Adrian city;Minnesota;1219;people;UNSELECTED\n")
FIELDS = ["code", "place", "count", "measure"]


def wide(n=200):
    return "code,place,area,value,spare\n" + "".join(
        f"{i:04d},Lípa {i // 2},A{i % 2},{i},{'x'*380}UNSELECTED\n" for i in range(n))


def mapped(text):
    return columns.mapped(text, ["code", "place", "value"], fixed_unit="kg", qualifier="area")


class Projection(unittest.TestCase):
    def test_selected_only_and_verbatim_fips(self):
        rows = columns.mapped(CSV, FIELDS, qualifier="state")
        path = Path(__file__).resolve().parents[1] / "experiments/places/aurora.csv"
        self.assertEqual(engine.standard(rows).encode(), path.read_bytes())
        self.assertEqual(rows, columns.mapped(CSV, FIELDS[:3], qualifier="state", fixed_unit="people"))
        project = guided.select(rows, "cs", "all")
        self.assertEqual(len(project.cases), 12)
        self.assertNotIn(b"UNSELECTED", project.requests())
        self.assertNotIn(b"spare", project.requests())
        a = dict(id="2702872", label="Aurora city (Texas)")
        case, = [c for c in project.cases if c["query"] == a]
        self.assertEqual(case["gold"]["status"], "conflict")
        self.assertEqual(sorted(case["gold"]["citations"]), ["2702872", "4804672"])

    def test_qualifier_is_explicit_distinct_and_can_still_be_ambiguous(self):
        for key in (None, "code", "count", "place", "measure", "", "no-such-header"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                columns.mapped(CSV, FIELDS, qualifier=key)
        for text in (CSV.replace("Minnesota", " Texas"), CSV.replace("Minnesota", "TexAS"),
                     CSV.replace("Minnesota", ""), CSV.replace("Minnesota", "Texas "),
                     CSV.replace("Minnesota", "\u200e"), CSV.replace("Minnesota", "「a」"),
                     CSV.replace("Minnesota", "x" * 150), CSV.replace("Aurora city", ""),
                     CSV.replace("2702872", "4804672"), CSV.replace("Texas", "á").replace("Minnesota", "a\u0301")):
            with self.subTest(text=text[:70]), self.assertRaises(ValueError):
                columns.mapped(text, FIELDS, qualifier="state")

    def test_cli_build_practice_guide_and_trial_discard_private_column(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            table = folder / "raw.csv"
            table.write_bytes(CSV.encode())
            paths = ["--table", str(table), "--columns", *FIELDS, "--qualifier", "state"]
            for name in ("build", "practice", "guide", "trial"):
                out = folder / name
                lang = ["--languages", "en"] if name in ("build", "practice") else ["--language", "en"]
                with redirect_stdout(StringIO()):
                    self.assertEqual(cli.main([name, *paths, *lang, "--out", str(out)]), 0)
                data = b"\n".join(p.read_bytes() for p in out.rglob("*") if p.is_file())
                self.assertNotIn(b"UNSELECTED", data)
                self.assertNotIn(b"spare", data)
                self.assertIn(b"Aurora city (Texas)", data)
            for args in (["trial", "--test", str(folder / "trial/test.json")],
                         ["guide", "--demo", "--language", "cs"], ["build", "--table", str(table)]):
                out = folder / "blocked"
                with redirect_stderr(StringIO()):
                    self.assertEqual(cli.main([*args, "--qualifier", "state", "--out", str(out)]), 2)
                self.assertFalse(out.exists())

    def test_limit_applies_to_input_table_and_packet_independently(self):
        self.assertGreater(len(wide().encode()), 65536)
        rows = mapped(wide())
        self.assertEqual((len(rows), rows[0]["id"], rows[199]["label"]), (200, "0000", "Lípa 99 (A1)"))
        self.assertEqual(engine.parse_csv(engine.standard(rows)), rows)
        with self.assertRaises(ValueError):
            mapped(wide(201))
        with self.assertRaises(ValueError):
            mapped(wide() + "x" * engine.MAX_CSV)
        with self.assertRaisesRegex(ValueError, "JSON"):
            engine.checked_rows([dict(r, label=r["label"] + "大" * 80) for r in rows])
        with patch.object(engine, "_request", side_effect=AssertionError("expansion should be skipped")):
            with self.assertRaisesRegex(ValueError, "32 MiB"):
                engine.build(rows)
        full = guided.select(rows, "cs", "all")
        self.assertEqual(len(full.cases), 600)
        self.assertLess(len(full.requests()), engine.MAX_PACKET)
        self.assertNotIn(b"UNSELECTED", full.requests())
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            guided.select(rows, "cs", "stress-all")

    def test_short_test_selects_the_same_cases_before_request_expansion(self):
        rows = mapped(wide())
        with patch.object(engine, "_request", wraps=engine._request) as make:
            small = guided.select(rows, "de", "quick")
            self.assertEqual(make.call_count, 3)
        full = engine.build(rows, ["de"])
        ordered = sorted(full.cases, key=lambda x: x["group"])
        lookup = next(c["gold"]["pair"] for c in ordered if c["gold"]["status"] == "answer")
        absent = next(c["id"] for c in ordered if c["gold"]["status"] == "unknown")
        keep = [c for c in full.cases if c["gold"]["pair"] == lookup or c["id"] == absent]
        self.assertEqual(small.cases, keep)
        ids = {c["id"] for c in keep}
        self.assertEqual(small.packet.records, [r for r in full.packet.records if r["id"] in ids])
        self.assertTrue(all(len(json.loads(r["prompt"].splitlines()[-1])["rows"]) == 200
                            for r in small.packet.records))

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_browser_and_python_project_the_same_200_rows_and_requests(self):
        rows = mapped(wide())
        small = trial.design(rows, "cs", "stress-six", ["", "Check {qid}"])
        payload = script_data([CSV, FIELDS, wide(), wide(201), small.pin])
        js = core() + "\nconst fixture=" + payload + ";\n" + r"""
(async()=>{
  const [csv,fields,long,oversize,pin]=fixture, M=WorldColumns;
  const source=M.columns(csv);
  const a=M.mapped(source,fields,null,false,"state");
  const rows=M.mapped(M.columns(long),["code","place","value"],"kg",false,"area");
  for (const fail of [()=>M.mapped(source,fields),()=>M.mapped(source,fields,null,false,"count"),
       ()=>M.mapped(M.columns(csv.replaceAll("Minnesota","texas")),fields,null,false,"state"),
       ()=>M.mapped(M.columns(csv.replaceAll("Minnesota","")),fields,null,false,"state"),
       ()=>M.columns(oversize),()=>WorldCore.build(rows),()=>WorldGuided.select(rows,"cs","stress-all")]) {
    let rejected=false;
    try { await fail(); } catch(e) { rejected=e instanceof WorldCore.Problem; }
    if(!rejected) throw Error("unsafe or unexpected acceptance");
  }
  const state=await WorldTrial.design(rows,"cs","stress-six",["","Check {qid}"]);
  if(state.project.settings.requests_sha256!==pin) throw Error("different selected requests");
  const full=await WorldGuided.select(rows,"en","all");
  process.stdout.write(WorldCore.canonical([a,rows,full.settings.requests_sha256]));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        run = subprocess.run(["node", "--experimental-global-webcrypto", "-"], input=js.encode(),
                             capture_output=True, timeout=100)
        self.assertEqual(run.returncode, 0, run.stderr[:1000])
        self.assertNotIn(b"UNSELECTED", run.stdout)
        self.assertEqual(run.stdout, encoded([columns.mapped(CSV, FIELDS, qualifier="state"), rows,
                                              guided.select(rows, "en", "all").packet.sha256]))
