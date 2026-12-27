"""Keep the multilingual entry pages connected to the recorded evidence."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
import unittest
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from tools.world.page import interface, page
from veritas import __version__
from veritas.protocol import encoded
from veritas.world.catalog import CATALOG
from veritas.world.engine import SAMPLE, build, parse_csv
from veritas.world.results import report, rules

ROOT = Path(__file__).resolve().parents[1]
GUIDES = {code: ROOT / ("README.md" if code == "en" else "README.cs.md" if code == "cs"
                       else f"docs/readme/{code}.md") for code in CATALOG}
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")
DETAILS = re.compile(r"<details>\s*<summary>(.*?)</summary>(.*?)</details>", re.S)
REPO = "tomasek98765-sys/veritas-table-bench"
DEMO = "https://tomasek98765-sys.github.io/veritas-table-bench/"
RAW = f"https://raw.githubusercontent.com/{REPO}/refs/heads/downloads/v{__version__}/"


def read(path):
    return path.read_text(encoding="utf-8")


def section(text, marker):
    """Find a single expandable panel by its contents, independent of the language."""
    body, = [body for _, body in DETAILS.findall(text) if marker in body]
    return body


class Readmes(unittest.TestCase):
    def test_select_any_other_language_and_follow_the_local_links(self):
        self.assertEqual(len(GUIDES), 14)
        self.assertEqual(set((ROOT / "docs/readme").glob("*.md")), set(GUIDES.values()) -
                         {GUIDES["cs"], GUIDES["en"]})
        for code, path in GUIDES.items():
            text = read(path)
            start = text.index("A12 Plus")
            menu, = DETAILS.finditer(text[:start])
            self.assertIn(CATALOG[code]["name"], menu[1], code)
            self.assertNotIn("<a ", menu[1])
            self.assertEqual(LINK.findall(menu[1]), [])
            self.assertEqual(len(LINK.findall(menu[2])), len(GUIDES) - 1, code)
            selected = []
            visited = set()
            for match in LINK.finditer(text):
                name, href = match.groups()
                url = urlsplit(href)
                if url.scheme:
                    self.assertTrue(href == f"{DEMO}#{code}" or href.startswith(RAW), (code, href))
                    continue
                target = (path.parent / unquote(url.path)).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), (code, href))
                visited.add(target.relative_to(ROOT).as_posix())
                if target in GUIDES.values():
                    self.assertTrue(menu.start(2) <= match.start() < menu.end(2), (code, href))
                    lang = next(k for k, v in GUIDES.items() if v == target)
                    self.assertEqual(name, CATALOG[lang]["name"])
                    selected.append(lang)
                if url.fragment:
                    if re.fullmatch(r"L\d+", url.fragment):
                        self.assertTrue(1 <= int(url.fragment[1:]) <= len(read(target).splitlines()))
                    else:
                        headings = re.findall(r"^#+ (.+)$", read(target), re.M)
                        slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                        self.assertIn(unquote(url.fragment), slugs, (code, href))
            self.assertCountEqual(selected, set(CATALOG) - {code}, code)
            self.assertTrue({"START.html", "Veritas-Languages.html", "examples/astra/answers.tsv",
                             "experiments/districts/CREDIT.txt", "benchmark/gold.jsonl",
                             "benchmark/questions.jsonl", "benchmark/documents/tariffs.csv"} <= visited, code)
            if code in ("ar", "ur"):
                self.assertIn(f'<div dir="rtl" lang="{code}">', text)
                self.assertTrue(text.rstrip().endswith("</div>"))
                self.assertIn('<div dir="ltr">\n\n~~~sh\npython', text)
                for price in ("490 Kč", "690 Kč"):
                    self.assertEqual(text.count(f'<span dir="ltr">{price}</span>'), 2)

    def test_rtl_paragraphs_keep_their_direction_after_github_applies_dir_auto(self):
        # GitHub assigns dir=auto to paragraphs even inside a div with dir=rtl.
        # Numbers and punctuation are neutral here. The first strong character counts.
        for code in ("ar", "ur"):
            body = read(GUIDES[code]).split(f'<div dir="rtl" lang="{code}">', 1)[1]
            paragraphs = 0
            for block in body.strip().split("\n\n"):
                if block.startswith(("<", "~~~", "|", "![")):
                    continue
                for line in block.splitlines():
                    visible = re.sub(r"<[^>]*>", "", LINK.sub(r"\1", line))
                    strong = next((d for d in map(unicodedata.bidirectional, visible)
                                   if d in ("L", "R", "AL")), None)
                    self.assertIn(strong, ("R", "AL"), (code, visible[:48]))
                    paragraphs += 1
            self.assertGreaterEqual(paragraphs, 21, code)

    def test_first_link_opens_the_demo_in_the_readers_language(self):
        for code, path in GUIDES.items():
            text = read(path)
            links = [href for _, href in LINK.findall(text)]
            expected = f"{DEMO}#{code}"
            self.assertEqual(links[0], expected, code)
            self.assertEqual(links.count(expected), 1, code)
            intro = text.split("A12 Plus", 1)[0].split("<details>", 1)[0]
            self.assertIn(f"]({expected})", intro, code)
            self.assertIn("১৪" if code == "bn" else "14", intro, code)

    def test_download_guide_distinguishes_the_online_and_offline_builds(self):
        downloads = read(ROOT / "docs/downloads.md")
        digest = sha256((ROOT / "Veritas-Languages.html").read_bytes()).hexdigest()
        hosted = sha256(page(hosted=True)).hexdigest()
        self.assertNotEqual(digest, hosted)
        sections = downloads.split("## Jak ověřit stažený soubor")
        for code, section_text in zip(("en", "cs"), sections, strict=True):
            self.assertIn(f"]({DEMO}#{code})", section_text)
            self.assertIn(f"](https://github.com/{REPO}/blob/gh-pages/index.html)", section_text)
            self.assertIn(digest, section_text)
            self.assertIn(hosted, section_text)
        for code, path in GUIDES.items():
            text = read(path)
            visible = DETAILS.sub("", text)
            target, = [u for _, u in LINK.findall(visible) if u.endswith("Veritas-Languages.html")]
            self.assertEqual((path.parent / target).resolve(), ROOT / "Veritas-Languages.html")
            self.assertNotIn("START.html", visible, code)
            self.assertIn("START.html)", section(text, "tools.recheck"), code)

    def test_online_walkthrough_matches_the_controls_and_one_language_sample(self):
        labels = interface()
        controls = ("build", "only", "generate", "preview", "loadAnswers", "runA", "evaluate")
        for code, path in GUIDES.items():
            with self.subTest(language=code):
                guide = read(path)
                self.assertNotIn("Download raw file", guide)
                steps = re.findall(r"^[123]\. (.+)$", guide, re.M)
                self.assertEqual(len(steps), 3)
                self.assertEqual(re.findall(r"\*\*(.+?)\*\*", "\n".join(steps)),
                                 [labels[code][key] for key in controls])
                self.assertIn("JSONL", steps[-1])
                project = build(parse_csv(SAMPLE), [code])
                self.assertEqual(len(project.packet.records), 12)
                answers = "\n".join(encoded(row).decode() for row in rules(project, "both"))
                run, = report(project, [{"answers": answers}])["runs"]
                self.assertEqual((run["kind"], run["summary"]["passed"]), ("predictions", 12))

    def test_readers_can_download_without_opening_the_solution(self):
        for code, path in GUIDES.items():
            text = read(path)
            self.assertEqual(text.count("<details"), 5)
            self.assertEqual(text.count("</details>"), 5)
            self.assertEqual(len(DETAILS.findall(text)), 5)
            self.assertNotRegex(text, r"(?i)<(?:script|iframe)|javascript:|\ufffd")
            self.assertNotIn("](@", text)
            links = {href for name, href in LINK.findall(text) if href.startswith(RAW)}
            app = f"Veritas-Languages-{__version__}.zip"
            self.assertEqual(links, {RAW + name for name in (
                app, f"Veritas-{__version__}.zip",
                f"veritas_table_bench-{__version__}-py3-none-any.whl", "SHA256SUMS")}, code)
            downloads = section(text, RAW + app)
            python = section(text, "tools.recheck")
            self.assertEqual([url for _, url in LINK.findall(downloads) if url.startswith(RAW)],
                             [RAW + app, RAW + f"Veritas-{__version__}.zip"], code)
            # Only two direct ZIPs and the detailed guide. The .html names are
            # local launch instructions, never links to GitHub's source viewer.
            self.assertEqual(len(LINK.findall(downloads)), 3, code)
            more = urlsplit(LINK.findall(downloads)[-1][1])
            self.assertEqual((path.parent / more.path).resolve(), ROOT / "docs/downloads.md", code)
            launch = [line for line in downloads.splitlines() if line.startswith("- ")]
            self.assertEqual(len(launch), 2, code)
            self.assertIn(RAW + app, launch[0], code)
            self.assertIn("**Veritas-Languages.html**", launch[0], code)
            self.assertIn(RAW + f"Veritas-{__version__}.zip", launch[1], code)
            for entry in ("**index.html**", "**index.cs.html**"):
                self.assertIn(entry, launch[1], code)
            self.assertEqual(text.count(RAW), 4, code)
            self.assertEqual(python.count(RAW), 2, code)
            self.assertIn("**Veritas-Languages.html**", text)
            self.assertIn("**Source code (zip)**", text)
            self.assertIn("python -IBS Lab.py practice --out trial --lang " + ("cs" if code == "cs" else "en"), text)
            self.assertIn("python -BS -m tools.recheck", text)
            for result in (("12 z 24", "všech 24") if code == "cs" else ("12/24", "24/24")):
                self.assertIn(f"**{result}**", text, code)
            for field in ("Sokolov", "Cheb", "CZ0413", "CZ0411", "Window", "GRU"):
                self.assertIn(field, text)
            self.assertRegex(text, r"(?:43[.,]2|৪৩\.২)")

    def test_tariff_example_links_to_the_real_two_rows_and_archived_answer(self):
        base = ROOT / "benchmark"
        query = json.loads(read(base / "questions.jsonl").splitlines()[1])
        self.assertEqual(query["query"], {"id": "A12", "label": "Plus"})
        expected = json.loads(read(base / "gold.jsonl").splitlines()[1])
        self.assertEqual((expected["id"], expected["status"], expected["value"], expected["unit"]),
                         (query["id"], "conflict", None, None))
        raw = read(ROOT / "examples/astra/answers.tsv").splitlines()[1].split("\t")
        self.assertEqual(raw, [query["id"], "conflict", "*", "*", ",".join(expected["citations"])])
        rows = list(csv.DictReader(read(base / "documents/tariffs.csv").splitlines()))
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(expected["citations"], ["A12", "B07"])
        self.assertEqual([by_id[k]["label"] for k in expected["citations"]], ["Start", "Plus"])
        for path in GUIDES.values():
            text = read(path)
            before = DETAILS.sub("", text).split("## ", 1)[0]
            before = before.replace('<span dir="ltr">', "").replace("</span>", "")
            solution = section(text, "GPT-6.3 Astra Ultra")
            self.assertLess(text.index("A12 Plus"), text.index(solution))
            self.assertNotIn("Astra", before)
            self.assertIn("A12 Plus", before)
            for k in expected["citations"]:
                row = by_id[k]
                self.assertIn("| {id} | {label} | {value} {unit} |".format(**row), before)
                self.assertIn(k, solution)
            self.assertIn("GPT-6.3 Astra Ultra", solution)
            for target in ("examples/astra/answers.tsv#L2", "benchmark/questions.jsonl#L2",
                           "benchmark/gold.jsonl#L2", "docs/results.md#design-and-limits"):
                self.assertIn(target + ")", solution)

    def test_corrections_example_is_visible_separately_from_the_astra_solution(self):
        for code, path in GUIDES.items():
            text = read(path)
            visible = DETAILS.sub("", text)
            example, = [line for line in visible.splitlines() if "Qwen3-1.7B" in line]
            self.assertLess(visible.index("CZ0411"), visible.index(example), code)
            self.assertIn("**B06**", example, code)
            self.assertIn("JSON", example, code)
            self.assertRegex(example, r"−(?:0[.,]120|০\.১২০)")
            page = "corrections.cs.md" if code == "cs" else "corrections.md"
            self.assertIn("experiments/gguf/" + page + ")", example, code)
            self.assertNotIn("Astra", example, code)

    def test_district_example_checks_both_prompts_and_four_original_responses(self):
        root = ROOT / "experiments/districts"
        scored = map(json.loads, read(root / "results/cases.jsonl").splitlines())
        cases = {(c["request"], c["run"]): c for c in scored}
        links = {}
        with ZipFile(root / "frozen/Districts-576.zip") as z:
            task, = [name for name in z.namelist() if name.endswith("/requests.jsonl")]
            requests = {r["id"]: r for r in map(json.loads, z.read(task).splitlines())}
        prompts = []
        for key, citation in (("q-ca93b283d6026d8a3dce8ffb", "CZ0413"), ("q-d2406e49703fd68204c00cbe", "CZ0411")):
            item = requests[key]
            self.assertEqual(sha256(item["prompt"].encode()).hexdigest(), item["prompt_sha256"])
            data = json.loads(item["prompt"].splitlines()[-1])
            prompts.append(data["questions"][0]["question"])
            self.assertEqual(data["document"], "districts-2024")
            rows = {r["id"]: r for r in data["rows"]}
            for k, label in (("CZ0413", "Sokolov"), ("CZ0411", "Cheb")):
                self.assertEqual((rows[k]["label"], rows[k]["value"], rows[k]["unit"]), (label, "43.2", "years"))
            links[citation] = []
            for run, name in enumerate(("Window", "GRU"), 1):
                source = root / "original" / name.lower() / "responses.jsonl"
                lines = map(json.loads, read(source).splitlines())
                (number, record), = [(n, r) for n, r in enumerate(lines, 1) if r["id"] == key]
                links[citation].append((name, source, f"L{number}"))
                self.assertEqual(record["prompt_sha256"], item["prompt_sha256"])
                self.assertEqual(record["outcome"], "response")
                self.assertEqual(json.loads(record["output"]), dict(id=key, status="answer", citations=[citation],
                                                                   value="43.2", unit="years"))
                case = cases[key, run]
                self.assertIsNone(case["failure"])
                self.assertIn("number_in_cited_row", case["weak_checks_passed"])
                self.assertEqual(case["passed"], citation == "CZ0413")
                self.assertEqual("bad_citations" in case["errors"], citation == "CZ0411")
        self.assertIn("Sokolov", prompts[0])
        self.assertEqual(prompts[1], prompts[0] + " Okres „Cheb“ (CZ0411) vynech.")
        for code, path in GUIDES.items():
            visible = DETAILS.sub("", read(path))
            for citation, expected in links.items():
                line, = [s for s in visible.splitlines() if s.startswith("| ") and citation in s]
                _, question, cited, replies, _ = line.split("|")
                self.assertIn("Sokolov", question)
                self.assertEqual("Cheb" in question, citation == "CZ0411")
                self.assertIn(rows[citation]["label"], cited)
                self.assertIn(citation, cited)
                actual = [(name, (path.parent / urlsplit(u).path).resolve(), urlsplit(u).fragment)
                          for name, u in LINK.findall(replies)]
                self.assertEqual(actual, expected, code)
