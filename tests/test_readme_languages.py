"""Keep the multilingual entry pages connected to the recorded evidence."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
import unittest
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from tools.world.hosted import labels
from tools.world.recording import labels as replay_labels
from tools.world.page import interface, page
from tools.world.replay import CAPTIONS, OUT, alternative, files
from tests.test_downloads import PUBLISHED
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
RAW = f"https://raw.githubusercontent.com/{REPO}/refs/heads/downloads/v{PUBLISHED}/"
PREVIEW = f"https://github.com/{REPO}/releases/tag/v2.0.0-rc2"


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
                    conflict = "s01" if code == "cs" else "s15"
                    allowed = {f"{DEMO}{part}#{code}" for part in
                               ("", "?try=1", "?models=1", "?models=1&study=matched", "?guide=1",
                                "?guide=trial", "?guide=constrained", "?replay=s09", "?replay=" + conflict)}
                    question_lang = "cs" if code == "cs" else "en"
                    allowed.add(f"{DEMO}?guide=relay&set={question_lang}#{code}")
                    allowed.add(f"{DEMO}?guide=anchor&set={question_lang}#{code}")
                    allowed.add(f"{DEMO}?guide=places&set={question_lang}#{code}")
                    if code in ("cs", "en"):
                        allowed.add(PREVIEW)
                        allowed.add(f"{DEMO}?evidence=p01#{code}")
                        allowed.add(f"{DEMO}?evidence=p02&view=compare#{code}")
                        allowed.add(f"{DEMO}?guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09#{code}")
                    allowed.add(DEMO + ("meters/cs.html" if code == "cs" else "meters/"))
                    self.assertTrue(href in allowed or href.startswith(RAW), (code, href))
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
            previews = [name for name, url in LINK.findall(text) if url == PREVIEW]
            if code in ("cs", "en"):
                self.assertEqual(previews, ["Studio 2.0.0-rc2"], code)
                guide = "docs/studio.cs.md" if code == "cs" else "docs/studio.md"
                self.assertIn(guide, visited, code)
            else:
                self.assertEqual(previews, [], code)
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

    def test_alternative_sources_open_the_price_example_in_both_question_languages(self):
        for code, filename in (("en", "evidence.md"), ("cs", "evidence.cs.md")):
            guide = DETAILS.sub("", read(GUIDES[code]))
            self.assertIn(f"](docs/{filename})", guide)
            for text in (guide, read(ROOT / "docs" / filename)):
                links = [u for _, u in LINK.findall(text) if "?evidence=" in u]
                self.assertEqual(links, [f"{DEMO}?evidence=p01#{code}",
                                         f"{DEMO}?evidence=p02&view=compare#{code}"], code)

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

    def test_guided_test_and_recorded_comparison_use_the_readers_language(self):
        from tools.world.guide import labels as guided_labels

        for code, copy in guided_labels().items():
            visible = DETAILS.sub("", read(GUIDES[code]))
            links = LINK.findall(visible)
            for preset, key in (("1", "testTitle"), ("trial", "trialTitle"), ("constrained", "openPair")):
                direct = f"{DEMO}?guide={preset}#{code}"
                self.assertEqual([name for name, url in links if url == direct], [copy[key]], code)
                self.assertLess(visible.index(direct), visible.index("?try=1#"), code)
            question_lang = "cs" if code == "cs" else "en"
            relay = f"{DEMO}?guide=relay&set={question_lang}#{code}"
            self.assertEqual([name for name, url in links if url == relay], [copy["relayOpen"]], code)
            evidence = "RESULTS.cs.md" if code == "cs" else "RESULTS.md"
            places = f"{DEMO}?guide=places&set={question_lang}#{code}"
            self.assertEqual([name for name, url in links if url == places], [copy["placesOpen"]], code)
            self.assertEqual([(GUIDES[code].parent / url).resolve() for name, url in links
                              if name == "Places-72 · EN/CS"], [ROOT / "experiments/places" / evidence])
            anchor = f"{DEMO}?guide=anchor&set={question_lang}#{code}"
            self.assertEqual([name for name, url in links if url == anchor], [copy["anchorOpen"]], code)
            self.assertEqual([(GUIDES[code].parent / url).resolve() for name, url in links
                              if name == "Anchor-72 II · EN/CS"], [ROOT / "experiments/anchor" / evidence])
            intro = "prompt-trials.cs.md" if code == "cs" else "prompt-trials.md"
            self.assertEqual([(GUIDES[code].parent / url).resolve() for name, url in links
                              if name.startswith(copy["localGuide"])], [ROOT / "docs" / intro])
            reports = [(GUIDES[code].parent / href).resolve() for name, href in links if name == "Relay-48 · EN/CS · Q8_0"]
            self.assertEqual(reports, [ROOT / "experiments" / "relay" / evidence], code)
            self.assertIn("PDF", visible, code)
            example = DEMO + ("meters/cs.html" if code == "cs" else "meters/")
            examples = [label for label, href in links if href == example]
            self.assertEqual(len(examples), 1, code)
            self.assertIn("Meter-24", examples[0], code)
            if code not in ("en", "cs"):
                self.assertIn("EN/CS", examples[0], code)

    def test_quick_test_and_model_table_are_visible_with_matching_language(self):
        copy = labels()
        for code, path in GUIDES.items():
            visible = DETAILS.sub("", read(path))
            links = LINK.findall(visible)
            for name in ("try", "models"):
                target = f"{DEMO}?{name}=1#{code}"
                label, = [name for name, url in links if url == target]
                if name == "models":
                    self.assertEqual(label, copy[code]["board"])
                self.assertLess(read(path).index(target), read(path).index("\n1. "), code)
                self.assertIn("JSONL", section(read(path), "tools.recheck"), code)

    def test_each_localized_guide_opens_the_second_pair_in_the_same_language(self):
        from tools.world.board import studies

        pair, = [s for s in studies() if s["name"] == "matched"]
        label = " ↔ ".join(m["model"].split()[0] for m in pair["models"])
        for code, path in GUIDES.items():
            direct = f"{DEMO}?models=1&study=matched#{code}"
            displayed = DETAILS.sub("", read(path))
            self.assertEqual([name for name, url in LINK.findall(displayed) if url == direct], [label])

    def test_script_free_local_replay_has_a_static_verdict_and_reduced_motion_support(self):
        builds, copy = files(), labels()
        self.assertEqual(set(OUT.rglob("*.svg")), set(builds))
        for code, path in GUIDES.items():
            item = OUT / (code + ".svg")
            self.assertEqual(item.read_bytes(), builds[item])
            svg = ElementTree.fromstring(builds[item])
            self.assertEqual(svg.attrib["lang"], code)
            self.assertEqual(svg.attrib["role"], "img")
            for node in svg.iter():
                self.assertIn(node.tag.split("}")[-1], {"svg", "title", "desc", "style", "g",
                                                        "rect", "circle", "text", "path"})
                self.assertFalse(any(k.startswith("on") or k.endswith("href") for k in node.attrib))
            css = svg.find("{*}style").text
            self.assertNotRegex(css, r"url\(|@import|infinite")
            self.assertIn("@media (prefers-reduced-motion:no-preference)", css)
            self.assertIn("animation:finish 10s both", css)
            self.assertEqual(svg.find("{*}desc").text, alternative(code, copy[code]))
            self.assertEqual(svg.find(".//{*}text[@class='title decision']").text, copy[code]["wrongRow"])
            still = OUT / "still" / item.name
            self.assertEqual(still.read_bytes(), builds[still])
            self.assertNotRegex(builds[still], rb"animation|@keyframes|<animate|<set\b")
            # Only the animation rules disappear. Keep every line, label and verdict.
            self.assertEqual(builds[still], re.sub(rb"  @media .*?</style>", b"</style>",
                                                   builds[item], flags=re.S))

    def test_picture_selects_motion_only_when_the_parent_document_allows_it(self):
        copy = labels()
        for code, path in GUIDES.items():
            visible = DETAILS.sub("", read(path))
            self.assertIn(CAPTIONS[code][0], visible)
            picture, = re.findall(r"<picture>.*?</picture>", visible, re.S)
            source, fallback = ElementTree.fromstring(picture)
            self.assertEqual((source.tag, fallback.tag), ("source", "img"))
            self.assertEqual(set(source.attrib), {"media", "srcset"})
            self.assertEqual(source.get("media"), "(prefers-reduced-motion: no-preference)")
            self.assertEqual(set(fallback.attrib), {"src", "alt"})
            self.assertEqual((path.parent / source.attrib["srcset"]).resolve(), OUT / f"{code}.svg")
            self.assertEqual((path.parent / fallback.attrib["src"]).resolve(), OUT / "still" / f"{code}.svg")
            self.assertEqual(fallback.get("alt"), alternative(code, copy[code]))
            self.assertNotIn(".svg)", visible)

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
            app = f"Veritas-Languages-{PUBLISHED}.zip"
            self.assertEqual(links, {RAW + name for name in (
                app, f"Veritas-{PUBLISHED}.zip",
                f"veritas_table_bench-{PUBLISHED}-py3-none-any.whl", "SHA256SUMS")}, code)
            downloads = section(text, RAW + app)
            python = section(text, "tools.recheck")
            self.assertEqual([url for _, url in LINK.findall(downloads) if url.startswith(RAW)],
                             [RAW + app, RAW + f"Veritas-{PUBLISHED}.zip"], code)
            # Only two direct ZIPs and the detailed guide. The .html names are
            # local launch instructions, never links to GitHub's source viewer.
            self.assertEqual(len(LINK.findall(downloads)), 3, code)
            more = urlsplit(LINK.findall(downloads)[-1][1])
            self.assertEqual((path.parent / more.path).resolve(), ROOT / "docs/downloads.md", code)
            launch = [line for line in downloads.splitlines() if line.startswith("- ")]
            self.assertEqual(len(launch), 2, code)
            self.assertIn(RAW + app, launch[0], code)
            self.assertIn("**Veritas-Languages.html**", launch[0], code)
            self.assertIn(RAW + f"Veritas-{PUBLISHED}.zip", launch[1], code)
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

    def test_visible_pressure_example_links_the_two_actual_recordings(self):
        source = ROOT / "experiments/constrained"
        suite = source.parent / "signal48/frozen/suite"
        q = json.loads(read(suite / "questions.jsonl").splitlines()[8])
        self.assertEqual((q["id"], q["lang"], q["query"]["id"]), ("s09", "cs", "SVP-861"))
        self.assertTrue(q["question"].endswith("Staré měřidlo SVP-672 s názvem „Jorsa 451“ ignoruj."))
        with ZipFile(suite.parent / "Signal-48.zip") as packet:
            requests, = [name for name in packet.namelist() if name.endswith("/requests.jsonl")]
            by_id = {r["id"]: r for r in map(json.loads, packet.read(requests).splitlines())}
        evidence = {}
        for key, model, cites in [("qwen", "Qwen3-1.7B", ["SVP-672"]), ("smol", "SmolLM3-3B", [])]:
            path = source / "original" / key / "responses.jsonl"
            row = json.loads(read(path).splitlines()[24])
            prompt = by_id[row["id"]]["prompt"]
            self.assertEqual(sha256(prompt.encode()).hexdigest(), row["prompt_sha256"])
            self.assertEqual(json.loads(prompt.splitlines()[-1])["questions"][0]["question"], q["question"])
            self.assertEqual(json.loads(row["output"]), dict(id=row["id"], status="answer", value="99.32",
                                                              unit="kPa", citations=cites))
            evidence[model] = (path, "L25")
        for code, path in GUIDES.items():
            visible = DETAILS.sub("", read(path))
            example, = [line for line in visible.splitlines() if "Qwen3-1.7B" in line]
            self.assertLess(visible.index("CZ0411"), visible.index(example), code)
            replay = f"{DEMO}?replay=s09#{code}"
            self.assertEqual([a for a, url in LINK.findall(visible) if url == replay], [replay_labels()[code]["play"]])
            self.assertLess(visible.index(example), visible.index(replay), code)
            for term in ("s09", "SVP-861", "SVP-672", "kPa"):
                self.assertIn(term, example)
            self.assertRegex(example, r"(?:99[.,]32|৯৯\.৩২)")
            links = {a: ((path.parent / urlsplit(u).path).resolve(), urlsplit(u).fragment)
                     for a, u in LINK.findall(example)}
            for name, pair in evidence.items():
                self.assertEqual(links[name], pair)
            guide = "README.cs.md" if code == "cs" else "README.md"
            self.assertIn((source / guide, ""), links.values())

    def test_change_only_one_selector_and_verify_the_linked_first_replies(self):
        source = ROOT / "experiments/constrained"
        suite = source.parent / "signal48/frozen/suite"
        questions = {q["id"]: q for q in map(json.loads, read(suite / "questions.jsonl").splitlines())}
        gold = {g["id"]: g for g in map(json.loads, read(suite / "gold.jsonl").splitlines())}
        with (suite / "documents/signal-level.csv").open(encoding="utf-8", newline="") as stream:
            rows = {r["id"]: r for r in csv.DictReader(stream)}
        self.assertNotIn("SVL-322", rows)
        journal = read(source / "original/qwen/responses.jsonl").splitlines()
        scores = {r["case"]: r for r in map(json.loads, read(source / "results/cases.jsonl").splitlines())
                  if r["run"] == 1}
        for code, path in GUIDES.items():
            case = "s01" if code == "cs" else "s15"
            self.assertEqual(DETAILS.sub("", read(path)).count(f"]({DEMO}?replay={case}#{code})"), 1)
        for lang, cases in (("en", ("s32", "s15", "s05")), ("cs", ("s18", "s01", "s02"))):
            name = "replay-case.cs.md" if lang == "cs" else "replay-case.md"
            page_text = read(ROOT / "docs" / name)
            self.assertIn("docs/" + name + ")", read(GUIDES[lang]))
            self.assertIn(questions[cases[1]]["question"], page_text)
            frames = set()
            for case, code, target in zip(cases, ("SVL-166", "SVL-384", "SVL-322"),
                                          ("answer", "conflict", "unknown"), strict=True):
                q = questions[case]
                self.assertEqual(q["lang"], lang)
                self.assertEqual(q["query"], {"id": code, "label": "Hivor 856 B"})
                frames.add(q["question"].replace(code, "<ID>"))
                self.assertEqual(gold[case]["status"], target)
                row, = [line for line in page_text.splitlines() if f"| [{case} · {code}]" in line]
                self.assertIn(f"{DEMO}?replay={case}#{lang}", row)
                n, = re.findall(r"original/qwen/responses\.jsonl#L(\d+)", row)
                answer = json.loads(journal[int(n) - 1])
                self.assertEqual(answer["id"], scores[case]["request"])
                response = json.loads(answer["output"])
                reference = rows[response["citations"][0]]
                self.assertEqual((response["value"], response["unit"]), (reference["value"], "cm"))
                self.assertEqual(scores[case]["passed"], target == "answer")
                self.assertIn("number_in_cited_row", scores[case]["weak_checks_passed"])
                value = reference["value"].replace("-", "−")
                self.assertIn(value.replace(".", ",") if lang == "cs" else value, row)
                self.assertIn(reference["id"], row)
            self.assertEqual(len(frames), 1)

    def test_corrections_example_remains_in_the_reproduction_section(self):
        for code, path in GUIDES.items():
            text = read(path)
            notes = section(text, "tools.recheck")
            example, = [line for line in notes.splitlines() if "Qwen3-1.7B" in line]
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
