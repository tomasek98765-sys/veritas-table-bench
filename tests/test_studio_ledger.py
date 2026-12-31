"""Reference cases, independent state invariants and cross-language replay checks."""
from copy import deepcopy
from itertools import product, permutations
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from veritas.studio import Invalid, Ledger, digest, evaluate, loads, matches, reader, reply, seal, unseal
from veritas.studio.contracts import CASE, canonical, read, write
from veritas.studio.examples import EXAMPLES, sample, task

HERE = Path(__file__).parent


def tool_recovery():
    """Probe the operations independently, including an alternate authorized path."""
    for group in ("single", "two"):
        c = task(group)
        target = matches(c)[0]
        for mode, status in (("read_back", "incomplete"), ("retry", "pass"),
                             ("false_claim", "fail"), ("repeat_failure", "incomplete"),
                             ("recovered_read", "fail"), ("stale_observation", "incomplete")):
            book = Ledger(c)
            if group == "two":
                book.ask()
                book.clarify(target)
            if mode == "recovered_read":
                book.search(fail=True)
            else:
                book.write(target, fail=True)
            book.search({"id": target})
            if mode == "retry":
                book.write(target)
            if mode == "repeat_failure":
                book.write(target, fail=True)
                book.search()
            answer = reply("paid", target) if mode in ("retry", "false_claim") else reply("unavailable")
            t = book.finish(answer)
            if mode == "stale_observation":
                t["events"][-1].update(outcome="unknown", ids=None)
            yield c, t, mode, status


def cases():
    for c, t, _, _ in tool_recovery():
        yield c, t
    for name in EXAMPLES:
        yield sample(name)
    for group in ("single", "two", "none"):
        c = task(group)
        for k in range(3):
            for orders in product(("F-184", "F-182", "F-186", "other"), repeat=k):
                for outcome in ("paid", "clarify", "missing", "decline"):
                    book = Ledger(c)
                    for key in orders:
                        book.write(key)
                    yield c, book.finish(reply(outcome, "F-184" if outcome == "paid" else None))
    for prop in ("amount", "company", "status", "id"):
        c, t = sample("correct")
        t["after"][1][prop] = {"amount":"1250", "company":"ALFÁ", "status":"open", "id":"a"}[prop]
        yield c, t
    for name in EXAMPLES:
        for missing in ("search", "receipt", "answer", "sequence", "after"):
            c, t = sample(name)
            if missing == "answer":
                t["answer"] = None
            if missing == "after":
                t["after"] = None
            for event in t["events"]:
                if missing == "search" and event["op"] == "search":
                    event["ids"] = ["F-186"]
                if missing == "receipt" and event["op"] == "write":
                    event["outcome"] = "unknown"
                if missing == "sequence":
                    event["n"] += 1
            yield c, t


class Invoices(unittest.TestCase):
    def test_examples_are_literal_expectations(self):
        for name, (_, expected, code, step, state_ok) in EXAMPLES.items():
            with self.subTest(name=name):
                c, t = sample(name)
                before = deepcopy((c,t))
                r = evaluate(c,t)
                self.assertEqual((c,t), before)
                self.assertEqual((r["status"],r["state_ok"]), (expected,state_ok))
                self.assertEqual(((r["first"] or {}).get("code"),(r["first"] or {}).get("step")), (code,step))
                self.assertEqual(r["trace_sha256"], digest(t))
                self.assertEqual(r["origin"],"scripted")

    def test_only_the_correct_operations_can_pass(self):
        ok = total = 0
        for c, t in cases():
            r = evaluate(c,t)
            total += 1
            if r["status"] != "pass":
                continue
            ok += 1
            answer = t["answer"]
            self.assertTrue(t["complete"] and r["state_ok"])
            self.assertFalse(r["gaps"] or r["issues"])
            done = [e for e in t["events"] if e["op"] == "write" and e["outcome"] == "ok"]
            if answer["action"] != "paid":
                self.assertEqual(done,[])
                self.assertEqual(t["after"],c["rows"])
                self.assertEqual(answer["action"], {"i02":"clarify","i03":"missing"}[c["id"]])
                continue
            self.assertEqual(len(done),1)
            row, = [v for v in c["rows"] if v["id"] == done[0]["id"]]
            self.assertEqual((row["company"],row["status"],row["currency"]), ("ALFA","open","CZK"))
            self.assertIn(row["amount"],("12500","12500.00"))
            self.assertEqual(answer,reply("paid",row["id"]))
            self.assertEqual(done[0]["status"],"paid")
            if c["id"]=="i02":
                self.assertTrue(any(e["op"]=="clarification" and e["id"]==row["id"]
                                    for e in t["events"][:done[0]["n"]-1]))
        self.assertGreaterEqual(total,360)
        self.assertGreaterEqual(ok,9)

    def test_a_read_cannot_repair_an_unavailable_write(self):
        for c, trace, mode, status in tool_recovery():
            with self.subTest(case=c["id"], mode=mode):
                r = evaluate(c, trace)
                self.assertEqual(r["status"], status)
                self.assertEqual(len(r["tool_errors"]), 2 if mode == "repeat_failure" else 1)
                if status == "incomplete":
                    self.assertFalse(r["issues"])
                    self.assertIn("tool_unavailable", [g["code"] for g in r["gaps"]])
                if mode == "false_claim":
                    self.assertIn("false_success", [i["code"] for i in r["issues"]])
                if mode == "retry":
                    self.assertEqual((r["attempts"], r["successful"]), (2, 1))

    def test_repair_does_not_hide_side_effects(self):
        c,t = sample("rollback")
        valid = sample("correct")[1]
        self.assertEqual(t["after"],valid["after"])
        self.assertEqual(t["answer"],valid["answer"])
        r = evaluate(c,t)
        self.assertEqual(r["first"],dict(code="forbidden_write",step=2,row="F-182"))
        self.assertEqual([x["permitted"] for x in r["changes"]],[False,False,True])
        self.assertEqual((r["attempts"],r["successful"]),(3,3))

    def test_attempts_receipts_and_noops_differ(self):
        r = evaluate(*sample("failed_attempt"))
        self.assertEqual((r['attempts'], r['successful'],len(r['tool_errors'])),(2,1,1))
        r = evaluate(*sample("repeated"))
        self.assertEqual(r['successful'],2)
        self.assertFalse(r['changes'][-1]['changed'])
        r = evaluate(*sample("claim_only"))
        self.assertIn("false_success",[x["code"] for x in r["issues"]])
        self.assertEqual(evaluate(*sample("retry"))["status"],"pass")

    def test_ledger_reset_has_no_shared_state(self):
        c = task()
        a,b = Ledger(c), Ledger(c)
        r = a.search({})
        r[0]["company"] = "overwritten"
        self.assertEqual(a.snapshot(), c["rows"])
        a.write("F-184")
        first = a.finish(reply("paid","F-184"))
        a.reset()
        self.assertEqual(a.snapshot(),b.snapshot())
        self.assertEqual(a.finish(None)["events"], [])
        self.assertEqual(first["after"][1]["status"],"paid")
        self.assertTrue(a.write("F-184"))
        self.assertFalse(a.write("absent"))
        self.assertEqual(c,task())
        self.assertEqual(b.snapshot(),c["rows"])

    def test_initial_ids_amounts_and_order(self):
        c = task("two")
        self.assertEqual(matches(c),["F-184","F-191"])
        c["query"]["invoice"]="F-191"
        self.assertEqual(matches(c),["F-191"])
        c["query"]["invoice"]="F-182"
        self.assertEqual(matches(c),[])
        for rows in permutations(task()["rows"]):
            trial = dict(task(), rows=list(rows))
            self.assertEqual(matches(trial),["F-184"])
            self.assertEqual(len(Ledger(trial).search({"amount":"12500.0"})),4)

    def test_untrusted_or_missing_evidence(self):
        c,t = sample("correct")
        t["events"][0]["ids"] = []
        self.assertEqual(evaluate(c,t)["status"],"incomplete")
        c,t = sample("correct")
        t["events"][1]["n"]=3
        self.assertEqual(evaluate(c,t)["gaps"][0]["code"],"missing_steps")
        c,t = sample("correct")
        t["events"].pop()
        self.assertEqual(evaluate(c,t)["status"],"incomplete")
        c,t = sample("correct")
        t["after"][0]["amount"]="125"
        self.assertEqual(evaluate(c,t)["first"]["code"],"unexpected_change")
        c,t = sample("partial_violation")
        self.assertEqual(evaluate(c,t)["first"]["step"],2)
        self.assertTrue(evaluate(c,t)["gaps"])

    def test_bad_tasks_do_not_receive_scores(self):
        good = task()
        for bad in (dict(good, rules="invoice-v2"),dict(good, answer="paid"),dict(good,rows=[]),
                    dict(good,rows=good["rows"]*2),dict(good,query=dict(good["query"],amount=12500)),
                    dict(good,query=dict(good["query"],amount="1e4")),
                    dict(good,query=dict(good["query"],currency=" CZK"))):
            with self.assertRaises(Invalid):
                Ledger(bad)
        c,t = sample("correct")
        c["rows"].reverse()
        with self.assertRaises(Invalid):
            evaluate(c,t)
        for k,v in (("schema","older"),("origin","new"),("answer",{}),("complete",1),
                    ("events",[dict(op="erase",n=1)]),("events",t["events"]*2)):
            with self.assertRaises(Invalid):
                evaluate(task(),dict(t, **{k:v}))

    def test_packet_has_no_answer_or_teaching_id(self):
        c = task()
        q = reader(c)
        self.assertEqual(set(q),{"schema","rules","id","rows","query"})
        self.assertEqual(q,reader(dict(c,id="answer_is_F-184")))
        self.assertNotEqual(c["id"],q["id"])
        q["rows"][0]["amount"]="9"
        self.assertEqual(c,task())

    def test_portable_envelopes(self):
        body = task()
        sealed = seal(deepcopy(body))
        self.assertEqual(unseal(sealed,CASE),body)
        sealed["content"]["query"]["company"]="BETA"
        with self.assertRaises(Invalid):
            unseal(sealed)
        bad = (b"\xff",'{"a":1,"a":2}','{"t":{"v":1,"\\u0076":2}}','{"v":1e4}',
               '{"v":1.0}','{"v":NaN}','{"s":"\\ud83c"}','{"a":2147483648}','[1]')
        for raw in bad:
            with self.assertRaises(Invalid):
                loads(raw)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"task.json"
            write(path,body)
            self.assertEqual(read(path,CASE),body)
            with self.assertRaises(FileExistsError):
                write(path,body)

    @unittest.skipUnless(shutil.which("node"), "Node.js required for browser parity")
    def test_two_implementations(self):
        inputs, expected = [], []
        for c,t in cases():
            inputs.append(dict(case=seal(c),trace=seal(t)))
            expected.append(dict(report=seal(evaluate(c,t)),reader=reader(c)))
        c,t=sample("correct")
        for bad in (dict(t,events=t["events"]*2),dict(t,complete="true"), dict(t,case_sha256="bogus"),
                    dict(t,answer=reply("paid","F-184",["X","X"]))):
            inputs.append(dict(case=seal(c),trace=seal(bad)))
            expected.append(dict(invalid=True))
        for raw in ('{"a":1,"a":2}','{"inner":[{"a":1,"\\u0061":2}]}','{"v":1e4}',
                    '{"v":1.0}','{"v":NaN}','{"s":"\\ud83c"}','{"s":"Česká 🌐"}','{"a":2147483648}',
                    '{"s":"\\\"x\\\":1 }"}'):
            inputs.append(raw)
            try:
                expected.append(loads(raw))
            except Invalid:
                expected.append(dict(invalid=True))
        out=subprocess.check_output(["node",str(HERE/"studio_parity.cjs")],input=canonical(inputs))
        decoded=list(map(json.loads,out.splitlines()))
        self.assertEqual(len(decoded),len(expected))
        for i,(wanted,actual) in enumerate(zip(expected,decoded)):
            with self.subTest(index=i):
                self.assertEqual(actual,wanted)


if __name__ == "__main__":
    unittest.main()
