"""Contract with Veritas 1.0 and the private multilingual extension."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

from tools import first_steps, lab_project
from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG, _check, instructions, question
from veritas.world.engine import SAMPLE, build, checked_rows, parse_csv, standard
from veritas.data import FIELDS
from veritas.datasets import generated_suite
from veritas.prompts import instructions as stable
from veritas.protocol import digest, unpack


class WorldLanguages(unittest.TestCase):
    def setUp(self):
        self.rows = parse_csv(SAMPLE)

    def test_exact_contract(self):
        self.assertEqual(set(CATALOG), set("cs de en es fr pt zh ja hi bn id ar ur ru".split()))
        self.assertEqual({k for k, v in CATALOG.items() if v["dir"] == "rtl"}, {"ar", "ur"})
        self.assertEqual(CATALOG["zh"]["tag"], "zh-Hans")
        self.assertEqual(CATALOG["pt"]["tag"], "pt-BR")
        for code in LANGUAGES:
            for field in ("question", "instructions"):
                with self.subTest(code=code, field=field), self.assertRaises(ValueError):
                    _check(code, dict(CATALOG[code], **{field: "missing"}))
            for track in ("text", "structured"):
                guide = instructions(code, track)
                self.assertEqual("query" in guide, track == "structured")
                if code in ("cs", "en"):
                    self.assertEqual(guide, stable(code, track))
            self.assertIn("{id}", question(code, dict(id="x", label="{id}")))

    def test_frozen_exercises_and_cases(self):
        self.assertEqual(SAMPLE.encode(), lab_project.SAMPLE)
        tutorial = first_steps.build()
        self.assertEqual(self.rows, tutorial["rows"])
        original = generated_suite(Path("."), {"custom": self.rows}, "paired")
        project = build(self.rows)
        self.assertEqual(len(project.cases), 168)
        self.assertEqual(len({c["id"] for c in project.cases}), 168)
        self.assertEqual(project.packet.sha256, digest(project.requests()))
        self.assertEqual(project.packet.sha256, "e59c28114e0a3bdd547e396c6ba73f20fb623f030d07c6ebe7ca0c7af2d0e01b")
        for q, g in zip(original.questions, original.gold, strict=True):
            actual, = [c for c in project.cases if c["lang"] == q["lang"] and c["query"] == q["query"]]
            self.assertEqual(dict(q, id=actual["id"]), {k: actual[k] for k in q})
            self.assertEqual(dict(g, id=actual["id"]), actual["gold"])
        for code in ("cs", "en"):
            for i, lesson in enumerate(tutorial["lessons"]):
                self.assertEqual(CATALOG[code]["explain"][i], lesson[code]["reason"])

    def test_matched_queries_and_no_answer_key(self):
        for track in ("text", "structured"):
            project = build(self.rows, track=track)
            aligned = {}
            for case, req in zip(project.cases, project.packet.records, strict=True):
                self.assertEqual(set(req), {"id", "prompt_sha256", "prompt"})
                self.assertEqual(req["id"], case["id"])
                self.assertEqual(req["prompt_sha256"], digest(req["prompt"].encode()))
                guide, body = req["prompt"].removesuffix("\n").rsplit("\n", 1)
                self.assertEqual(guide, instructions(case["lang"], track))
                packet = json.loads(body)
                self.assertEqual(set(packet), {"document", "rows", "questions"})
                self.assertEqual(packet["rows"], self.rows)
                q, = packet["questions"]
                self.assertEqual(q["question"], case["question"])
                self.assertEqual(q["id"], case["id"])
                self.assertEqual(set(q), {"doc", "lang", "id", "question"} |
                                 ({"query"} if track == "structured" else set()))
                if track == "structured":
                    self.assertEqual(q["query"], case["query"])
                value = {k: case["gold"][k] for k in ("value", "unit", "status", "citations")}
                group = aligned.setdefault(case["group"], {})
                self.assertNotIn(case["lang"], group)
                group[case["lang"]] = (value, case["query"])
            self.assertEqual(len(aligned), 12)
            for group in aligned.values():
                self.assertEqual(set(group), set(CATALOG))
                self.assertTrue(all(c == group["cs"] for c in group.values()))
            # The frozen input protocol must never silently claim these requests.
            with self.assertRaises(ValueError):
                unpack(project.packet.records[0])

    def test_prompts_and_language_subset(self):
        pair = build(self.rows, ["ja", "de"])
        reverse = build(self.rows, ["de", "ja"])
        self.assertEqual(pair.requests(), reverse.requests())
        self.assertEqual(pair.codes, ["de", "ja"])
        de = build(self.rows, ["de"])
        self.assertEqual(de.packet.records, [r for c, r in zip(pair.cases, pair.packet.records)
                                              if c["lang"] == "de"])
        fixed = build(self.rows, ["de"], prompts="ja")
        self.assertNotEqual(de.packet.sha256, fixed.packet.sha256)
        self.assertTrue(all(r["prompt"].startswith(instructions("ja", "text")) for r in fixed.packet.records))
        self.assertTrue(all(c["lang"] == "de" for c in fixed.cases))
        for setting in (dict(codes=[]), dict(codes=["cs", "cs"]), dict(codes=["xx"]),
                        dict(codes="cs"), dict(prompts="xx"), dict(track="bad")):
            with self.subTest(setting=setting), self.assertRaises(ValueError):
                build(self.rows, **setting)

    def test_collisions_and_normalization(self):
        rows = parse_csv('id;label;value;unit\nqx0;Birke;−１２٫５;kg\nZ;東京;৯.९;kg')
        self.assertEqual([r["value"] for r in rows], ["-12.5", "9.9"])
        for c in build(rows).cases:
            if c["gold"]["status"] == "unknown":
                self.assertTrue("QXX" in c["question"])
        text = '\ufeffid\tlabel\tvalue\tunit\r\nAB\t赤\t-１，２\tm\r\nت٢\tأخضر\t۰,۵\tm'
        parsed = parse_csv(text, comma=True)
        self.assertEqual([r["value"] for r in parsed], ["-1.2", "0.5"])
        self.assertEqual(parse_csv(standard(parsed)), parsed)
        self.assertEqual(list(parsed[0]), FIELDS)
        self.assertEqual(standard(self.rows), SAMPLE)
        with self.assertRaises(ValueError):
            parse_csv(text)

    def test_bad_rows(self):
        for text in (SAMPLE.replace("unit", "unit,password"), SAMPLE.replace("Bříza", "dub"),
                     SAMPLE.replace("K-22", "K-17"), SAMPLE.replace("Dub", "D\u202eub"),
                     SAMPLE.replace("Dub", "「a」"), SAMPLE.replace("K-17", "K 17"),
                     SAMPLE.replace("Dub", 'D"ub'), SAMPLE.replace("12.4", "1e2"),
                     SAMPLE.replace("12.4", "1 000"), SAMPLE.replace("Dub", "x" * 161),
                     SAMPLE.replace("Bříza", "E\u0301").replace("Dub", "É"),
                     SAMPLE + "\n", SAMPLE + "x" * 65536, SAMPLE[:15], ""):
            with self.subTest(text=text[:60]), self.assertRaises(ValueError):
                parse_csv(text)
        for rows in ([self.rows[0]], self.rows * 11, [dict(r, private="no") for r in self.rows]):
            with self.assertRaises(ValueError):
                checked_rows(rows)


if __name__ == "__main__":
    unittest.main()
