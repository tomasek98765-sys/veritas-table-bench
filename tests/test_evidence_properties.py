"""Change the table as well as predictions. These expected IDs never come from the scorer."""
from __future__ import annotations

from itertools import permutations, product
import sqlite3
import unittest

from veritas.evidence import judge
from veritas.evidence_examples import price
from veritas.evidence_rules import derive


def answers(key):
    return {(a["value"], a["unit"], tuple(a["citations"])) for a in key["alternatives"]}


class VariableTables(unittest.TestCase):
    def test_all_three_row_matches_bans_prices_priorities_and_orders(self):
        # A nonmatch can miss either the plan or day. Cite bans are orthogonal bits.
        ids = ("tariff-91", "rate-07", "offer-52")
        checks = 0
        for applies, bans, disagreement in product(range(8), range(8), ("same", "amount", "unit")):
            banned = {uid for i, uid in enumerate(ids) if bans & (1 << i)}
            costs = [(19, "USD"), (19, "USD"),
                     {"same": (19, "USD"), "amount": (20, "USD"), "unit": (19, "CAD")}[disagreement]]
            table = []
            for i, uid in enumerate(ids):
                qualifies = applies & (1 << i)
                amount, unit = costs[i]
                table.append(dict(id=uid, plan="X" if qualifies or i == 1 else "Y",
                                  days=["Sat"] if qualifies or i != 1 else ["Sun"],
                                  value=str(amount), unit=unit))
            for order in permutations(range(3)):
                matched = [i for i in order if applies & (1 << i)]
                for policy in ("any", "first", "unique"):
                    task = price("private", "X", "Sat", policy=policy, exclude=sorted(banned))
                    task["rows"] = [table[i] for i in order]
                    result = derive(task)
                    eligible = matched[:1] if policy == "first" else matched
                    expected = {(str(costs[i][0]), costs[i][1], (ids[i],)) for i in eligible if ids[i] not in banned}
                    if not matched:
                        state = "no_rule"
                    elif policy == "unique" and len(matched) > 1:
                        state = "non_unique_rule"
                    elif len({costs[i] for i in eligible}) > 1:
                        state = "ambiguous_price"
                    elif not expected:
                        state = "no_permitted_citation"
                    else:
                        state = "ready"
                    self.assertEqual((result["state"], answers(result)),
                                     (state, expected if state == "ready" else set()), task)
                    checks += 1
        self.assertEqual(checks, 3456)

    def test_count_maximum_and_ties_agree_with_an_independent_relational_query(self):
        database = sqlite3.connect(":memory:")
        self.addCleanup(database.close)
        database.execute("CREATE TABLE scores (uid TEXT, grp TEXT, who TEXT, n INTEGER)")
        for values in product((-1, 0, 1, 2), repeat=3):
            records = [(f"A{i}", "R", name, n) for i, (name, n) in
                       enumerate(zip(("Ala", "Bára", "Carol"), values, strict=True))] + [("Z", "S", "Dan", 100)]
            database.execute("DELETE FROM scores")
            database.executemany("INSERT INTO scores VALUES (?,?,?,?)", records)
            rows = [dict(id=uid, group=g, entity=who, value=str(n), unit="pt") for uid, g, who, n in reversed(records)]
            task = dict(id="r", rows=rows, exclude=[])
            winners = database.execute("SELECT uid,who,n FROM scores WHERE grp='R' AND "
                                       "n=(SELECT MAX(n) FROM scores WHERE grp='R') ORDER BY uid").fetchall()
            maximum = str(winners[0][2])
            one = dict(group="R", unit="pt", output_unit="person")
            self.assertEqual(answers(derive(dict(task, op="argmax", query=one))),
                             {(who, "person", (uid,)) for uid, who, _ in winners})
            all_top = dict(group="R", unit="pt", cap=None, evidence="winners")
            self.assertEqual(answers(derive(dict(task, op="maximum", query=all_top))),
                             {(maximum, "pt", tuple(k for k, _, _ in winners))})
            for threshold in (-2, -1, 0, 1, 2):
                count = database.execute("SELECT COUNT(*) FROM scores WHERE grp='R' AND n>?", (threshold,)).fetchone()[0]
                ids = tuple(k for k, in database.execute(
                    "SELECT uid FROM scores WHERE grp='R' AND n>? ORDER BY uid", (threshold,)))
                q = dict(group="R", unit="pt", output_unit="people", above=str(threshold), evidence="contributors")
                self.assertEqual(answers(derive(dict(task, op="count", query=q))), {(str(count), "people", ids)})

    def test_only_real_join_paths_survive_multiple_snapshots_and_stale_years(self):
        for lefts, rights, banned in product((1, 2, 3), (1, 2, 3), (None, "n0", "y0", "old")):
            ls = [dict(id=f"n{i}", table="places", code="00", label="Town") for i in range(lefts)]
            rs = [dict(id=f"y{i}", table="ages", code="00", year="2026", value="20.0", unit="years")
                  for i in range(rights)]
            rows = [dict(rs[0], id="old", year="2025"), *ls, *rs, dict(rs[0], id="wrong", code="0")]
            task = dict(id="town", op="join", rows=rows, query=dict(label="Town", year="2026"),
                        exclude=[] if banned is None else [banned])
            expected = {("20", "years", (l["id"], r["id"])) for l in ls for r in rs
                        if banned not in (l["id"], r["id"])}
            key = derive(task)
            self.assertEqual(answers(key), expected)
            self.assertEqual(key["state"], "ready" if expected else "no_permitted_citation")
            if expected:
                for uid in ("old", "wrong"):
                    wrong = dict(id="town", status="answer", value="20", unit="years", citations=["n0", uid])
                    self.assertFalse(judge(task, wrong)["passed"])

    def test_refuse_too_many_alternatives_instead_of_truncating_the_key(self):
        rows = [dict(id=f"v{i}", entity=f"item{i}", group="one", value="7", unit="m") for i in range(92)]
        ambiguous = dict(id="duplicates", rows=rows, op="duplicate", query=dict(group="one", unit="m"), exclude=[])
        with self.assertRaisesRegex(ValueError, "too many evidence groups"):
            derive(ambiguous)
