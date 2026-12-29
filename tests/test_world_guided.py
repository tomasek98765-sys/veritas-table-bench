"""Public tests for the guide, CI policy and private-input boundary."""
from __future__ import annotations

import contextlib
from io import StringIO
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from tools.world.portable import core, script_data
from veritas.protocol import digest, encoded
from veritas.world import LANGUAGES, cli, columns, gate, guided, results
from veritas.world.engine import MAX_CSV, MAX_OUTPUT, SAMPLE, build, parse_csv

CSV = ('\ufeffPrivate;Místo;Kód;Změna\r\n"DO_NOT_SEND;A";Lunet A;071;-3,50\r\n'
       'DO_NOT_SEND;Lunet B;71;-3,50\r\nDO_NOT_SEND;Varda;089;٠,۵\n')
FIELDS = ["Kód", "Místo", "Změna"]


def rows():
    return columns.mapped(CSV, FIELDS, fixed_unit="°C", comma=True)


def control(p, rule="both"):
    replies = []
    for req, pred in zip(p.packet.records, results.rules(p, rule), strict=True):
        replies.append(dict(id=req["id"], prompt_sha256=req["prompt_sha256"],
                            outcome="response", output=encoded(pred).decode()))
    return dict(name="PRIVATE_NAME", replies=replies)


def seal(obj):
    obj = {k: v for k, v in obj.items() if k != "sha256"}
    return encoded(dict(obj, sha256=digest(encoded(obj)))) + b"\n"


class Projection(unittest.TestCase):
    def test_select_printed_names_and_preserve_ids(self):
        self.assertEqual([r["id"] for r in rows()], ["071", "71", "089"])
        self.assertEqual([r["value"] for r in rows()], ["-3.50", "-3.50", "0.5"])
        self.assertEqual(rows()[0]["unit"], "°C")
        text = 'n\tk\tref\tv\t"person"\nA\tkg\t12\t0\tx\nB\tg\t13\t-2\ty'
        self.assertEqual(columns.mapped(text, ["ref", "n", "v", "k"])[1],
                         dict(id="13", label="B", value="-2", unit="g"))
        self.assertEqual(columns.mapped(SAMPLE, ["id", "label", "value", "unit"]), parse_csv(SAMPLE))
        with self.assertRaises(ValueError):
            parse_csv(CSV, comma=True)

    def test_reject_ambiguous_mappings_and_malformed_cells(self):
        for text in (CSV.replace("Private", "Kód"), CSV.replace("Private", "ko\u0301d"),
                     CSV.replace("Místo", ""), CSV.replace("Lunet B", 'Lunet "B'),
                     CSV.replace("Lunet B", '"Lunet\nB"'), CSV.replace("071", "71"),
                     CSV.replace("Lunet B", "Lunet A"), CSV.replace("71;", "71;extra;"),
                     CSV.replace("089;", "089;."), "x" * (MAX_CSV + 1)):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                columns.mapped(text, FIELDS, fixed_unit="m", comma=True)
        for cols, unit in ((["Kód"] * 3, "m"), (FIELDS, None), (FIELDS, " "),
                           (FIELDS + ["Private"], "k"), (["wrong", *FIELDS[1:]], "g")):
            with self.assertRaises(ValueError):
                columns.mapped(CSV, cols, fixed_unit=unit, comma=True)
        ambiguous = "a,b,c;d;e\n1,a,2;x;y\n2,b,3;w;z"
        with self.assertRaises(ValueError):
            columns.columns(ambiguous)
        self.assertEqual(columns.columns(ambiguous, "comma")[0], ["a", "b", "c;d;e"])

    def test_documented_ci_commands_check_both_directions_in_both_guides(self):
        docs = Path(__file__).resolve().parents[1] / "docs"

        def examples(filename):
            from experiments.anchor import receipts

            document = (docs / filename).read_text(encoding="utf-8")
            blocks = re.findall(r"~~~(sh|csv|yaml)\n(.*?)\n~~~", document, re.S)
            # Only this replay uses different registered requests in each guide.
            lang = "cs" if filename == "ci.cs.md" else "en"
            source = f"runs/anchor/A/ferries/{lang}"
            pin = receipts.frozen()[0]["ferries", lang].pin
            self.assertEqual(blocks.pop(2), ("sh", "\n".join((
                "python -BS -m experiments.anchor.verify --out runs/anchor",
                f"python -BS -m veritas.world diagnose {source}/blank.json --answers "
                f"{source}/captures/A.jsonl {source}/captures/B.jsonl --requests-sha256 {pin} --out runs/ferries",
                f"python -BS -m veritas.world gate runs/ferries/test.json --requests-sha256 {pin} "
                "--max-regressions 0 --max-new-unsupported 0 --max-invalid 0 --out runs/ferries-policy",
            ))))
            return blocks

        blocks = examples("ci.md")
        self.assertEqual(blocks, examples("ci.cs.md"))
        self.assertEqual([typ for typ, _ in blocks], ["sh", "sh", "csv", "sh", "sh", "sh", "yaml"])
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()):
            folder = Path(work)
            (folder / "readings.csv").write_bytes(blocks[2][1].encode() + b"\n")

            def command(line):
                tokens = shlex.split(line)
                self.assertEqual(tokens[:4], ["python", "-BS", "-m", "veritas.world"])
                args = [str(folder / t) if t.startswith("runs/") or t == "readings.csv" else t
                        for t in tokens[4:]]
                return cli.main(args)

            self.assertEqual([command(line) for line in blocks[0][1].splitlines()], [0, 0, 0])
            self.assertEqual(command(blocks[1][1]), 1)
            for name, changes, failures in (("accepted", (0, 12), 0), ("rejected", (12, 0), 3)):
                output = folder / "runs" / name
                data = json.loads((output / "gate.json").read_bytes())
                self.assertEqual(data["changes"], dict(regressions=changes[0], improvements=changes[1]))
                self.assertEqual(data["passed"], not failures)
                self.assertEqual(ET.parse(output / "junit.xml").getroot().get("failures"), str(failures))
            self.assertEqual(command(blocks[3][1]), 0)
            project, _ = results.restore((folder / "runs/readings/workspace.json").read_bytes())
            self.assertEqual([row["id"] for row in project.rows], ["071", "71"])
            self.assertNotIn(b"skip this", project.requests())
            self.assertEqual([command(line) for line in blocks[5][1].splitlines()], [0, 0])
            for code in ("en", "cs"):
                output = folder / "runs" / f"stability-{code}"
                project, mode, runs = guided.restore((output / "test.json").read_bytes())
                self.assertEqual((list(project.codes), mode, len(project.cases)), ([code], "stress", 12))
                self.assertEqual(runs, [dict(name="", replies=[])])
                self.assertEqual((output / "reader/requests.jsonl").read_bytes(), project.requests())
                self.assertNotIn(b'"gold"', project.requests())

    def test_cli_build_projects_before_export(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            table = folder / "input.csv"
            table.write_bytes(CSV.encode())
            out = folder / "packet"
            with contextlib.redirect_stdout(StringIO()):
                code = cli.main(["build", "--table", str(table), "--languages", "cs,en",
                                 "--columns", *FIELDS, "--fixed-unit", "°C", "--decimal-comma",
                                 "--out", str(out)])
            self.assertEqual(code, 0)
            for path in out.rglob("*"):
                if path.is_file():
                    self.assertNotIn(b"DO_NOT_SEND", path.read_bytes())
                    self.assertNotIn(b"Private", path.read_bytes())
            self.assertEqual((out / "reader/requests.jsonl").read_bytes(), build(rows(), ["cs", "en"]).requests())


class Guided(unittest.TestCase):
    def test_complete_pairs_and_same_selection_in_every_language(self):
        for mode, count in zip(guided.MODES, (3, 6, 9), strict=True):
            groups = []
            for language in LANGUAGES:
                p = guided.select(rows(), language, mode)
                self.assertEqual(len(p.cases), count)
                self.assertEqual([c["id"] for c in p.cases], [r["id"] for r in p.packet.records])
                groups.append(sorted(c["group"] for c in p.cases))
                raw = guided.save(p, mode, [control(p)])
                self.assertNotIn(b"DO_NOT_SEND", raw)
                self.assertNotIn(b'"gold"', raw)
                summary = guided.evaluate(raw)[1]["runs"][0]["summary"]
                self.assertEqual((summary["passed"], summary["pairs_passed"], summary["unknown_correct"]),
                                 (count, count // 3, count // 3))
            self.assertTrue(all(g == groups[0] for g in groups))

    def test_incomplete_files_resume_but_cannot_be_scored(self):
        p = guided.select(rows(), "ja", "quick")
        run = control(p)
        run["replies"].pop()
        data = guided.save(p, "quick", [run])
        self.assertEqual(guided.restore(data)[2], [run])
        with self.assertRaises(ValueError):
            gate.assess(data, min_exact=0)
        with self.assertRaises(ValueError):
            guided.restore(data + b"\n")
        for change in (lambda d: d.update(score=3),
                       lambda d: d["project"].update(languages=["cs"]),
                       lambda d: d["project"]["rows"][0].update(value="37"),
                       lambda d: d["runs"][0]["replies"].reverse(),
                       lambda d: d["runs"][0]["replies"][1].update(prompt_sha256="a" * 64),
                       lambda d: d["runs"][0]["replies"][0].update(outcome="timeout"),
                       lambda d: d["runs"][0].update(name="hidden\u202e"),
                       lambda d: d.update(mode="six"), lambda d: d.update(runs=[])):
            obj = json.loads(data)
            change(obj)
            with self.assertRaises(ValueError):
                guided.restore(seal(obj))
        run["replies"][0]["output"] = "é" * (MAX_OUTPUT // 2)
        with self.assertRaises(ValueError):
            guided.save(p, "quick", [run])

    def test_no_repair_or_loss_of_failing_attempts(self):
        p = guided.select(rows(), "en", "quick")
        run = control(p)
        a, b, c = run["replies"]
        a.update(output="~~~json\n{}\n~~~")
        b.update(output=c["output"])
        c.update(outcome="refusal", output=None)
        data = guided.save(p, "quick", [run])
        failed = guided.evaluate(data)[1]["runs"][0]
        self.assertEqual([failed["items"][q["id"]]["failure"] for q in p.cases],
                         ["invalid_format", "wrong_id", "refusal"])
        self.assertEqual(failed["summary"]["invalid"], 3)
        self.assertEqual(failed["summary"]["abstained"], 0)
        self.assertFalse(gate.assess(data, min_exact=0)["passed"])

    def test_gate_compares_real_denominators_and_hides_content(self):
        p = guided.select(rows(), "ar", "quick")
        a, b = control(p), control(p)
        b["replies"][0]["output"] = "private-invalid"
        data = guided.save(p, "quick", [a, b])
        self.assertTrue(gate.assess(data, min_exact=66, max_invalid=1)["passed"])
        self.assertFalse(gate.assess(data, min_exact=67, max_invalid=1)["passed"])
        res = gate.assess(data, min_exact=66, max_invalid=1, max_regressions=0, expected=p.packet.sha256)
        self.assertFalse(res["passed"])
        self.assertEqual(res["changes"], dict(regressions=1, improvements=0))
        xml = gate.junit(res)
        self.assertEqual(ET.fromstring(xml).attrib["failures"], "1")
        for hidden in ("PRIVATE_NAME", "Lunet", "private-invalid", "DO_NOT_SEND", "Varda", "°C"):
            self.assertNotIn(hidden.encode(), xml + encoded(res))
        with self.assertRaises(ValueError):
            gate.assess(data, expected="0" * 64)
        with self.assertRaises(ValueError):
            gate.assess(guided.save(p, "quick", [a]), max_regressions=0)
        with self.assertRaises(ValueError):
            gate.assess(data, external=["{}"])

    def test_gate_works_on_existing_workspaces_and_new_ci_captures(self):
        p = build(rows(), ["en", "cs"])
        demo = results.save(p, results.practice())
        self.assertEqual(gate.assess(demo)["source"], "practice")
        with self.assertRaises(ValueError):
            gate.assess(demo, expected=p.packet.sha256)
        captures = ["".join(encoded(a).decode() + "\n" for a in control(p, key)["replies"])
                    for key in ("both", "id")]
        blank = results.save(p, [])
        self.assertTrue(gate.assess(blank, external=captures[:1], expected=p.packet.sha256)["passed"])
        assessed = gate.assess(blank, external=captures, min_exact=0, max_unsupported=0)
        self.assertFalse(assessed["passed"])
        self.assertGreater(assessed["changes"]["regressions"], 0)
        with self.assertRaises(ValueError):
            gate.assess(blank)
        with self.assertRaises(ValueError):
            gate.assess(demo, external=captures)

    def test_cli_exit_codes_and_no_overwrite(self):
        p = guided.select(rows(), "en", "quick")
        with TemporaryDirectory() as work, contextlib.redirect_stdout(StringIO()), contextlib.redirect_stderr(StringIO()):
            path = Path(work) / "test.json"
            out = Path(work) / "ci"
            path.write_bytes(guided.save(p, "quick", [control(p), control(p, "id")]))
            self.assertEqual(cli.main(["gate", str(path), "--max-regressions", "0", "--out", str(out)]), 1)
            first = (out / "gate.json").read_bytes()
            self.assertFalse(json.loads(first)["passed"])
            self.assertIn(b"regressions", (out / "junit.xml").read_bytes())
            self.assertEqual(cli.main(["gate", str(path), "--out", str(out)]), 2)
            self.assertEqual((out / "gate.json").read_bytes(), first)
            self.assertEqual(cli.main(["gate", str(path), "--min-exact", "0"]), 0)
            path.write_bytes(b'{"private":"not a test"}')
            self.assertEqual(cli.main(["gate", str(path)]), 2)

    @unittest.skipUnless(shutil.which("node"), "Node for cross-engine parity")
    def test_web_and_python_session_bytes_prompts_and_scores(self):
        cases = []
        for lang in LANGUAGES:
            for mode in guided.MODES:
                p = guided.select(rows(), lang, mode)
                a, b = control(p), control(p, "id")
                b["replies"][0].update(outcome="timeout", output=None)
                b["replies"][1].update(output="line 1\nline 2")
                data = guided.save(p, mode, [a, b])
                score = guided.evaluate(data)[1]
                cases.append([lang, mode, digest(data), digest(encoded(score["runs"]))])
        payload = script_data(dict(csv=CSV, cols=FIELDS, cases=cases))
        script = core() + "\nconst fixture=" + payload + ";\n" + Path(__file__).with_name(
            "world_guided.cjs").read_text(encoding="utf-8")
        check = subprocess.run([shutil.which("node"), "-"], input=script.encode(),
                               capture_output=True, timeout=60)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace")[:2000])
        self.assertEqual(check.stdout.strip(), b"42")
