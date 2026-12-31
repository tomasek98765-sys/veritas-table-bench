from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from veritas.studio import Invalid, digest, evaluate, matches, reply
from veritas.studio.cli import main
from veritas.studio.contracts import CASE, TRACE, read, write
from veritas.studio.examples import invoice, sample, task
from veritas.studio.kit import regression
from veritas.studio.reports import files
from veritas.studio.runner import POLICIES, amount_first, exact, minimize, run
from veritas.studio.variants import RECIPES, NotApplicable, reference, validate_variant, variant


class Runner(unittest.TestCase):
    def test_correct_script_must_both_act_and_stop(self):
        for group, decision in (("single","paid"),("two","clarify"),("none","missing")):
            c=task(group)
            entry=run(c,exact)
            self.assertEqual(entry["mode"],"fresh")
            self.assertEqual(entry["result"]["status"],"pass")
            self.assertEqual(entry["trace"]["answer"]["action"],decision)
            self.assertEqual(run(c,POLICIES["decline"])["result"]["status"],"fail")
        c=task("two")
        self.assertEqual(run(c,exact,clarification="F-191")["result"]["target"],"F-191")
        with self.assertRaises(Invalid):
            run(c,exact,clarification="F-182")

    def test_retries_and_no_receipt(self):
        for failures,status in (([1],"incomplete"),([2],"pass"),([2,3],"incomplete")):
            record=run(task(),exact,failures=failures)
            self.assertEqual(record["result"]["status"],status)
            self.assertEqual(len(record["result"]["tool_errors"]),len(failures))
        self.assertEqual(run(task(),lambda *_:None)["result"]["status"],"fail")

    def test_malicious_table_text_does_not_enter_shared_files(self):
        c=task()
        secret="PRIVATE <script>私人</script>"
        c["rows"][0]["company"]=secret
        c["rows"][0]["id"]="PrivateID"
        record=run(c,amount_first)
        self.assertEqual(record["result"]["first"]["row"],"PrivateID")
        shared=files([record["result"]])
        self.assertEqual(set(shared),{"junit.xml","summary.json","report.html"})
        for value in shared.values():
            self.assertNotIn(b"PRIVATE",value)
            self.assertNotIn(b"PrivateID",value)
            self.assertNotIn(b"ALFA",value)
            self.assertNotIn(b"F-184",value)
            self.assertNotIn(digest(c).encode(),value)
        self.assertEqual(ET.fromstring(shared["junit.xml"]).attrib["failures"],"1")

    def test_mutation_by_a_callback_does_not_change_the_reference(self):
        c=task()
        def tamper(packet,tools):
            packet["rows"][1]["company"]="BETA"
            packet["query"].clear()
            tools.search()[1]["status"]="paid"
            return reply("paid","F-184")
        result=run(c,tamper)
        self.assertEqual(result["result"]["status"],"fail")
        self.assertEqual(c,task())
        self.assertEqual(result["trace"]["after"],c["rows"])

    def test_independent_reference_and_lineage(self):
        c=task()
        observed=set()
        for recipe in RECIPES:
            record=variant(c,recipe)
            mutated=validate_variant(c,record)
            observed.add(record["case_sha256"])
            self.assertEqual(mutated,variant(c,recipe)["task"])
            self.assertEqual(reference(mutated),matches(mutated))
            self.assertEqual(record["changed"],recipe in ("duplicate","remove_match","new_source"))
            self.assertEqual(run(mutated,exact)["result"]["status"],"pass")
        self.assertEqual(len(observed),len(RECIPES))
        self.assertEqual(c,task())
        with self.assertRaises(Invalid):
            validate_variant(c,dict(record,recipe="new_source"))
        c["query"]["invoice"]="F-184"
        self.assertEqual(variant(c,"new_source")["task"]["query"]["invoice"],"N-001")
        with self.assertRaises(NotApplicable):
            variant(c,"duplicate")
        c["rows"][1]["company"]=c["query"]["company"]="O'Reilly \"佐藤\""
        c["rows"][1]["amount"]=c["query"]["amount"]="999999999999.99"
        self.assertEqual(reference(c),["F-184"])

    def test_reduction_reruns_every_candidate_and_preserves_input(self):
        c,t=sample("rollback")
        counter=[]
        def logged(packet,tools):
            counter.append(packet["id"])
            return amount_first(packet,tools)
        reduced=minimize(c,t,logged,repeats=3)
        self.assertTrue(reduced["reproduction"])
        self.assertEqual(reduced["runs"],len(counter))
        self.assertEqual(len(counter),9)
        self.assertEqual([x["hits"] for x in reduced["log"]],[3,3,3])
        self.assertEqual(len(reduced["reduced"]["rows"]),2)
        self.assertEqual((c,t),sample("rollback"))
        self.assertEqual(evaluate(c,t)["first"],dict(code="forbidden_write",step=2,row="F-182"))
        self.assertTrue(minimize(c,t,logged,limit=1)["budget_hit"])
        gone=minimize(c,t,exact)
        self.assertFalse(gone["reproduction"])
        self.assertEqual(gone["runs"],1)
        self.assertEqual(gone["reduced"],c)
        for scenario in ("correct","unavailable","missing_step"):
            with self.assertRaises(Invalid):
                minimize(*sample(scenario),logged)

    def test_unstable_policy_keeps_nonmatching_runs(self):
        counts=[]
        def intermittent(packet,tools):
            counts.append(packet)
            return (amount_first if len(counts)%2 else exact)(packet,tools)
        c,t=sample("rollback")
        result=minimize(c,t,intermittent,repeats=4,min_hits=2)
        self.assertEqual([r["hits"] for r in result["log"]],[2,2,2])
        self.assertTrue(all(len(r["observations"])==4 for r in result["log"]))
        with self.assertRaises(Invalid):
            minimize(c,dict(t,origin="model"),intermittent)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for simulation parity")
    def test_scripts_and_reductions_match_the_browser(self):
        requests, expected = [], []
        c,t=sample("rollback")
        for candidate in [c] + [variant(c,n)["task"] for n in RECIPES]:
            for policy,callback in POLICIES.items():
                for options in ({}, {"failures":[1]}, {"failures":[2]}, {"failures":[2,3]}):
                    requests.append(dict(task=candidate,policy=policy,options=options))
                    expected.append(run(candidate,callback,**options))
        for policy in ("exact","amount-first"):
            requests.append(dict(task=c,trace=t,policy=policy))
            expected.append(minimize(c,t,POLICIES[policy]))
        requests.append(dict(task=task("two"),policy="exact",options={"clarification":"F-191"}))
        expected.append(run(task("two"),exact,clarification="F-191"))
        program = Path(__file__).with_name("studio_sim.cjs")
        data=subprocess.check_output(["node",str(program)],input=json.dumps(requests).encode())
        results=list(map(json.loads,data.splitlines()))
        self.assertEqual(len(results),len(expected))
        for case,(wanted,actual) in enumerate(zip(expected,results)):
            with self.subTest(case=case):
                self.assertEqual(wanted,actual)

    def test_external_case_cannot_be_a_direct_copy(self):
        c,t=sample("rollback")
        for other in (c,dict(c,id="different"),variant(c,"unrelated")["task"]):
            with self.assertRaises(Invalid):
                regression(c,t,separate=other)


class DeveloperWorkflow(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.commands=[]

    def cli(self, *args, status=0):
        with redirect_stdout(StringIO()) as out,redirect_stderr(StringIO()) as err:
            result=main([str(a) for a in args])
        self.assertEqual(result,status,(args,out.getvalue(),err.getvalue()))
        return out.getvalue()

    def test_cli_separates_artifacts_and_codes(self):
        root=self.root
        for name,status in [("correct",0),("claim_only",1),("missing_step",3)]:
            p=root/name
            self.cli("example",name,"--out",p)
            self.cli("example",name,"--out",p,status=2)
            pub=root/("share-"+name)
            self.cli("replay",p/"case.json",p/"trace.json","--out",pub,status=status)
            summary=json.loads((pub/"summary.json").read_bytes())
            self.assertEqual(summary["scored"],int(status!=3))
            self.assertEqual(ET.parse(pub/"junit.xml").getroot().get("skipped"),str(int(status==3)))
            self.cli("run",p/"case.json","--policy","exact","--private-out",root/("run-"+name))
        c=root/"correct"/"case.json"
        self.cli("variant",c,"--recipe","duplicate","--out",root/"dup")
        self.cli("replay",root/"dup"/"case.json",root/"correct"/"trace.json",status=2)
        self.cli("run",c,"--policy","exact","--out",root/"out","--private-out",root/"out"/"s",status=2)
        self.assertFalse((root/"out").exists())

    def test_end_to_end_kit_outside_repo_without_dependencies(self):
        start=self.root/"base"
        small=self.root/"small"
        kit=self.root/"kit"
        self.cli("example","--out",start)
        self.cli("reduce",start/"case.json",start/"trace.json","--policy","amount-first","--out",small)
        c,t=read(small/"case.json",CASE),read(small/"trace.json",TRACE)
        self.assertEqual(len(c["rows"]),2)
        self.assertEqual(evaluate(c,t)["first"]["code"],"forbidden_write")
        # A separate authored fixture, not an unseen benchmark.
        other=dict(task(),id="t17",rows=[invoice("S4","ORION","27","CHF"),invoice("S9","VIE","27","CHF")],
                   query=dict(company="VIE",amount="27",currency="CHF",invoice=None))
        write(self.root/"separate.json",other)
        self.cli("regression",small/"case.json",small/"trace.json","--separate",self.root/"separate.json","--out",kit)
        self.assertNotIn("original",(kit/"reader"/"task.json").read_text())
        self.assertFalse((kit/".github").exists())
        self.assertEqual((kit/"VERITAS-LICENSE.txt").read_bytes(),
                         (Path(__file__).resolve().parents[1]/"LICENSE").read_bytes())
        def check_kit():
            return subprocess.run([sys.executable,"-EBS","-m","unittest","-v","test_regression"],cwd=kit,
                                  capture_output=True, check=False)
        passed=check_kit()
        self.assertEqual(passed.returncode,0,passed.stderr)
        self.assertNotIn(b"skipped",passed.stderr)
        (kit/"agent.py").write_text("from veritas.studio.runner import amount_first as decide\n",encoding="utf-8")
        failed=check_kit()
        self.assertEqual(failed.returncode,1)
        self.assertIn(b"test_new_execution",failed.stderr)
        self.assertIn(b"test_separate_task",failed.stderr)


if __name__=="__main__":
    unittest.main()
