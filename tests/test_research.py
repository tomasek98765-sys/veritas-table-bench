"""Protect the integrated download, source credits and bilingual navigation."""

from __future__ import annotations

import copy
from html import unescape
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from experiments.districts import page as district_page
from experiments.signal48 import page as signal_page
from tools import collection, collection_guides, collection_links, research, research_page, review_run
from tools.package_release import write_zip
from veritas import CLASSIC_VERSION
from veritas.protocol import digest as sha

ROOT = research.ROOT


class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = district_page.dataset()
        cls.signal = json.loads((ROOT / "experiments/signal48/results/recount.json").read_bytes())
        cls.order = json.loads((ROOT / "experiments/order/results.json").read_bytes())
        cls.placement = json.loads((ROOT / "experiments/placement/results.json").read_bytes())
        cls.names = json.loads((ROOT / "experiments/names/results.json").read_bytes())

    def test_downloadable_demos_reproduce_the_archived_attempts_byte_for_byte(self):
        examples = {"Districts-576": district_page.render("en", data=self.data),
                    "Signal-48": signal_page.render("en")}
        for name, blob in examples.items():
            path = ROOT / "docs/demo" / (name + ".html")
            self.assertEqual(len(path.read_bytes()), len(blob))
            self.assertEqual(path.read_bytes(), blob)
        for _, suffix in research.LANGUAGES:
            data = (ROOT / f"docs/demo/overview{suffix}.png").read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(int.from_bytes(data[16:20], "big"), 1280)

    def test_both_start_pages_use_the_registered_first_replies_and_all_task_links(self):
        for lang, suffix in research.LANGUAGES:
            raw = research_page.render(lang, self.data, self.signal, collection.WHEEL, self.order, self.placement, self.names)
            nav = collection_links.Navigation(raw)
            self.assertEqual(nav.lang, lang)
            self.assertEqual(nav.scripts, 0)
            self.assertTrue({"studies", "develop", "main", "results", "packets"} <= nav.ids)
            links = {a for a, _ in nav.links}
            self.assertIn(f"Veritas {CLASSIC_VERSION} · ".encode(), raw)
            self.assertIn(f"languages/Veritas-Languages.html?guide=trial#{lang}", links)
            self.assertIn(f"languages/Veritas-Languages.html?guide=places&set={lang}#{lang}", links)
            self.assertIn(f"languages/Veritas-Languages.html?guide=anchor&set={lang}#{lang}", links)
            self.assertIn(f"explore/Districts-576{suffix}.html", links)
            self.assertIn(f"explore/Signal-48{suffix}.html", links)
            self.assertIn(f"explore/Agreement{suffix}.html", links)
            self.assertIn(f"explore/Pairs{suffix}.html", links)
            self.assertIn(f"guides/paired-review{suffix}.html", links)
            self.assertIn(f"guides/overlap{suffix}.html", links)
            self.assertIn(f"guides/lab{suffix}.html", links)
            self.assertIn(f"explore/FirstSteps{suffix}.html", links)
            self.assertIn(f"guides/returns{suffix}.html", links)
            starter = collection_links.Navigation((ROOT / "START.html").read_bytes())
            for action in ("csv", "saved"):
                self.assertIn(f"explore/START.html#{action}-{lang}", links)
                self.assertIn(f"{action}-{lang}", starter.ids)
            self.assertIn(f"guides/compatibility{suffix}.html", links)
            self.assertIn(f"guides/review{suffix}.html", links)
            self.assertIn("share/Veritas-Return.pyz", links)
            self.assertIn("overlap/Veritas-Overlap.pyz", links)
            self.assertIn("overlap/comparisons.tsv", links)
            self.assertIn("overlap/catalog.json", links)
            self.assertIn(f"guides/agreement{suffix}.html", links)
            self.assertIn(f"guides/omission{suffix}.html", links)
            self.assertIn(f"guides/filters{suffix}.html", links)
            self.assertIn(f"explore/Review{suffix}.html", links)
            self.assertIn(f"guides/key-review{suffix}.html", links)
            self.assertIn(f"explore/Filters{suffix}.html", links)
            self.assertIn(f"explore/Beroun{suffix}.html", links)
            self.assertIn(research.TASK_ROOT + research.BEROUN, links)
            self.assertIn(f"explore/Names{suffix}.html", links)
            self.assertIn(research.TASK_ROOT + research.NAMES, links)
            self.assertIn("evidence/names/models/review.html", links)
            self.assertIn("26/40 → 10/40", raw.decode())
            self.assertIn("24/40 → 12/40", raw.decode())
            self.assertIn("717", raw.decode())
            self.assertTrue(set(research.EVIDENCE) <= links)
            self.assertIn(research.TASK_ROOT + "CREDIT.txt", links)
            self.assertIn(research.TASK_ROOT + research.MUNICIPALITIES, links)
            self.assertIn("45/54 → 1/54", raw.decode())
            self.assertIn("54/54 → 52/54", raw.decode())
            tasks = {a.removeprefix(research.TASK_ROOT).removesuffix(".zip").lower()
                     for a, _ in nav.links if a.startswith(research.TASK_ROOT) and a.endswith(".zip")}
            self.assertEqual(tasks, set(review_run.TASKS))
            self.assertEqual(len([a for a in links if a.startswith(("https:", "http:", "data:"))]), 0)
            for label in ("CZ0411", "CZ0413", "Sokolov", "Cheb", "179/192", "188/192", "139", "168"):
                self.assertIn(label, raw.decode())

    def test_changed_placement_counts_do_not_reach_the_home_page(self):
        broken = copy.deepcopy(self.placement)
        broken["overlap"]["both"] -= 1
        with self.assertRaisesRegex(ValueError, "Placement totals"):
            research_page.render("cs", self.data, self.signal, collection.WHEEL, self.order, broken, self.names)

    def test_names_screen_reads_primary_and_secondary_counts_from_verified_results(self):
        for field in ("complete_to_resolved", "primary"):
            copy_data = copy.deepcopy(self.names)
            copy_data["results"]["gru"][field]["n"] -= 1
            with self.assertRaisesRegex(ValueError, "incorrect Names"):
                research_page.render("en", self.data, self.signal, collection.WHEEL, self.order, self.placement, copy_data)

    def test_beroun_guides_keep_the_registered_digests_and_reader_files(self):
        guide = (ROOT / "docs/submissions.md").read_text(encoding="utf-8")
        for task in ("beroun-576", "placement-768", "names-240"):
            directory, packet, _ = review_run.COMPANIONS[task]
            digest, = (h for h, k in review_run.REGISTERED_REQUESTS.items() if k == task)
            self.assertIn(digest, guide)
            self.assertIn(f"../experiments/{directory}/frozen/{packet}", guide)
            self.assertIn(f"**--task {task}**", guide)
            source = ROOT / "experiments" / directory
            for suffix in ("", ".cs"):
                text = (source / f"README{suffix}.md").read_text(encoding="utf-8")
                self.assertIn(sha((source / "results.json").read_bytes()), text)
                self.assertIn(f"frozen/{packet}", text)
                self.assertIn(f"tools.review_run --task {task} ", text)

    def test_shared_error_page_is_portable_and_covers_all_registered_numeric_errors(self):
        source = (ROOT / "docs/demo/Agreement.html").read_bytes()
        nav = collection_links.Navigation(source)
        self.assertEqual(nav.scripts, 0)
        self.assertTrue(all(href.startswith("#") and href[1:] in nav.ids for href, _ in nav.links))
        reports = json.loads((ROOT / "experiments/agreement/reports.json").read_bytes())
        total = sum(v["counts"]["rules"]["numeric_row"]["both_wrong"] for v in reports.values())
        self.assertEqual(sum("-q-" in name for name in nav.ids), total)
        self.assertEqual(len({name.split("-q-")[1] for name in nav.ids if "-q-" in name}), 94)
        for task, result in reports.items():
            if result["first_numeric_error"]:
                self.assertIn(task + "-" + result["first_numeric_error"], nav.ids)
            self.assertIn(result["checks_sha256"].encode(), source)
        self.assertIn((ROOT / "experiments/districts/CREDIT.txt").read_bytes(), source)
        self.assertIn(b"XCZ0422", source)
        self.assertIn("omission", nav.ids)
        self.assertIn(b"q-0499d1d7b055271a4113df66", source)
        self.assertIn(b'for="cs"', source)

    def test_an_unsupported_example_or_changed_bar_blocks_publication(self):
        tr = lambda a, b: a
        for key in ("reply", "age", "target"):
            data = copy.deepcopy(self.data)
            found = next(c for c in data["cards"] if c["id"] == data["first"])
            if key == "reply":
                found["raw"][0] = json.dumps({"status": "abstain"})
            elif key == "age":
                data["tables"][2024][0]["value"] = "0.0"
            else:
                found["target"] = "CZ0000"
            with self.subTest(key=key), self.assertRaises(ValueError):
                research_page.example(data, tr)
        row = copy.deepcopy(self.data["summary"]["window"])
        row["details"]["answer_value_unit"] += 1
        with self.assertRaisesRegex(ValueError, "chart totals"):
            research_page.bar("Window", row, tr)

    def test_guide_commands_have_the_same_bytes_in_both_languages(self):
        for name in research.GUIDES:
            previous = None
            for lang, suffix in research.LANGUAGES:
                data = (ROOT / f"docs/{name}{suffix}.md").read_bytes()
                html = collection_guides.render(name, lang, data, links=research.guide_links())
                nav = collection_links.Navigation(html)
                self.assertEqual(nav.lang, lang)
                self.assertEqual(nav.scripts, 0)
                url = {a for a, _ in nav.links if a.startswith("https:")}
                self.assertEqual(url, set(research.ORIGINALS) if name == "batch-responses" else set())
                if name == "compatibility":
                    self.assertIn((f"../developer/docs/evidence{suffix}.md", None), nav.links)
                if name == "review":
                    self.assertIn(("../languages/Veritas-Languages.html" + collection_links.REVIEW_EXAMPLE + lang,
                                   None), nav.links)
                    self.assertIn(("../developer/examples/review/places.csv", None), nav.links)
                original = re.findall(r"~~~(?:sh|csv)\n(.+?)\n~~~", data.decode(), re.S)
                shown = [unescape(s) for s in re.findall(r"<pre><code>(.+?)</code></pre>", html.decode(), re.S)]
                self.assertEqual(original, shown)
                if name in ("value-probe", "lab", "returns", "compatibility") and lang == "cs":
                    shown = [t.replace("--inspect cs", "--inspect en").replace("--lang cs", "--lang en") for t in shown]
                if previous is not None:
                    self.assertEqual(shown, previous)
                previous = shown
                if name == "fresh-study":
                    self.assertIn(b'<ol start="4">', html)
                self.assertNotIn(b"~~~", html)

    def test_reader_index_pins_credits_counts_and_request_bytes(self):
        credit = (ROOT / "experiments/districts/CREDIT.txt").read_bytes()
        files = {research.TASK_ROOT + "CREDIT.txt": credit, "developer/experiments/districts/CREDIT.txt": credit}
        municipalities = (ROOT / "experiments/filters/CREDIT.txt").read_bytes()
        files[research.TASK_ROOT + research.MUNICIPALITIES] = municipalities
        for path in ("filters", "filters/frozen", "order/frozen"):
            files["developer/experiments/" + path + "/CREDIT.txt"] = municipalities
        beroun = (ROOT / "experiments/cells/CREDIT.txt").read_bytes()
        files[research.TASK_ROOT + research.BEROUN] = beroun
        for path in ("cells", "cells/frozen", "placement/frozen"):
            files["developer/experiments/" + path + "/CREDIT.txt"] = beroun
        names = (ROOT / "experiments/names/CREDIT.txt").read_bytes()
        files[research.TASK_ROOT + research.NAMES] = names
        for path in ("names", "names/frozen"):
            files["developer/experiments/" + path + "/CREDIT.txt"] = names
        subset = tuple(t for t in research_page.TASKS if t[0].lower() in review_run.COMPANIONS)
        for label, _, _ in subset:
            folder, name, _ = review_run.COMPANIONS[label.lower()]
            files[research.TASK_ROOT + label + ".zip"] = (ROOT / "experiments" / folder / "frozen" / name).read_bytes()
        with tempfile.TemporaryDirectory() as tmp, patch.object(research_page, "TASKS", subset):
            base = Path(tmp)
            result = research.task_index(files, base / "ok").decode()
            self.assertIn("Districts-576", result)
            self.assertIn("Placement-768", result)
            self.assertIn("Beroun-576", result)
            self.assertIn("Names-240", result)
            self.assertIn(research.NAMES, result)
            for sha, task in review_run.REGISTERED_REQUESTS.items():
                if task in review_run.COMPANIONS:
                    self.assertIn(sha, result)
            bad = {**files, research.TASK_ROOT + "CREDIT.txt": b"changed"}
            with self.assertRaisesRegex(ValueError, "attribution"):
                research.task_index(bad, base / "credit")
            bad = {**files, research.TASK_ROOT + research.MUNICIPALITIES: b"changed"}
            with self.assertRaisesRegex(ValueError, "attribution"):
                research.task_index(bad, base / "municipality")
            bad = {**files, research.TASK_ROOT + research.BEROUN: b"changed"}
            with self.assertRaisesRegex(ValueError, "Beroun attribution"):
                research.task_index(bad, base / "beroun")
            bad = {**files, research.TASK_ROOT + research.NAMES: beroun}
            with self.assertRaisesRegex(ValueError, "Names attribution"):
                research.task_index(bad, base / "names")
            bad = {**files, research.TASK_ROOT + "Districts-576.zip": files[research.TASK_ROOT + "Signal-48.zip"]}
            with self.assertRaisesRegex(ValueError, "unregistered"):
                research.task_index(bad, base / "packet")

    def test_archive_reopened_and_verified_in_a_clean_directory(self):
        files = {"index.html": b"EN", "index.cs.html": b"CS", "verify.py": b"test"}
        files["SHA256SUMS"] = collection.manifest(files)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "example.zip"
            write_zip(path, files)
            self.assertEqual(research.verify_archive(path, files, root / "check"), 3)
            with self.assertRaisesRegex(ValueError, "incorrect ZIP"):
                research.verify_archive(path, dict(files, **{"index.cs.html": b"other"}), root / "bad")
            with ZipFile(path, "a") as z:
                z.writestr("extra", b"extra")
            with self.assertRaisesRegex(ValueError, "inventory"):
                research.verify_archive(path, files, root / "bad")
            self.assertFalse((root / "bad").exists())

    def test_citation_allowlist_is_scoped_to_the_original_page(self):
        pages = {"audit/review.html": b"<main>text</main>"}
        for name in ("index", *("guides/" + n for n in collection_guides.GUIDES)):
            for language, suffix in research.LANGUAGES:
                pages[name + suffix + ".html"] = f'<html lang="{language}"><main id="main"></main></html>'.encode()
        citation = f'<a href="{research.CREDIT}">CC BY</a>'.encode()
        pages["explore/source.html"] = citation
        allow = {"explore/source.html": [research.CREDIT]}
        self.assertEqual(collection_links.check(pages, citations=allow), (10, 0, 0, 0))
        for bad in (citation, citation.replace(b"<a ", b"<a download "), citation.replace(b"4.0", b"4.2")):
            trial = dict(pages)
            trial["index.html" if bad == citation else "explore/source.html"] += bad
            with self.assertRaises(ValueError):
                collection_links.check(trial, citations=allow)
