"""Build the complete bilingual research download from the verified 0.3.0 binaries."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from experiments import criteria
from experiments.agreement import page as agreement_page, verify as agreement_checks
from experiments.cells import verify as cell_checks
from experiments.districts import page as districts, verify as district_checks
from experiments.filters import page as filters, verify as filter_checks
from experiments.omission import verify as omission_checks
from experiments.names import page as names, verify as names_checks
from experiments.order import verify as order_checks
from experiments.placement import page as beroun, verify as placement_checks
from experiments.signal48 import page as signal, verify as signal_checks
from veritas.cli import _new_output
from veritas.protocol import Requests, digest, read_file
from . import collection, collection_guides, collection_links, collection_verify, research_page, review_run
from .audit_citations import require
from .key_review import questions
from .key_sheet import render as render_review
from .package_release import git, write_zip
from .world import package as language_kit

NAME = "Veritas-1.9.0-research"
ROOT = Path(__file__).resolve().parents[1]
GUIDES = ("batch-responses", "fresh-study", "agreement", "omission", "filters", "key-review", "queue", "value-probe", "paired-review",
          "overlap", "lab", "returns", "compatibility", "review")
ORIGINALS = ("https://developers.openai.com/api/docs/guides/batch",
             "https://developers.openai.com/api/docs/guides/text",
             "https://developers.openai.com/api/reference/resources/responses/methods/retrieve")
EVIDENCE = ("evidence/districts/review.html", "evidence/signal48/review.html",
            "evidence/beroun/models/review.html", "evidence/placement/models/review.html",
            "evidence/filters/models/review.html", "evidence/order/models/review.html",
            "evidence/names/models/review.html")
TASK_ROOT = "explore/reader-tasks/"
LANGUAGES = (("en", ""), ("cs", ".cs"))
DEMOS = ("Districts-576", "Signal-48", "Agreement", "Filters", "Beroun", "Names")
NAMES = "CREDIT-NAMES.txt"
BEROUN = "CREDIT-BEROUN.txt"
MUNICIPALITIES = "CREDIT-MUNICIPALITIES.txt"
CREDIT = "https://creativecommons.org/licenses/by/4.0/"
INTRO = """Veritas Table Bench 1.9.0   /   Offline collection
Open index.html → Which rows prove the answer?
Otevři index.cs.html → Které řádky dokazují odpověď?
22 examples / 22 ukázek · developer/docs/evidence.md · developer/docs/evidence.cs.md

Česky
Rozbal celou složku a otevři index.cs.html.
Pro cvičení a vlastní tabulku ve 14 jazycích otevři languages/Veritas-Languages.html.
V části Test AI zvol Porovnat pokyny A/B nebo otevři záznamy Anchor-72 II.
Rozbal Výsledky podle skupiny. Postup je v guides/review.cs.html.
Místní běh přes Ollamu nebo LM Studio popisuje languages/README.cs.md.
Přes Test AI otevři Relay-48 a porovnej pět modelů na stejných otázkách.
Zvol „Přehrát chybu AI“ nebo otevři návod v languages/index.cs.html.
Bez instalace si vyzkoušej tři otázky v explore/FirstSteps.cs.html.
Pro vlastní tabulku otevři explore/START.html a zvol Vlastní CSV.
Návod ke kontrole balíčku a podporovaných verzí je v guides/compatibility.cs.html.
Chceš porovnat dva postupy na stejné tabulce? Použij Python 3.10 nebo novější.
V této složce spusť python -IBS Lab.py practice --out trial --lang cs
a otevři trial/result/index.cs.html. Další kroky jsou v guides/lab.cs.html.
Při přebírání odpovědí ověř jejich otisky podle guides/returns.cs.html.
V ukázce se Sokolovem změň rok nebo odeber větu o Chebu.
V ukázce s Benešovem prohoď pořadí názvu a kódu. Pak vyzkoušej chybějící řádek.
Překryv vstupů před měřením zkontroluješ podle guides/overlap.cs.html.
Změny v českých a anglických odpovědích najdeš v explore/Pairs.cs.html.
Vlastní CSV a změny hodnot vyzkoušíš podle guides/value-probe.cs.html.
Odpovědi bez klíče prověříš podle guides/queue.cs.html.
Příkazy z návodů spouštěj ze složky developer, pokud není uvedeno jinak.

English
Extract the entire folder and open index.html.
For practice and custom tables in 14 languages open languages/Veritas-Languages.html.
In Test AI choose Compare prompts A/B or replay Anchor-72 II.
Expand Results by group. See guides/review.html for the full walkthrough.
For Ollama or LM Studio, see languages/README.md.
In Test AI, open Relay-48 to compare five recorded models on identical questions.
Choose “Replay the AI error” or read the guide in languages/index.html.
Try three questions without installing anything in explore/FirstSteps.html.
To use your own table, open explore/START.html and choose Build from CSV.
See guides/compatibility.html for release checks and supported versions.
To compare two approaches on the same table, use Python 3.10 or later.
In this folder run python -IBS Lab.py practice --out trial --lang en
and open trial/result/index.html. Follow guides/lab.html to continue.
When you receive replies, verify the digests using guides/returns.html.
In the Sokolov example, switch years or remove the instruction about Cheb.
In the Benešov example, swap the name and code. Then try the missing row.
Check for overlapping inputs before collection in guides/overlap.html.
Compare changes on paired answers in explore/Pairs.html.
For a controlled exercise on your own CSV, open guides/value-probe.html.
To review replies without the key, open guides/queue.html.
Run the commands in the guides from developer unless otherwise indicated.

Nabídka funguje bez skriptů. Interaktivní části vyžadují JavaScript.
The start page works without scripts. Interactive reports need JavaScript.

explore/Agreement.html    Shared errors / Společné chyby obou čtenářů
explore/Filters.html     Word order and missing rows / Pořadí slov a chybějící řádky
explore/Beroun.html      Same score, different errors / Stejné skóre, jiné chyby
explore/Names.html       Five places called Olešná / Pět obcí jménem Olešná
explore/Review.html      Practice review, no key / Cvičné posouzení bez řešení
explore/reader-tasks/    Twelve tasks without answer keys / Dvanáct zadání bez řešení
evidence/                Recomputed reports / Znovu vyhodnocené studie
guides/                  Bilingual guides / České a anglické návody
developer/               Complete source checkout / Úplné zdrojové soubory
reader-demo/             Practice assignment / Cvičné zadání
share/                   Operator tools and wheel / Kód pro obsluhu a wheel
audit/                   Citation checks and original ZIP / Kontrola citací a původní ZIP
audit/criteria/SUMMARY.md  Three checks on eight pairs / Tři kontroly osmi dvojic
developer/docs/criteria.cs.md  České vysvětlení a graf
developer/docs/criteria.md     English explanation and chart

ČSÚ · CC BY 4.0
Districts-576    explore/reader-tasks/CREDIT.txt
Filters-756 and Order-1512    explore/reader-tasks/CREDIT-MUNICIPALITIES.txt
Beroun-576 and Placement-768  explore/reader-tasks/CREDIT-BEROUN.txt
Names-240        explore/reader-tasks/CREDIT-NAMES.txt
Territories-80   audit/DATA.txt

Celý balíček obsahuje řešení. Modelu předej pouze přesný text jednotlivých zadání.
K vybranému ZIPu přilož příslušný zdroj dat jako samostatný soubor.
The complete collection contains solutions. Send only the individual prompts to a model.
Keep the corresponding credit file beside the reader ZIP when sharing it.

V důvěryhodné kopii ověř soubory z hlavní složky pomocí Pythonu 3.10 nebo novějšího.
From the root of a trusted copy, check the files using Python 3.10 or later.

python -IBS verify.py

Úplný přepočet studií a ukázek z původních odpovědí
Rebuild the studies and demos from the original replies

cd developer
python -BS -m tools.recheck --collection

Places-72 · Přepočet bez spuštění modelů / Recheck without running models
python -BS -m experiments.places.replay
experiments/places/RESULTS.cs.md · experiments/places/RESULTS.md

Anchor-72 II · Přepočet bez spuštění modelů / Recheck without running models
python -BS -m experiments.anchor.verify
experiments/anchor/RESULTS.cs.md · experiments/anchor/RESULTS.md

Relay-48 · Přepočet bez spuštění modelů / Recheck without running models
python -BS -m experiments.relay.verify
experiments/relay/RESULTS.cs.md · experiments/relay/RESULTS.md
"""


def guide_links():
    links = {name: name for name in ORIGINALS}
    links["../examples/value-exercise.csv"] = "../developer/examples/value-exercise.csv"
    links["../examples/review/places.csv"] = "../developer/examples/review/places.csv"
    for fragment in ("", "#česky"):
        links["../experiments/places/PROTOCOL.md" + fragment] = "../developer/experiments/places/PROTOCOL.md"
    for lang, suffix in LANGUAGES:
        case = collection_links.REVIEW_EXAMPLE + lang
        links["https://tomasek98765-sys.github.io/veritas-table-bench/" + case] = (
            "../languages/Veritas-Languages.html" + case)
        for topic in ("prompt-trials", "ci", "evidence"):
            links[f"{topic}{suffix}.md"] = f"../developer/docs/{topic}{suffix}.md"
        links[f"../experiments/places/RESULTS{suffix}.md"] = f"../developer/experiments/places/RESULTS{suffix}.md"
        links[f"../experiments/anchor/RESULTS{suffix}.md"] = f"../developer/experiments/anchor/RESULTS{suffix}.md"
    links["../examples/study/system.template.json"] = "../developer/examples/study/system.template.json"
    for topic in ("#check-the-cited-rows", "#recompute-a-contribution"):
        links["submissions.md" + topic] = "../developer/docs/submissions.md"
    for _, suffix in LANGUAGES:
        links[f"../experiments/values/README{suffix}.md"] = f"../explore/Values-96{suffix}.html"
        for guide in GUIDES:
            links[f"{guide}{suffix}.md"] = f"{guide}{suffix}.html"
        for folder, name in (("districts", "Districts-576"), ("signal48", "Signal-48")):
            links[f"../experiments/{folder}/README{suffix}.md"] = f"../explore/{name}{suffix}.html"
    return links


def task_index(files, temp):
    """Read each three-member reader ZIP through the same validator used by operators."""
    temp.mkdir()
    lines = ["Task / Sada   Questions / Otázky   SHA-256 of requests.jsonl", ""]
    for name, _, _ in research_page.TASKS:
        path = temp / (name + ".zip")
        path.write_bytes(files[TASK_ROOT + path.name])
        packet = Requests.load(path)
        count = len(packet.records)
        require(name.lower() == review_run.REGISTERED_REQUESTS.get(packet.sha256)
                and count == int(name.split("-")[-1]), "unregistered or incomplete task " + name)
        lines.append(f"{name:18s} {count:5d}   {packet.sha256}")
    require(files[TASK_ROOT + "CREDIT.txt"] == files["developer/experiments/districts/CREDIT.txt"],
            "missing or altered district attribution")
    require(files[TASK_ROOT + MUNICIPALITIES] == files["developer/experiments/filters/CREDIT.txt"]
            == files["developer/experiments/filters/frozen/CREDIT.txt"]
            == files["developer/experiments/order/frozen/CREDIT.txt"], "altered municipality attribution")
    require(files[TASK_ROOT + BEROUN] == files["developer/experiments/cells/CREDIT.txt"]
            == files["developer/experiments/cells/frozen/CREDIT.txt"]
            == files["developer/experiments/placement/frozen/CREDIT.txt"], "altered Beroun attribution")
    require(files[TASK_ROOT + NAMES] == files["developer/experiments/names/CREDIT.txt"]
            == files["developer/experiments/names/frozen/CREDIT.txt"], "altered Names attribution")
    lines += ["", "Keep CREDIT.txt with Districts-576.zip / K Districts-576.zip přilož CREDIT.txt",
              "Filters-756.zip + Order-1512.zip · include / přilož " + MUNICIPALITIES,
              "Beroun-576.zip + Placement-768.zip · include / přilož " + BEROUN,
              "Names-240.zip · include / přilož " + NAMES,
              "Territories-80.zip · include / přilož audit/DATA.txt",
              "These hashes cover requests.jsonl in each ZIP. The study inputs overlap.",
              "Součty platí pro zadání uvnitř ZIPů. Sady se překrývají.", ""]
    return "\n".join(lines).encode()


def reproduce(tmp, source, *, inference=False):
    """Rebuild all nine evidence folders and twelve demos from a trusted checkout."""
    files = {}
    for folder, module in (("districts", district_checks), ("signal48", signal_checks),
                           ("omission", omission_checks), ("filters", filter_checks), ("order", order_checks),
                           ("beroun", cell_checks), ("placement", placement_checks), ("names", names_checks)):
        result = tmp / folder
        module.verify(result, inference=inference)
        collection.put(files, "evidence/" + folder, {p.relative_to(result).as_posix(): read_file(p)
                                                    for p in result.rglob("*") if p.is_file()})
    paired = tmp / "agreement"
    agreement_checks.verify(paired)
    collection.put(files, "evidence/agreement", {p.relative_to(paired).as_posix(): read_file(p)
                                                 for p in paired.rglob("*") if p.is_file()})
    data = districts.dataset()
    filtering = filters.dataset()
    population = beroun.dataset()
    municipalities = names.dataset()
    for lang, suffix in LANGUAGES:
        files[f"explore/Districts-576{suffix}.html"] = districts.render(lang, data=data)
        files[f"explore/Signal-48{suffix}.html"] = signal.render(lang)
        files[f"explore/Agreement{suffix}.html"] = agreement_page.render(paired, lang)
        files[f"explore/Filters{suffix}.html"] = filters.render(lang, data=filtering)
        files[f"explore/Beroun{suffix}.html"] = beroun.render(lang, data=population)
        files[f"explore/Names{suffix}.html"] = names.render(lang, data=municipalities)
    for name in DEMOS:
        require(files[f"explore/{name}.html"] == source[f"docs/demo/{name}.html"], f"stale source demo for {name}")
    return files, data


def add_studies(files, source, tmp):
    from . import values_release
    studies, data = reproduce(tmp, source)
    values_release.append(files, tmp)
    from . import compare_pairs
    paired_dir = tmp / "district-pairs"
    change = compare_pairs.output(paired_dir, example=True)
    require((change["gained_both"], change["lost_both"], change["swapped_single"]) == (45, 9, 2)
            and change["changes"]["new_unsupported"] == 42, "different paired results")
    collection.put(files, "pairs", {n: read_file(paired_dir / n) for n in ("paired.json", "CREDIT.txt")})
    collection.put(files, "explore", {n: read_file(paired_dir / n) for n in ("Pairs.html", "Pairs.cs.html")})
    require(not studies.keys() & files.keys(), "study conflicts with existing collection file")
    files.update(studies)
    # This separate retrospective audit must not change the original study results.
    paired = tmp / "criteria"
    criteria.verify(paired)
    collection.put(files, "audit/criteria", {p.relative_to(paired).as_posix(): read_file(p)
                                              for p in paired.rglob("*") if p.is_file()})
    stats = json.loads(files["evidence/signal48/recount.json"])
    from . import first_steps
    tutorial = first_steps.build()
    for lang, suffix in LANGUAGES:
        intro = f"FirstSteps{suffix}.html"
        page = first_steps.render(lang, tutorial)
        require(page == source["docs/demo/" + intro], "different tutorial " + intro)
        files["explore/" + intro] = page
        home, alt = "index" + suffix + ".html", "classifiers" + suffix + ".html"
        previous = files[home]
        switch = "index.cs.html" if lang == "en" else "index.html"
        target = switch.replace("index", "classifiers")
        old = f'href="{switch}" lang='.encode()
        require(previous.count(old) == 1, "missing original language switch")
        files[alt] = previous.replace(old, f'href="{target}" lang='.encode())
        order = json.loads(files["evidence/order/results.json"])
        placement = json.loads(files["evidence/placement/results.json"])
        study = json.loads(files["evidence/names/results.json"])
        files[home] = research_page.render(lang, data, stats, collection.WHEEL, order, placement, study)
        for guide in GUIDES:
            raw = source[f"docs/{guide}{suffix}.md"]
            files[f"guides/{guide}{suffix}.html"] = collection_guides.render(guide, lang, raw, links=guide_links())
    for label, _, _ in research_page.TASKS:
        if label.lower() in review_run.COMPANIONS:
            directory, path, _ = review_run.COMPANIONS[label.lower()]
            files[TASK_ROOT + label + ".zip"] = source[f"experiments/{directory}/frozen/{path}"]
    files[TASK_ROOT + "CREDIT.txt"] = source["experiments/districts/frozen/CREDIT.txt"]
    files[TASK_ROOT + MUNICIPALITIES] = source["experiments/filters/frozen/CREDIT.txt"]
    files[TASK_ROOT + BEROUN] = source["experiments/cells/frozen/CREDIT.txt"]
    files[TASK_ROOT + NAMES] = source["experiments/names/frozen/CREDIT.txt"]
    files[TASK_ROOT + "REQUESTS.txt"] = task_index(files, tmp / "readers")
    from . import overlap_app, packet_catalog, packet_rehearsal
    measures = packet_catalog.generate(tmp / "readers")
    exercise = tmp / "overlap-exercise"
    exercise.mkdir()
    packet_rehearsal.practice(exercise)
    measures["exercise.json"] = read_file(exercise / "exercise.json")
    measures[overlap_app.PROGRAM] = overlap_app.build()
    collection.put(files, "overlap", measures)
    practice = questions(Requests.load(tmp / "readers" / "Signal-48.zip"))
    for lang, suffix in LANGUAGES:
        files[f"explore/Review{suffix}.html"] = render_review(practice, lang, practice=True)


def navigation(files):
    references = {}
    for lang, suffix in LANGUAGES:
        references[f"guides/batch-responses{suffix}.html"] = ORIGINALS
        references[f"explore/Names{suffix}.html"] = (
            CREDIT, *(f"{names.SOURCE}#page={i}" for i in (3, 20, 26, 71, 75)))
        references[f"explore/Districts-576{suffix}.html"] = (CREDIT,)
        references[f"explore/Beroun{suffix}.html"] = (
            CREDIT,
            "https://csu.gov.cz/docs/107508/3e00574b-cd53-1cad-359c-b74df951754d/1300722403.pdf?version=1.0#page=3",
            "https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0#page=3")
        page = collection_links.Navigation(files[f"index{suffix}.html"])
        accessible = {link for link, _ in page.links}
        for path in (f"explore/START.html#csv-{lang}", f"explore/START.html#saved-{lang}",
                     f"languages/index{suffix}.html", "languages/Veritas-Languages.html",
                     f"languages/Veritas-Languages.html?evidence=p01#{lang}",
                     f"languages/Veritas-Languages.html?evidence=p02&view=compare#{lang}",
                     f"languages/Veritas-Languages.html?guide=trial#{lang}",
                     f"languages/Veritas-Languages.html?guide=anchor&set={lang}#{lang}",
                     f"languages/Veritas-Languages.html?guide=places&set={lang}#{lang}",
                     *(f"languages/Veritas-Languages.html#{c}" for c in language_kit.CATALOG),
                     f"explore/FirstSteps{suffix}.html", f"guides/returns{suffix}.html",
                     f"guides/compatibility{suffix}.html", f"guides/review{suffix}.html", "share/Veritas-Return.pyz",
                     f"explore/Districts-576{suffix}.html", f"explore/Signal-48{suffix}.html",
                     f"explore/Agreement{suffix}.html", f"guides/agreement{suffix}.html", f"guides/omission{suffix}.html",
                     f"explore/Filters{suffix}.html", f"guides/filters{suffix}.html", TASK_ROOT + MUNICIPALITIES,
                     f"explore/Beroun{suffix}.html", TASK_ROOT + BEROUN,
                     f"explore/Names{suffix}.html", TASK_ROOT + NAMES,
                     f"explore/Review{suffix}.html", f"guides/key-review{suffix}.html", f"guides/queue{suffix}.html",
                     f"guides/value-probe{suffix}.html", f"explore/Practice{suffix}.html",
                     f"explore/Values-96{suffix}.html", f"explore/Pairs{suffix}.html",
                     f"guides/paired-review{suffix}.html", f"guides/overlap{suffix}.html", f"guides/lab{suffix}.html",
                     "overlap/Veritas-Overlap.pyz", "overlap/comparisons.tsv", "overlap/catalog.json",
                     f"classifiers{suffix}.html", *EVIDENCE, TASK_ROOT + "CREDIT.txt", TASK_ROOT + "REQUESTS.txt",
                     *(TASK_ROOT + item[0] + ".zip" for item in research_page.TASKS)):
            require(path in accessible, f"missing {lang} entry for {path}")
        for prefix in ("classifiers", "explore/Review", "explore/Pairs", "explore/FirstSteps", *("explore/" + name for name in DEMOS)):
            item = collection_links.Navigation(files[prefix + suffix + ".html"])
            require(item.lang == lang, "incorrect entry language for " + prefix)
    extra = ("classifiers.html", "classifiers.cs.html", *EVIDENCE,
             "languages/index.html", "languages/index.cs.html",
             "languages/REVIEW.html", "languages/Veritas-Languages.html")
    checked = collection_links.check(files, more_guides=GUIDES, extra_pages=extra, citations=references)
    require(checked[0] == 80 and checked[3] == 11, "missing pages or embedded task ZIPs")
    return checked


def assemble(release, commit, source, tmp):
    files = collection.assemble(release, commit, source, tmp)
    require(collection_links.check(files)[0] == 17, "incomplete original collection")
    files.pop("SHA256SUMS")
    add_studies(files, source, tmp)
    kit = language_kit.files()
    require(kit[language_kit.PAGE] == source[language_kit.PAGE], "different multilingual app")
    kit["SHA256SUMS"] = language_kit.manifest(kit)
    collection.put(files, "languages", kit)
    files["OPEN-ME.txt"] = INTRO.encode()
    # Use the current starter page for the localized CSV and restore links.
    # The original 0.3.0 page is retained in the complete historical ZIP.
    files["explore/START.html"] = source["START.html"]
    files["Lab.py"] = source["tools/lab_entry.py"]
    from . import return_app
    files["share/" + return_app.PROGRAM] = return_app.build()
    files["share/SHA256SUMS"] = collection.manifest({
        name.removeprefix("share/"): content for name, content in files.items()
        if name.startswith("share/") and name != "share/SHA256SUMS"
    })
    files["BUILD.txt"] = (
        f"Veritas Table Bench 1.9.0 · source {commit}\n"
        "Study plan hashes / Kontrolní součty plánů měření\n"
        + "".join(f"{folder:17} {digest(source[f'experiments/{folder}/frozen/plan.json'])}\n"
                  for folder in ("districts", "signal48", "filters", "order", "placement"))
        + f"beroun            {digest(source['experiments/cells/frozen/registration/plan.json'])}\n"
        + f"names             {digest(source['experiments/names/frozen/registration/plan.json'])}\n"
        + f"Names results    {names_checks.RESULT}\n"
        + f"Beroun results   {cell_checks.RESULT}\n"
        + f"Placement results {placement_checks.RESULT}\n"
        + f"Filters results  {filter_checks.RESULT}\n"
        + f"Order results    {order_checks.RESULT}\n"
        + f"Paired screens   {agreement_checks.PINS}\n"
        + f"Paired results   {agreement_checks.REPORTS}\n"
        + f"Omission results {omission_checks.RESULTS}\n"
        + f"Citation checks  {criteria.MANIFEST}\n"
        + "\nThe research supplement adds studies, guides and tools. The original binary files below are unchanged.\n"
          "Doplněk přidává studie, návody a nástroje. Původní balíčky uvedené níže zůstávají beze změny.\n\n"
    ).encode() + files["BUILD.txt"]
    files["SHA256SUMS"] = collection.manifest(files)
    return files


def verify_archive(path, files, parent):
    with ZipFile(path) as archive:
        require(len(archive.infolist()) == len(files), "unexpected ZIP inventory")
        for name, content in files.items():
            require(archive.read(path.stem + "/" + name) == content, "incorrect ZIP member " + name)
        # Extract only the local ZIP built above, after every path and byte was checked.
        archive.extractall(parent)
    count = collection_verify.verify(parent / path.stem, digest(files["SHA256SUMS"]))
    require(count + 1 == len(files), "manifest omits delivered files")
    return count


def build(release, out):
    commit, source = collection.source_snapshot()
    with _new_output(out) as staging, TemporaryDirectory() as temp:
        tmp = Path(temp)
        files = assemble(release, commit, source, tmp)
        pages, links, anchors, embedded = navigation(files)
        print(f"Checked {pages} pages, {links} local links, {anchors} fragments and {embedded} embedded downloads.")
        require(collection.source_snapshot() == (commit, source), "source changed during the build")
        path = staging / (NAME + ".zip")
        write_zip(path, files)
        count = verify_archive(path, files, tmp / "inspection")
        print(count, "verified files and SHA256SUMS")
        print("Manifest SHA-256", digest(files["SHA256SUMS"]))
        print("ZIP SHA-256", digest(path.read_bytes()))
        (staging / (NAME + "-SHA256SUMS.txt")).write_bytes(collection.manifest({path.name: path.read_bytes()}))
        print("Build commit", commit)
        print("Source tree", git("rev-parse", "HEAD^{tree}").decode().strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="directory with the original 0.3.0 ZIP and wheel")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.release, args.out)
