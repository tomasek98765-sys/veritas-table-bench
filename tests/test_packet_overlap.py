"""Inputs only, including counterexamples to pooling counts or combining unrelated matches."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from veritas.review import packet_overlap as report, packet_signatures as sig
from veritas.protocol import Requests, _request, digest

TABLE = [
    dict(id="R-1", label="Vrbová alej", value="10.0", unit="kg"),
    dict(id="R-2", label="Elm", value="-1", unit="kg"),
]
OTHER = [dict(id="Q-8", label="Maple", value="42", unit="L")]
TEXT = "What is the value of R-1 at Vrbová alej?"


def record(doc="source", text=TEXT, table=TABLE, lang="en"):
    return _request(dict(doc=doc, question=text, lang=lang), table)


def make(*items):
    return sig.profile(Requests.create(list(items)))


def comparison(item, reference=None):
    if reference is None:
        reference = make(record())
    data, _ = report.check(make(item), [("ref-1", reference)])
    return data["comparison"]["matching_requests"]


class OverlapTests(unittest.TestCase):
    def assert_flags(self, item, flags):
        outcome = comparison(item)
        self.assertEqual(outcome, {k: int(k in flags or (k == "any" and bool(flags))) for k in sig.RULES})

    def test_exact_rename_permutation_and_language_change(self):
        self.assert_flags(record(), sig.FIELDS_TO_CHECK)
        self.assert_flags(record(doc="another"), ("ordered", "content", "question", "table", "row"))
        self.assert_flags(record(table=TABLE[::-1]), ("content", "question", "table", "row"))
        self.assert_flags(record(lang="cs"), ("question", "table", "row"))
        self.assert_flags(record(text="Find the mass"), ("table", "row"))
        self.assert_flags(record(text="Brand new", table=OTHER), ())

    def test_row_units_case_and_decimal_spelling_are_preserved(self):
        for change in (dict(value="10.00"), dict(unit="g"), dict(label="VRBOVÁ  ALEJ"), dict(id="r-1")):
            with self.subTest(change=change):
                rows = [dict(TABLE[0], **change), TABLE[1]]
                self.assert_flags(record(table=rows), ("question", "row"))
        self.assert_flags(record(text="Other", table=[dict(TABLE[0], id="r-1")]), ())
        self.assert_flags(record(text="Other", table=[dict(TABLE[0], label="New")]), ())
        self.assert_flags(record(text="Other", table=[dict(TABLE[1], value="0")]), ("row",))

    def test_normalization_is_distinct_from_literal_input_and_preserves_codes(self):
        import unicodedata
        nfd = lambda s: unicodedata.normalize("NFD", s)
        text = nfd(TEXT.upper().replace(" ", "   "))
        self.assert_flags(record(text=text, table=OTHER), ("question",))
        self.assert_flags(record(text=text.replace("?", "."), table=OTHER), ())
        original = [dict(id="Ž1", label="Žďár  Nový", value="4", unit="ks")]
        prior = make(record(table=original))
        changed = [dict(id=nfd("Ž1"), label=nfd("ŽĎÁR NOVÝ"), value="6", unit="ks")]
        x = comparison(record(text="Extra", table=changed), prior)
        self.assertEqual((x["row"], x["table"], x["question"]), (1, 0, 0))
        changed[0]["id"] = nfd("ž1")
        self.assertEqual(comparison(record(text="Extra", table=changed), prior)["row"], 0)

    def test_no_full_match_from_question_and_table_in_different_prompts(self):
        x = make(record("one", text="Other"))
        y = make(record("two", table=OTHER))
        data, log = report.check(make(record()), [("ref-1", x), ("ref-2", y)], details=True)
        counts = data["comparison"]["matching_requests"]
        self.assertEqual(counts, dict(exact=0, ordered=0, content=0, question=1, table=1, row=1, any=1))
        row = json.loads(log)
        self.assertEqual(row["primary"], "question")
        self.assertEqual(row["witnesses"]["question"], dict(packet="ref-2", request=y.items[0].uid))
        self.assertEqual(row["witnesses"]["table"], dict(packet="ref-1", request=x.items[0].uid))
        self.assertEqual(row["witnesses"]["row"], dict(packet="ref-1", request=x.items[0].uid))
        self.assertNotIn("content", row["witnesses"])

    def test_union_matches_once_and_preserves_deliberate_repetitions(self):
        a, b = record(), record("second")
        cand = make(a, b, record("third", table=TABLE[::-1]), record("fourth", text="New", table=OTHER))
        smaller = make(a)
        larger = make(a, b)
        data, rows = report.check(cand, [("ref-1", smaller), ("ref-2", larger)], details=True, fail_on=["exact"])
        roots = data["references"]
        self.assertEqual(data["union"]["count"], 3)
        self.assertEqual(data["union"]["distinct"]["exact"], 2)
        self.assertEqual(data["union"]["distinct"]["content"], 1)
        self.assertEqual(data["union"]["distinct"]["row"], 2)
        self.assertEqual(sum(r["comparison"]["matching_requests"]["exact"] for r in roots.values()), 3)
        matched = data["comparison"]
        self.assertEqual(matched["matching_requests"]["exact"], 2)
        self.assertEqual(matched["matching_requests"]["content"], 3)
        self.assertEqual(matched["distinct_matches"]["content"], 1)
        self.assertEqual(matched["distinct_matches"]["row"], 2)
        self.assertEqual(matched["primary"]["none"], 1)
        self.assertEqual(sum(matched["primary"].values()), 4)
        self.assertEqual(data["evidence_sha256"], digest(rows))
        self.assertEqual(len(rows.splitlines()), 4)
        self.assertEqual(data["triggered"], ["exact"])

    def test_reject_repeated_reference_inconsistent_packet_and_missing_inputs(self):
        ref = make(record())
        for entries in ([], [("a", ref), ("b", ref)], [("a", ref), ("a", make(record("renamed")))]):
            with self.assertRaises(ValueError):
                report.check(ref, entries)
        modified = Requests.create([record(), record("changed")])
        modified.records.reverse()
        with self.assertRaisesRegex(ValueError, "reordered"):
            sig.profile(modified)
        altered = deepcopy(record())
        altered["prompt"] = altered["prompt"].replace("Elm", "Oak")
        with self.assertRaisesRegex(ValueError, "protocol"):
            make(altered)

    def test_reject_wrong_040_packet_even_if_directory_has_every_name(self):
        from tools.review_run import REGISTERED_REQUESTS
        self.assertEqual({value[1]: key.lower() for key, value in sig.RELEASE.items()}, REGISTERED_REQUESTS)
        self.assertEqual(len(sig.RELEASE), 12)
        with TemporaryDirectory() as work:
            folder = Path(work)
            with self.assertRaisesRegex(ValueError, "twelve"):
                report.release_paths(folder)
            for name in sig.RELEASE:
                Requests.create([record()]).write_zip(folder / (name + ".zip"))
            targets = report.release_paths(folder)
            with self.assertRaisesRegex(ValueError, "differs from"):
                sig.from_file(targets[0][1], release_name=targets[0][2])
            (folder / "extra.zip").touch()
            with self.assertRaisesRegex(ValueError, "twelve"):
                report.release_paths(folder)


class PacketCLI(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.first = self.home / "sensitive-private-name.zip"
        self.other = self.home / "another-name"
        self.other.mkdir()
        Requests.create([record("new")]).write_zip(self.first)
        Requests.create([record()]).write(self.other)
        self.base = ["--candidate", str(self.first), "--against", str(self.other)]

    def call(self, name, *args):
        with redirect_stdout(StringIO()):
            return report.main([*self.base, "--out", str(self.home / name), *args])

    def refused(self, name, *args):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exc:
            self.call(name, *args)
        self.assertEqual(exc.exception.code, 2)
        self.assertFalse((self.home / name).exists())

    def test_cli_no_inference_no_question_text_or_ids_by_default(self):
        with patch("veritas.protocol.Study.create", side_effect=AssertionError("evaluator")):
            self.assertEqual(self.call("report", "--fail-on", "exact"), 0)
        out = self.home / "report"
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["OVERLAP.md", "overlap.json"])
        for path in out.iterdir():
            for word in ("Vrbová", "alej", "Elm", "10.0", "R-1", "What is", "sensitive-private-name", "another-name",
                         record()["id"], record("new")["id"]):
                self.assertNotIn(word.encode(), path.read_bytes())
        self.refused("conflict", "--against", str(self.other))

    def test_details_gate_and_replay_digest(self):
        args = ["--details", "--fail-on", "exact", "--fail-on", "content"]
        self.assertEqual(self.call("hit", *args), 1)
        out = self.home / "hit"
        raw = (out / "overlap.json").read_bytes()
        pin = digest(raw)
        self.assertEqual(json.loads(raw)["triggered"], ["content"])
        self.assertEqual(json.loads((out / "matches.jsonl").read_bytes())["candidate"], record("new")["id"])
        self.assertEqual(self.call("recheck", *args, "--sha256", pin), 1)
        for src in out.iterdir():
            self.assertEqual(src.read_bytes(), (self.home / "recheck" / src.name).read_bytes())
        self.refused("bad", *args, "--sha256", "0" * 64)
        self.refused("other-options", "--sha256", pin)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            self.call("hit")
        self.assertEqual(raw, (out / "overlap.json").read_bytes())

    def test_bad_zip_foreign_file_and_output_inside_inputs_cannot_publish(self):
        self.refused("another-name/out")
        self.refused("foreign", "--release", str(self.home / "missing"))
        (self.other / "unexpected.json").write_text("extra", encoding="utf-8")
        self.refused("extra")
        self.first.write_bytes(b"not a reader task")
        self.refused("wrong")
        self.base = ["--candidate", str(self.first)]
        self.refused("none")

    def test_candidate_changed_between_checks_cannot_reuse_old_pin(self):
        self.assertEqual(self.call("first"), 0)
        pin = digest((self.home / "first/overlap.json").read_bytes())
        self.first = self.home / "changed.zip"
        Requests.create([record("new", text="What if the amount changed?")]).write_zip(self.first)
        self.base[1] = str(self.first)
        self.refused("invalidated", "--sha256", pin)

    def test_mixed_reference_sets_cannot_silently_replace_a_checked_packet(self):
        other = self.home / "extra.zip"
        Requests.create([record("new-two")]).write_zip(other)
        self.assertEqual(self.call("mixed", "--against", str(other)), 0)
        raw = (self.home / "mixed/overlap.json").read_bytes()
        pin = digest(raw)
        self.base = ["--candidate", str(self.first), "--against", str(other)]
        self.refused("removed", "--sha256", pin)
        self.refused("reordered", "--against", str(self.other), "--sha256", pin)
