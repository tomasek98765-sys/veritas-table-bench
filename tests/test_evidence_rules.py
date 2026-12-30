"""Boundary checks for alternative references and question-dependent evidence."""
from copy import deepcopy
from decimal import localcontext
import itertools
from unittest import TestCase
from unittest.mock import patch

from tools import evidence_audit
from veritas.evidence import judge, evaluate, keys
from veritas.evidence_examples import examples, price, question
from veritas.evidence_rules import derive
from veritas.scoring import evaluate as classic


def case(name, **constraints):
    obj = next(c for c in examples() if c["id"] == name)
    obj["query"].update(constraints)
    return obj


def reply(task, cited, value="10", unit="JPY", **changes):
    default = dict(id=task["id"], status="answer", value=value, unit=unit, citations=list(cited))
    return dict(default, **changes)


def verdict(task, *args, **kw):
    return judge(task, reply(task, *args, **kw))


class AlternativeEvidence(TestCase):
    def test_release_gate_uses_independent_handwritten_truth(self):
        report = evidence_audit.audit()
        self.assertEqual(report["cases"], 22)
        self.assertEqual(report["districts"], {
            "window": dict(checked=192, passed=139, correct_value_wrong_proof=40),
            "gru": dict(checked=192, passed=168, correct_value_wrong_proof=20)})
        self.assertEqual(report["counts"], dict(valid=98, invalid=2566, duplicates=80, unknown=80))
        self.assertEqual(sum(sum(row.values()) for row in report["matrix"].values()), 7)
        self.assertEqual(report["errors_false_accept_then_reject"]["complete"], [0, 0])

    def test_release_gate_rejects_an_overly_permissive_scorer(self):
        def lenient(c, prediction):
            r = judge(c, prediction)
            r["passed"] = r["answer_correct"]
            return r
        with patch.object(evidence_audit, "judge", lenient), self.assertRaisesRegex(ValueError, "regression"):
            evidence_audit.audit()

    def test_all_permutations_preserve_allowed_ids_except_explicit_priority(self):
        for rows in itertools.permutations(price()["rows"]):
            first = next(r["id"] for r in rows if r["plan"] == "P")
            for policy, expected in (("any", {"A", "B"}), ("first", {first})):
                data = dict(price(policy=policy), rows=list(rows))
                self.assertEqual({row for row in "ABC" if verdict(data, [row])["passed"]}, expected)
            self.assertEqual(derive(dict(price(policy="unique"), rows=list(rows)))["state"], "non_unique_rule")

    def test_barred_ids_do_not_delete_facts_or_promote_losers(self):
        task = price(day="Tue", exclude=["A"])
        self.assertEqual(derive(task)["state"], "no_permitted_citation")
        self.assertEqual(derive(task)["known"], {"value": "10", "unit": "JPY"})
        self.assertEqual(derive(price(policy="first", exclude=["A"]))["state"], "no_permitted_citation")
        self.assertEqual(derive(price(plan="R"))["state"], "no_rule")
        self.assertEqual(derive(dict(task, rows=task["rows"][1:], exclude=[]))["state"], "no_rule")
        for property_, new in (("value", "11"), ("unit", "USD")):
            row = price(exclude=["B"])
            row["rows"][1][property_] = new
            self.assertEqual(derive(row)["state"], "ambiguous_price")
            with self.assertRaisesRegex(ValueError, "ambiguous_price"):
                evaluate([row], [reply(row, "A")])

    def test_price_witnesses_coverage_completeness_and_trace_are_different(self):
        self.assertTrue(verdict(price(also="Fri"), "B")["passed"])
        self.assertFalse(verdict(price(also="Fri"), "A")["passed"])
        self.assertEqual(derive(price(also="Fri", exclude=["B"]))["state"], "no_permitted_citation")
        for mode in ("audit", "all"):
            self.assertTrue(verdict(price(evidence=mode), "BA")["passed"])
            self.assertFalse(verdict(price(evidence=mode), "A")["passed"])
            self.assertEqual(derive(price(evidence=mode, exclude=["A"]))["state"], "no_permitted_citation")
        self.assertEqual(derive(price(evidence="trace"))["state"], "selection_unobserved")

    def test_prices_are_decimals_not_floats_or_unitless(self):
        task = price()
        self.assertTrue(verdict(task, "A", " +0010,000 ", " JPY ")["passed"])
        self.assertFalse(verdict(task, "A", unit="USD")["passed"])
        self.assertFalse(verdict(task, "A", "11")["passed"])
        with localcontext() as ctx:
            ctx.prec = 3
            tiny = "10." + "0" * 50 + "1"
            task["rows"][0]["value"] = tiny
            self.assertEqual(derive(task)["state"], "ambiguous_price")
            task["rows"][1]["value"] = tiny + "0"
            self.assertTrue(verdict(task, "B", tiny)["passed"])
            self.assertFalse(verdict(task, "B")["passed"])

    def test_duplicate_citations_fail_before_normalization(self):
        task = price()
        with self.assertRaisesRegex(ValueError, "duplicate citations"):
            verdict(task, "BB")
        summary = evaluate([task], [reply(task, "BB")])["summary"]
        self.assertEqual((summary["invalid"], summary["total"], summary["passed"]), (1, 1, 0))
        for ids, error in (("", "incomplete_evidence"), ("Z", "unknown_citation"),
                           ("AB", "extra_citations"), ("BC", "inapplicable_citation")):
            r = verdict(task, ids)
            self.assertTrue(r["answer_correct"])
            self.assertFalse(r["passed"])
            self.assertIn(error, r["errors"])
        self.assertIn("excluded_citation", verdict(price(exclude=["A"]), "A")["errors"])

    def test_real_district_and_multiple_snapshots(self):
        sok = case("e01")
        for drop in (False, True):
            if drop:
                sok["exclude"] = []
            self.assertFalse(verdict(sok, ["CZ0411"], "43,2", "years")["passed"])
            self.assertTrue(verdict(sok, ["CZ0413"], "43.2", "years")["passed"])
        snapshots = case("e02")
        for uid in ("S1", "S2", "S3", "S4"):
            self.assertEqual(verdict(snapshots, [uid], "43.20", "years")["passed"], uid in ("S1", "S2"))
        snapshots["rows"][1]["value"] = "43.3"
        self.assertEqual(derive(snapshots)["state"], "conflicting_values")
        self.assertEqual(derive(case("e02", label="Dub"))["state"], "selector_conflict")

    def test_count_is_not_a_cell_and_boundary_is_strict(self):
        task = case("e03")
        self.assertNotIn("3", {v for r in task["rows"] for v in r.values()})
        self.assertTrue(verdict(task, ["D5", "D1", "D3"], "3", "districts")["passed"])
        for ids in (["D5", "D3"], ["D1", "D3", "D5", "D2"], ["D1", "D2", "D3"]):
            self.assertFalse(verdict(task, ids, "3", "districts")["passed"])
        task["query"]["above"] = "120000"
        self.assertTrue(verdict(task, [], "0", "districts")["passed"])
        self.assertFalse(verdict(task, ["D3"], "0", "districts")["passed"])
        task["query"]["evidence"] = "all"
        all_ids = [r["id"] for r in task["rows"]]
        self.assertTrue(verdict(task, all_ids, "0", "districts")["passed"])
        self.assertFalse(verdict(task, [], "0", "districts")["passed"])

    def test_comparison_changes_recompute_instead_of_trusting_example_ids(self):
        task = case("e05")
        self.assertTrue(verdict(task, ["D3"], "Buk", "district")["passed"])
        task["rows"][1]["value"] = "120000"
        for uid, name in (("D2", "Dub"), ("D3", "Buk")):
            self.assertTrue(verdict(task, [uid], name, "district")["passed"])
        r = verdict(task, ["D2"], "Buk", "district")
        self.assertTrue(r["answer_correct"] and r["evidence_exact"])
        self.assertEqual(r["errors"], ["answer_evidence_mismatch"])
        task["rows"][1]["value"] = "120001"
        self.assertFalse(verdict(task, ["D3"], "Buk", "district")["passed"])

    def test_winner_roles_and_upper_bound(self):
        task = case("e06")
        self.assertTrue(verdict(task, ["N1"], "10", "points")["passed"])
        self.assertFalse(verdict(task, ["S1"], "10", "points")["passed"])
        task["query"]["cap"] = "11"
        self.assertFalse(verdict(task, ["N1"], "10", "points")["passed"])
        self.assertTrue(verdict(task, ["N2", "N1"], "10", "points")["passed"])
        task["rows"][0]["value"] = "8"
        task["query"]["evidence"] = "winners"
        self.assertTrue(verdict(task, ["N2"], "10", "points")["passed"])
        task["query"]["cap"] = "9"
        self.assertEqual(derive(task)["state"], "cap_violated")

    def test_join_requires_same_code_and_year(self):
        task = case("e04")
        self.assertTrue(verdict(task, ["Y1", "L1"], "43.2", "years")["passed"])
        for group in (["L2", "Y1"], ["L1", "Y2"], ["L1", "Y3"], ["Y1"], ["L1"]):
            r = verdict(task, group, "43.2", "years")
            self.assertFalse(r["passed"])
            self.assertTrue(r["answer_correct"])
        task["rows"].append(dict(task["rows"][2], id="Y4"))
        self.assertTrue(verdict(task, ["L1", "Y4"], "43.2", "years")["passed"])
        ambiguous = deepcopy(task)
        ambiguous["rows"][1]["code"] = "17"
        self.assertEqual(derive(ambiguous)["state"], "ambiguous_identity")
        task["rows"][1]["label"] = "Lípa"
        self.assertEqual(derive(task)["state"], "ambiguous_identity")

    def test_do_not_mix_route_halves_or_treat_a_superset_as_exact(self):
        task = case("e10")
        for pair in (["R1", "R2"], ["R3", "R4"]):
            self.assertTrue(verdict(task, pair, "2", "legs")["passed"])
        mixed = verdict(task, ["R1", "R4"], "2", "legs")
        self.assertEqual(mixed["errors"], ["mixed_groups"])
        self.assertEqual(mixed["overlap"], dict(matched=1, submitted=2, required=2))
        self.assertFalse(mixed["evidence_sufficient"])
        r = verdict(task, ["R1", "R4", "R2"], "2", "legs")
        self.assertTrue(r["evidence_sufficient"] and r["joint"])
        self.assertFalse(r["passed"] or r["evidence_exact"])
        self.assertEqual(r["repair"]["remove"], ["R4"])
        self.assertEqual(r["overlap"], dict(matched=2, submitted=3, required=2))
        witness = verdict(price(), ["B", "C"])
        self.assertEqual(witness["overlap"], dict(matched=1, submitted=2, required=1))
        self.assertTrue(witness["joint"])
        self.assertFalse(witness["passed"])

    def test_different_valid_outputs_must_be_paired_with_their_own_rows(self):
        task = case("e11")
        self.assertFalse(verdict(task, ["T1"], "24", "min")["passed"])
        self.assertTrue(verdict(task, ["T2"], "24", "min")["passed"])
        self.assertFalse(verdict(task, ["T3"], "60", "min")["passed"])
        self.assertTrue(verdict(case("e12"), ["B1", "B3"], "12", "kg")["passed"])
        self.assertFalse(verdict(case("e12"), ["B1", "B4"], "12", "kg")["passed"])

    def test_monotonic_exclusions_and_id_renaming(self):
        for data in examples():
            ref = derive(data)
            mapping = {r["id"]: f"Ř.{i:02}" for i, r in enumerate(reversed(data["rows"]))}
            clone = deepcopy(data)
            for r in clone["rows"]:
                r["id"] = mapping[r["id"]]
            clone["exclude"] = [mapping[i] for i in data["exclude"]]
            for a in ref["alternatives"]:
                p = dict(a, id=data["id"], status="answer", citations=[mapping[i] for i in a["citations"]])
                self.assertTrue(judge(clone, p)["passed"])
            for rid in mapping.keys() - set(data["exclude"]):
                pruned = derive(dict(data, exclude=data["exclude"] + [rid]))
                self.assertEqual(pruned["alternatives"], [a for a in ref["alternatives"] if rid not in a["citations"]])

    def test_bad_metadata_never_falls_back_to_partial_match(self):
        t = price()
        for bad in (dict(t, op="anything"), dict(t, query={}), dict(t, extra=[]), price(day="Mi"),
                    price(policy="cheapest"), price(also=1), price(exclude=["D"]), price(exclude=["A", "A"]),
                    dict(t, rows=t["rows"]*2), dict(t, rows=[]), dict(t, exclude="A"),
                    case("e06", cap=False), case("e03", above=100000), case("e03", above="1e4")):
            with self.assertRaises(ValueError):
                derive(bad)
        for key, value in (("value", True), ("value", "NaN"), ("days", ["Wed", "Wed"]), ("id", " B")):
            bad = price()
            bad["rows"][0][key] = value
            with self.assertRaises(ValueError):
                derive(bad)
        for obj in (case("e03"), case("e05")):
            obj["rows"][1]["unit"] = "other"
            self.assertEqual(derive(obj)["state"], "mixed_or_unexpected_units")
            obj["rows"][1]["entity"] = obj["rows"][0]["entity"]
            with self.assertRaisesRegex(ValueError, "observation"):
                derive(obj)

    def test_years_are_not_automatically_district_ages(self):
        for uid in ("e01", "e02", "e04"):
            task = case(uid)
            self.assertIn("mean age", question(task, "en"))
            self.assertIn("průměrný věk", question(task, "cs"))
            old = task["query"]["label"]
            task["query"]["label"] = "Agreement 37"
            for row in task["rows"]:
                if row.get("label") == old:
                    row["label"] = "Agreement 37"
            self.assertEqual(derive(task)["state"], "ready")
            for lang, wrong in (("en", "mean age"), ("cs", "věk")):
                prompt = question(task, lang)
                self.assertIn("Agreement 37", prompt)
                self.assertNotIn(wrong, prompt)

    def test_closed_contract_and_legacy_pair_requirements_remain_separate(self):
        p = price()
        for uid in ("cs", "en"):
            for c in examples():
                self.assertTrue(question(c, uid))
        self.assertRaises(ValueError, keys, [p, p])
        with self.assertRaisesRegex(ValueError, "requires 1 citation"):
            classic([dict(reply(p, "AB"), pair="p")], [reply(p, "AB")])
        with self.assertRaisesRegex(ValueError, "answer and a conflict"):
            classic([dict(reply(p, "A"), pair="p")], [reply(p, "A")])
        for kind in ("unknown", "abstain", "conflict"):
            self.assertFalse(verdict(p, [], None, None, status=kind)["passed"])
