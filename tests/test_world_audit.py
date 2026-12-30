from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import unittest

from veritas.world import LANGUAGES
from tools.world.audit import matrix, verify
from tools.world.review_fields import check_terms, inventory, revision
from tools.world.review_page import review
from tools.world.hosted import labels as hosted_labels
from veritas.world.engine import SAMPLE, build, parse_csv
from veritas.world.results import practice, report
from veritas.protocol import Requests, digest, encoded


class InternationalCoverage(unittest.TestCase):
    def test_public_wording_and_its_fingerprint_are_included_in_the_review(self):
        fields = inventory()
        page = review().decode()
        hosted = hosted_labels()
        for code, groups in fields.items():
            self.assertIn("summaryOnly", groups["guide"])
            stamp = revision(code, groups)
            self.assertIn(code + " · SHA-256 · " + stamp, page)
            for k, v in hosted[code].items():
                self.assertEqual(groups["web"].get(k, groups["replay"].get(k)), v)
            changed = deepcopy(groups)
            changed["web"]["privacy"] += "!"
            self.assertNotEqual(stamp, revision(code, changed))

    def test_factual_anchors_reject_plausible_but_incorrect_translation_changes(self):
        original = inventory()["cs"]
        for key, field, before, replacement in (
            ("guide", "reviewCandidate", "B", "A"), ("guide", "wasHidden", "A", "B"),
            ("guide", "placesAll", "216", "360"), ("guide", "placesNote", "2025", "2026"),
            ("guide", "placesDesign", "A", "B"), ("guide", "placesNote", "JSON", "CSV"),
            ("guide", "wilsonNote", "95", "99"), ("guide", "smallWarning", "5", "4"),
            ("guide", "archiveNote", "48", "84"), ("guide", "report", "HTML", "TXT"),
            ("guide", "mapError", "128", "256"), ("guide", "shortSet", "3", "7"),
            ("replay", "pairs", "48", "84"), ("replay", "chooseCase", "48", "28"),
            ("web", "signalNote", "16", "15"), ("replay", "sizeNote", "Q8_0", "Q4_0"),
            ("web", "privacy", "GitHub", "Web"), ("replay", "invalid", "null", "0"),
            ("replay", "brief", "SVP-861", "SVP-672"), ("interface", "header", "id,label", "label,id"),
        ):
            groups = deepcopy(original)
            self.assertIn(before, groups[key][field])
            groups[key][field] = groups[key][field].replace(before, replacement)
            with self.assertRaises(ValueError):
                check_terms("cs", groups)

    def test_instruction_and_question_matrix(self):
        manifest = matrix()
        self.assertEqual(len(set(manifest["packet_sha256"].values())), 30)
        self.assertEqual(len(set(manifest["locale_sha256"].values())), len(LANGUAGES))
        self.assertEqual(manifest["sample"]["pairs"], 91)
        self.assertEqual(manifest["distinct_requests"], 4704)
        self.assertEqual(manifest["question_instruction_track_combinations"], 392)
        self.assertEqual(set(manifest["guide_labels"].values()), {221})
        self.assertEqual(set(manifest["replay_labels"].values()), {51})
        self.assertEqual(set(manifest["web_labels"].values()), {43})
        self.assertEqual(set(manifest["interface_labels"].values()), {130})
        self.assertEqual(manifest["sample"]["statuses"], dict(answer=56, conflict=56, unknown=56))

    def test_reject_incorrect_hidden_reference_even_when_packet_matches(self):
        original = build(parse_csv(SAMPLE), ["cs", "de", "ja"])
        cases = deepcopy(original.cases)
        answer = next(c["gold"] for c in cases if c["gold"]["citations"] == ["K-22"])
        answer["citations"] = ["K-36"]
        with self.assertRaisesRegex(ValueError, "disagrees with table"):
            verify(replace(original, cases=cases))

    def test_body_injection_rejected_even_with_fresh_checksum(self):
        project = build(parse_csv(SAMPLE), ["de", "ur"], track="structured")
        records = deepcopy(project.packet.records)
        records[0]["prompt"] = records[0]["prompt"].replace('"lang":', '"gold":true,"lang":', 1)
        records[0]["prompt_sha256"] = digest(records[0]["prompt"].encode())
        with self.assertRaisesRegex(ValueError, "reader projection"):
            verify(replace(project, packet=Requests.create(records)))

    def test_legacy_size_and_mixed_scripts(self):
        rows = [dict(id="B-" + str(i), label=f"نخلة 桜 बर्च Birke {i}", value=str(i) + ".00", unit="kg")
                for i in range(40)]
        p = build(rows, track="structured")
        self.assertEqual(len(p.cases), 1680)
        verify(p)
        controls = report(p, practice())["runs"]
        self.assertEqual([r["summary"]["passed"] for r in controls], [840, 1680])
        self.assertTrue(all(v["total"] == 120 for v in controls[1]["pairs"]))
        self.assertGreater(len(encoded(rows)), 2000)
        larger = build(rows + [dict(id="B-41", label="K", value="10", unit="kg")], ["cs"])
        self.assertEqual(len(larger.cases), 123)
        verify(larger)


if __name__ == "__main__":
    unittest.main()
