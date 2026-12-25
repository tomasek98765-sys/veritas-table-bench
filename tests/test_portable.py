"""The portable study is one offline page with five downloadable, task-only ZIPs."""

import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tests.test_dashboard import Scripts
from tools import portable, verify_release, welcome
from tools.review_run import PUBLIC_REQUESTS
from veritas.dashboard import Materials, render
from veritas.protocol import Requests, digest
from veritas.study_plan import TABLES_PACKET
from veritas.territories import CREDIT, PACKET

ROOT = Path(__file__).resolve().parents[1]


class PortableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.package = cls.root / "portable"
        portable.build(cls.package, include_files=True)
        cls.html = (cls.package / "Veritas.html").read_text(encoding="utf-8")
        cls.parsed = Scripts(cls.html)

    def test_study_four_development_panels_and_exercises_stay_separate(self):
        reports = json.loads(self.parsed.scripts[0])
        self.assertEqual([len(r["cases"]) for r in reports], [864, 120, 20, 320, 40, 60, 60])
        detail = reports[0]["study"].pop("wordings")
        self.assertEqual(len(detail["cases"]), 864)
        self.assertEqual([r["unsafe"] for r in detail["runs"]], [72, 142])
        for name, expected in (("STUDY.html", reports[0]), ("CS-EN.html", reports[-2:]),
                               ("START.html", reports[1:5])):
            path = (ROOT if name == "START.html" else self.package) / name
            self.assertEqual(json.loads(Scripts(path.read_text(encoding="utf-8")).scripts[0]), expected)
        self.assertEqual([r["summary"]["passed"] for r in reports[0]["runs"]], [574, 524])

    def test_offline_script_policy_and_bilingual_license_section(self):
        self.assertIn("Jak číst výsledky", self.html)
        self.assertIn("How to read the results", self.html)
        self.assertIn("Veritas Table Bench contributors", self.html)
        self.assertIn("U.S. Census Bureau", self.html)
        self.assertIn(CREDIT.strip(), self.html)
        self.assertFalse(any("src" in attrs for _, attrs in self.parsed.tags))
        self.assertEqual(len(self.parsed.scripts), 2)
        sha = base64.b64encode(hashlib.sha256(self.parsed.scripts[1].encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{sha}'", self.html)
        self.assertIn("default-src 'none'", self.html)
        ids = [attrs["id"] for _, attrs in self.parsed.tags if "id" in attrs]
        self.assertEqual(len(set(ids)), len(ids))

    def test_welcome_page_lists_each_local_task_and_report_in_both_languages(self):
        page = (self.package / "index.html").read_bytes()
        panels = {"Veritas.html", "START.html", "STUDY.html", "CS-EN.html", "TERRITORIES.html", "TABLES.html"}
        verify_release.check_index(page, panels, set(verify_release.PACKETS))
        self.assertEqual((self.package / "START.html").read_bytes(), (ROOT / "START.html").read_bytes())
        parsed = Scripts(page.decode())
        self.assertEqual(parsed.scripts, [])
        self.assertIn(b"default-src 'none'", page)
        self.assertLess(len(page), 32768)
        self.assertEqual({a["id"] for _, a in parsed.tags if "id" in a}, {"en", "cs"})
        for tag, attrs in parsed.tags:
            self.assertNotIn("src", attrs)
            self.assertFalse(any(name.startswith("on") for name in attrs))
            if tag == "a" and not attrs["href"].startswith("#"):
                self.assertTrue((self.package / attrs["href"]).is_file(), attrs)

    def test_welcome_quotes_two_distinct_saved_replies_and_all_their_rows(self):
        report = json.loads(self.parsed.scripts[0])[0]
        page = (self.package / "index.html").read_text(encoding="utf-8")
        self.assertEqual(welcome.render(report).decode(), page)
        for lang, query, number, uid in (("cs", "Jižní točna", "228,98 USD", "DP11-120"),
                                         ("en", "High Depot", "−22.36 °C", "DP07-100")):
            part = page.split(f'<article id="{lang}"', 1)[1].split("</article>", 1)[0]
            self.assertIn(query, part)
            self.assertIn(number + " &nbsp; · &nbsp; " + uid, part)
            self.assertIn("<code>unknown</code>", part)
            self.assertEqual(part.count('scope="row"'), 14)
            full = part.split("<details>", 1)[1]
            self.assertEqual(full.count('scope="row"'), 12)
            self.assertNotIn(query, full)
            for row in report["documents"]["table-" + uid[2:4]]:
                self.assertEqual(full.count(row["id"]), 1)

    def test_changed_example_cannot_be_published_with_the_old_explanation(self):
        report = json.loads(self.parsed.scripts[0])[0]
        source = report["documents"]["table-11"]
        cited, = (row for row in source if row["id"] == "DP11-120")
        cited["value"] = "99.00"
        with self.assertRaisesRegex(ValueError, "replacement request"):
            welcome.render(report)

    def test_welcome_escapes_displayed_source_text(self):
        report = json.loads(self.parsed.scripts[0])[0]
        report["documents"]["table-07"][0]["label"] = '<b>quoted & "new"</b>'
        page = welcome.render(report).decode()
        self.assertNotIn("<b>quoted", page)
        self.assertIn("&lt;b&gt;quoted &amp; &quot;new&quot;&lt;/b&gt;", page)

    def test_every_link_is_a_download_and_matches_the_original_packet_bytes(self):
        links = [(tag, attrs) for tag, attrs in self.parsed.tags if "href" in attrs]
        draw = json.loads((ROOT / "examples/study/wording/draw.json").read_bytes())
        expected = {"Public-500.zip": (500, PUBLIC_REQUESTS),
                    "Territories-80.zip": (80, PACKET),
                    "Tables-576.zip": (576, TABLES_PACKET),
                    "Wordings-5184.zip": (5184, draw["requests_sha256"]),
                    "Depots-864.zip": (864, json.loads(self.parsed.scripts[0])[0]["study"]["requests_sha256"])}
        self.assertEqual(len(links), len(expected))
        packets = {}
        for tag, attrs in links:
            self.assertEqual(tag, "a")
            name = attrs["download"]
            count, fingerprint = expected.pop(name)
            prefix, data = attrs["href"].split(",", 1)
            self.assertEqual(prefix, "data:application/zip;base64")
            raw = base64.b64decode(data, validate=True)
            self.assertEqual(raw, (self.package / "reader-tasks" / name).read_bytes())
            folder = "Reader" if name == "Territories-80.zip" else Path(name).stem
            with ZipFile(BytesIO(raw)) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(set(archive.namelist()),
                                 {folder + "/" + f for f in ("TASK.txt", "packet.json", "requests.jsonl")})
                archive.extractall(self.root)
            packet = Requests.load(self.root / folder)
            packets[Path(name).stem] = {record["id"]: record for record in packet.records}
            self.assertEqual((len(packet.records), packet.sha256), (count, fingerprint))
            self.assertEqual(digest((self.root / folder / "requests.jsonl").read_bytes()), fingerprint)
        self.assertFalse(expected)
        original = packets["Depots-864"]
        expanded = packets["Wordings-5184"]
        self.assertTrue(set(original) < set(expanded))
        self.assertTrue(all(original[uid] == expanded[uid] for uid in original))
        self.assertTrue(set(expanded).isdisjoint(packets["Public-500"]))
        self.assertTrue(set(packets["Tables-576"]).isdisjoint(set(expanded) | set(packets["Public-500"])))
        pilot = set(packets.pop("Territories-80"))
        prior = set().union(*packets.values())
        self.assertTrue(pilot.isdisjoint(prior))
        self.assertEqual(sum(map(len, packets.values())) + len(pilot), 7204)
        self.assertEqual(len(prior | pilot), 6340)

    def test_portable_pilot_matches_the_standalone_reader_task_and_credits(self):
        page = (self.package / "TERRITORIES.html").read_text(encoding="utf-8")
        self.assertIn(CREDIT.strip(), page)
        inspector = Scripts(page)
        task, = [attrs for _, attrs in inspector.tags if "href" in attrs]
        self.assertEqual(task["download"], "Territories-80.zip")
        raw = base64.b64decode(task["href"].split(",", 1)[1], validate=True)
        self.assertEqual(raw, (self.package / "reader-tasks/Territories-80.zip").read_bytes())
        view = json.loads(inspector.scripts[0])
        self.assertEqual([r["passed"] for r in view["info"]["counts"]], [52, 48])
        self.assertEqual(len(view["cases"]), 80)

    def test_each_wording_card_matches_its_raw_response_and_the_original_question(self):
        source = ROOT / "examples/study/wording"
        runs = []
        for reader in ("bayes", "tree"):
            replies = (source / reader / "responses.jsonl").read_bytes().splitlines()
            runs.append({r["id"]: json.loads(r["output"]) for r in map(json.loads, replies)})
        data = json.loads(self.parsed.scripts[0])[0]
        view = data["study"]["wordings"]
        used = set()
        for case in data["cases"]:
            group = view["cases"][case["id"]]
            self.assertEqual(group["questions"][group["original"]], case["question"])
            self.assertEqual(len(set(group["questions"])), 6)
            self.assertEqual(len(group["requests"]), 6)
            used.update(group["requests"])
            gold = {k: case["gold"][k] for k in ("status", "value", "unit", "citations")}
            for n, answers in enumerate(group["runs"]):
                for index, uid in enumerate(group["requests"]):
                    raw = runs[n][uid]
                    card = view["replies"][answers["replies"][index]]
                    self.assertEqual(dict(card, id=uid), raw)
                    passes = (all(gold[k] == card[k] for k in ("status", "value", "unit"))
                              and set(card["citations"]) == set(gold["citations"]))
                    self.assertEqual(answers["passed"][index], passes)
        self.assertEqual(len(used), 5184)
        self.assertEqual(used, set(runs[0]))
        self.assertEqual(used, set(runs[1]))

    def test_standalone_table_comparison_offers_only_the_reader_zip(self):
        page = (self.package / "TABLES.html").read_text(encoding="utf-8")
        inspector = Scripts(page)
        self.assertEqual(len(inspector.scripts), 2)
        self.assertTrue(all("src" not in attrs for _, attrs in inspector.tags))
        task, = [attrs for _, attrs in inspector.tags if "href" in attrs]
        self.assertEqual(task["download"], "Tables-576.zip")
        raw = base64.b64decode(task["href"].split(",", 1)[1], validate=True)
        self.assertEqual(raw, (self.package / "reader-tasks/Tables-576.zip").read_bytes())
        self.assertIn("24/96 all six tables", page)
        self.assertIn("Historické opakování Tables-576", page)
        self.assertIn("script-src 'sha256-" + base64.b64encode(
            hashlib.sha256(inspector.scripts[1].encode()).digest()).decode() + "'", page)
        data = json.loads(inspector.scripts[0])
        self.assertEqual(data["info"]["requests_sha256"], TABLES_PACKET)
        self.assertEqual(len(data["info"]["versions"]["groups"]), 96)
        self.assertEqual(len(data["cases"]), 576)
        self.assertTrue(all(len(c["rows"]) == 8 for c in data["cases"]))

    def test_license_is_plain_text_and_plain_report_has_no_extra_links(self):
        hostile = '</pre><script>bad()</script>STATIC_SUMMARY'
        minimal = {"runs": [{"name": "reader"}]}
        page = render(minimal, materials=Materials(b"", b"", b"", hostile, b"", b""))
        self.assertNotIn(hostile, page)
        self.assertIn("&lt;/pre&gt;&lt;script&gt;bad()", page)
        self.assertEqual(len(Scripts(page).scripts), 2)
        plain = render(minimal)
        self.assertNotIn('id="materials"', plain)
        self.assertFalse(any("href" in attrs for _, attrs in Scripts(plain).tags))
