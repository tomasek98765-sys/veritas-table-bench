"""Cross-check indexed lookup against independent literal searches."""
import random
import re
import unittest

from veritas.baselines import Lookup, predict
from veritas.data import _mentions


def literal_matches(text, terms):
    """Enumerate occurrences per term and remove strictly contained spans."""
    spans = {}
    for term in terms:
        for match in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text):
            spans[match.span()] = term
    return {term for (a, b), term in spans.items()
            if not any(i <= a and b <= j and (a, b) != (i, j) for i, j in spans)}


class IndexedTests(unittest.TestCase):
    def test_audit_spans_match_literal_regex_including_overlaps_and_unicode(self):
        self.assertEqual(list(_mentions("...", "")), [])
        cases = [("a...", ".."), ("....", "..."), ("C++ C++x C++", "C++"),
                 ("A_ A² ΔA A\u0301 %A%", "A"), ("Ž-9 „Ž-9“ Ž-99", "Ž-9")]
        rng = random.Random(2003)
        chars = "AЖΩ中ßž9²_ .-$+()🙂\u0301"
        for _ in range(1000):
            term = "".join(rng.choices(chars, k=rng.randrange(1, 9)))
            text = term.join(rng.choice(("", " ", term, rng.choice(chars))) for _ in range(5))
            cases.append((text, term))
        for text, term in cases:
            expected = [m.span() for m in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text)]
            self.assertEqual(list(_mentions(text, term)), expected, (text, term))

    def test_literal_id_boundaries_and_overlaps(self):
        terms = ["K", "K-3", "K-3-S", "3", "3-S", "S-X", "A-B-B", "B-B",
                 "Ž", "Ω", "[č+]", "C++", ".?", "Χ_2", "χ_2"]
        rows = [dict(id=term, label=f"row {i}", value=str(i), unit="g")
                for i, term in enumerate(terms)]
        lookup = Lookup(rows)
        for text in (
            "K-3-S", "K-3-S-X", "K-3, K", "K-3-S and K-3-S",
            "A-B-B-B", "A-B-B-B-B", "3-S K-3-S", "K_3 5K K9",
            "Žába čŽ Ž_ xΩ Ω9", "„Ω“", "Ž K", "χ_2", "Χ_2",
            "C++!", "C++x", "[č+]", "ab[č+]", "(.?)", "nothing",
        ):
            with self.subTest(question=text):
                hits = literal_matches(text, terms)
                result = lookup.predict(dict(id="test", question=text), use_label=False)
                if len(hits) == 1:
                    self.assertEqual(result["status"], "answer")
                    self.assertEqual(result["citations"], list(hits))
                else:
                    self.assertEqual(result["status"], "abstain" if hits else "unknown")
                    self.assertEqual(result["citations"], [])

    def test_label_normalization_and_ambiguity(self):
        rows = [dict(id="Q1", label="Čaj", value="1", unit="kg"),
                dict(id="Q2", label="Čaj  plus", value="2", unit="kg"),
                dict(id="Q3", label="Plus extra", value="3", unit="kg"),
                dict(id="Q4", label="Straße (A+)", value="4", unit="kg")]
        lookup = Lookup(rows)
        for text, status, evidence in (
            ("Q2 „ČAJ   Plus“?", "answer", ["Q2"]),
            ("Q1 „čaj plus“?", "conflict", ["Q1", "Q2"]),
            ("Q2 „čaj plus extra“?", "abstain", []),
            ("Q2 „Čaj plus ultra“?", "unknown", []),
            ("Q1 Čaj plus and Čaj!", "abstain", []),
            ("Q4 “STRASSE (a+)”?", "answer", ["Q4"]),
        ):
            with self.subTest(question=text):
                case = dict(id="test", question=text)
                result = lookup.predict(case, use_label=True)
                self.assertEqual((result["status"], result["citations"]), (status, evidence))
                self.assertEqual(result, predict(case, rows, use_label=True))

    def test_reuse_large_table_on_both_tracks(self):
        rows = [dict(id=f"Q-{i}", label=f"Label {i}", value=str(i), unit="kg")
                for i in range(300)]
        lookup = Lookup(rows)
        case = dict(id="test", question="Q-299 “Label 20”?")
        for structured in (False, True):
            if structured:
                case["query"] = {"id": "Q-299", "label": "LABEL  20"}
            self.assertEqual(lookup.predict(case, use_label=False),
                             dict(id="test", status="answer", value="299",
                                  unit="kg", citations=["Q-299"]))
            self.assertEqual(lookup.predict(case, use_label=True),
                             dict(id="test", status="conflict", value=None,
                                  unit=None, citations=["Q-299", "Q-20"]))
