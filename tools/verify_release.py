"""Check local Veritas release files without opening HTML, importing a wheel or extracting ZIPs."""

from __future__ import annotations

import argparse
import base64
import csv
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import zlib
from zipfile import BadZipFile, ZipFile

EDIT_PINS = {
    "cases.jsonl": "3499dc2acbf9e602617dc66f0cce9d32cbbb2aad1a494770dded1c544b46c6a0",
    "summary.json": "f6f08631860a74e9174f233d07955cbe95482252c03bc0b8ccc90fdf98cf56e7",
    "probes.jsonl": "cb9fe801c72f4b0925524134d5397a0313ca25e259b05938cff00faca84e9782",
    "prefix.jsonl": "ae8056fd44921af79f2521d64497d942a455542810a8230af5a3f29538d87f20",
}
PACKETS = {
    "Public-500": "ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5",
    "Depots-864": "4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586",
    "Wordings-5184": "0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552",
    "Tables-576": "31c49503dc2bee3b5f9e4d6b2a29280319cf02599fdd5364d6aeb4d39748822f",
    "Territories-80": "025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4",
}
PILOT_TASK = "377b19864e581dd15c494f8391bc9e943f0109bd33da303c8e3ae1cfa60415ef"
COLLECTIONS = ("0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0", "0.9.0", "1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0")
VERSION = r"\d+\.\d+\.\d+(?:\.dev\d+|rc\d+)?"
MAX_BYTES = 64 * 1024 * 1024
LANGUAGE_PAGE = "Veritas-Languages.html"
# The minimal download must contain only this reviewed offline HTML file.
LANGUAGE_DIGESTS = {
    "1.1.0": "031a44b29fd08c273f3781726806784331bb87fdaef70517ef98f234b017d8dc",
    "1.2.0": "8438fc3e5bba4968e20b7ba9840719d4a0494a308f5d6e8e27a9bc080fa17f80",
    "1.3.0": "301bc76c32e95dbe9f6a87f976946fd13c87d644c3e86fad357a2a638ca512b4",
    "1.4.0": "4ee7fdf382d7ba1f1ee4d76e4f10329b66d9bcae826395e8f63206d2d0b105f8",
    "1.5.0": "1b0708acb28770b7577d87065d99c737b0e1879129da5eaf486b6a9322d7bc78",
    "1.6.0": "add37108bc7f70f0afb0b75dee8c1f6bf59480abfa744358d4ef3c8ba8eb391e",
    "1.7.0": "a92588152417c5f07719c22984b03a90a968461671baf055ad92bb9ea9e38dd7",
    "1.8.0": "19ff56984a78479278a2c19e1c4cd9911549419a452107dd5abc82a8de3e2df9",
    "1.9.0": "05e607f37e04c13d830935e20127eccf688e2da8563ce64877633b87d1bbd7be",
    "1.7.0rc1": "e008ef4aa775fa4d9cf2d6f92f750c98aae1a6b24dfa12d6178635492ad5746e",
}
LANGUAGE_CODES = "cs de en es fr pt ru zh ja hi bn id ar ur".split()
TASK_SHA256 = "08832313221f49e944129c981aadc9008a1dd7c792def6c1614e9ec76f0d9afe"
STARTER_ONLY = {"0.3.0.dev10", "0.3.0.dev11", "0.3.0.dev12"}
NO_PORTABLE_PAGE = STARTER_ONLY | {"0.3.0.dev13"}


def task_names(version: str) -> set[str]:
    if version in STARTER_ONLY:
        return set()
    if version in ("0.3.0.dev13", "0.3.0.dev14"):
        return {"Public-500", "Depots-864"}
    if re.fullmatch(r"0\.3\.0(?:\.dev1[5-7]|rc[1-4])", version):
        return set(PACKETS) - {"Tables-576", "Territories-80"}
    if version == "0.3.0rc5":
        return set(PACKETS) - {"Territories-80"}
    return set(PACKETS)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path: Path, limit=MAX_BYTES) -> bytes:
    require(not path.is_symlink() and path.is_file(), f"expected a regular file: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, f"unexpected file size: {path.name}")
    return data


def contents(blob: bytes, prefix="", *, limit=MAX_BYTES) -> dict[str, bytes]:
    """Validate CRCs and keep bounded, uniquely named files in memory."""
    result = {}
    with ZipFile(BytesIO(blob)) as z:
        entries = z.infolist()
        require(len(entries) <= 4096 and sum(e.file_size for e in entries) <= limit,
                "unexpected archive size")
        aliases = set()
        for item in entries:
            name = item.filename.removeprefix(prefix)
            require(item.filename.startswith(prefix) and name.casefold() not in aliases and "\\" not in name
                    and ":" not in name and item.orig_filename == item.filename
                    and (item.external_attr >> 16) & 0o170000 in (0, 0o100000)
                    and not {".", "..", ""}.intersection(name.split("/")),
                    "unexpected or repeated archive path")
            aliases.add(name.casefold())
            result[name] = z.read(item)
    return result


class IndexLinks(HTMLParser):
    """Check both menus without following any link or opening a browser."""

    def __init__(self):
        super().__init__()
        self.language = None
        self.links = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        require(tag not in {"base", "script"}, "unexpected index.html content")
        if tag == "article":
            lang = values.get("lang")
            require(self.language is None and lang in {"en", "cs"} and values.get("id") == lang
                    and lang not in self.links, "invalid index.html language")
            self.language = lang
            self.links[lang] = {}
        elif tag == "a":
            href = values.get("href")
            require(self.language and href and len(values) == len(attrs)
                    and href not in self.links[self.language], "invalid or repeated index.html link")
            self.links[self.language][href] = values.get("download", False)

    def handle_endtag(self, tag):
        if tag == "article":
            self.language = None


def check_index(data: bytes, pages: set[str], tasks: set[str]) -> None:
    parser = IndexLinks()
    parser.feed(data.decode("utf-8"))
    parser.close()
    expected = {name: False for name in pages | {"#cs", "#en"}}
    expected.update({f"reader-tasks/{name}.zip": f"{name}.zip" for name in tasks})
    require(parser.language is None and parser.links == {"en": expected, "cs": expected},
            "index.html must link each report and reader task in both languages")


class Downloads(HTMLParser):
    def __init__(self):
        super().__init__()
        self.packets = {}

    def handle_starttag(self, tag, attrs):
        if tag != "a" or "download" not in dict(attrs):
            return
        link = dict(attrs)
        name = link["download"]
        data = link.get("href") or ""
        label = "data:application/zip;base64,"
        require(name not in self.packets and data.startswith(label), "invalid embedded download")
        self.packets[name] = base64.b64decode(data[len(label):], validate=True)


def check_packets(version: str, html: bytes | None, source: dict[str, bytes] | None) -> None:
    tasks = task_names(version)
    expected = {f"{key}.zip" for key in tasks}
    packets = {}
    if source is not None:
        packets = {n.removeprefix("reader-tasks/"): b for n, b in source.items() if n.startswith("reader-tasks/")}
        require(set(packets) == expected, f"unexpected reader tasks for {version}")
    if html is not None:
        links = Downloads()
        links.feed(html.decode("utf-8"))
        links.close()
        require(set(links.packets) == expected, f"unexpected embedded downloads for {version}")
        require(source is None or links.packets == packets, "embedded and packaged tasks differ")
        packets = links.packets
    for task in sorted(tasks):
        fingerprint = PACKETS[task]
        name = task + ".zip"
        pilot = task == "Territories-80"
        files = contents(packets[name], "Reader/" if pilot else task + "/")
        require(set(files) == {"TASK.txt", "packet.json", "requests.jsonl"}, f"{name} has unexpected files")
        requests = files["requests.jsonl"]
        count = int(task.split("-")[1])
        require(sha256(requests).hexdigest() == fingerprint and requests.count(b"\n") == count,
                f"{name} differs from the published requests")
        meta = {"count": count, "protocol": "veritas-single-turn-v1", "requests_sha256": fingerprint}
        require(files["packet.json"] == json.dumps(meta, sort_keys=True, separators=(",", ":")).encode() + b"\n",
                f"invalid {name} metadata")
        instructions = PILOT_TASK if pilot else TASK_SHA256
        require(sha256(files["TASK.txt"]).hexdigest() == instructions, f"unexpected instructions in {name}")


def check_wheel(blob: bytes, version: str, source: dict[str, bytes] | None) -> None:
    files = contents(blob)
    info = f"veritas_table_bench-{version}.dist-info/"
    record = info + "RECORD"
    require(record in files and "veritas/__init__.py" in files, "wheel is missing its package or RECORD")
    require(f'__version__ = "{version}"'.encode() in files["veritas/__init__.py"].splitlines()
            and f"Version: {version}".encode() in files.get(info + "METADATA", b"").splitlines(),
            "wheel has a different version")
    actual = sorted(csv.reader(StringIO(files[record].decode("utf-8"), newline="")))
    expected = [[record, "", ""]]
    for name, data in files.items():
        require(name.startswith(("veritas/", info)), "unexpected file in wheel")
        if name != record:
            checksum = base64.urlsafe_b64encode(sha256(data).digest()).decode().rstrip("=")
            expected.append([name, "sha256=" + checksum, str(len(data))])
    require(actual == sorted(expected), "wheel RECORD, file sizes or hashes differ")
    if source is not None:
        modules = {name: body for name, body in source.items() if name.startswith("veritas/")}
        if b'"veritas._depots"' in source.get("pyproject.toml", b""):
            questions = "examples/study/evidence/queries.csv"
            require(questions in source, "missing Depots questions in source ZIP")
            modules["veritas/_depots/queries.csv"] = source[questions]
        if b'"veritas._tables"' in source.get("pyproject.toml", b""):
            for part in ("tables.csv", "questions.csv"):
                table_file = "examples/study/tables/evidence/" + part
                require(table_file in source, "missing Tables-576 evidence in source ZIP")
                modules["veritas/_tables/" + part] = source[table_file]
        for name, body in source.items():
            if name.startswith(("benchmark/", "challenge/", "reference/", "stress/")) and name != "challenge/SHA256SUMS":
                modules["veritas/_suites/" + name] = body
        require(modules == {n: b for n, b in files.items() if n.startswith("veritas/")},
                "wheel code or datasets differ from the source ZIP")


def inventory(files):
    return "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())).encode()


def check_queue(files, source):
    """Compare the executable module set with the supplied source without importing it."""
    program = files.get("review/Veritas-Queue.pyz")
    require(program and files.get("review/exclusions.json") == source.get("veritas/review/excluded_rows.json")
            and files.get("review/exclusions.json"), "missing review app or different exclusion profile")
    archive = contents(program, limit=1024 * 1024)
    core = "__init__ data scoring batches ingest datasets baselines prompts packets protocol study_files submission report cli study_zip"
    review = "__init__ visible_rules excluded_phrases excluded_rows queue_rules review_queue"
    modules = {"LICENSE"} | {folder + "/" + key + ".py" for folder, items in
                              (("veritas", core), ("veritas/review", review)) for key in items.split()}
    require(set(archive) == modules | {"__main__.py", "veritas/territories.py"}
            and all(archive[p] == source.get(p) for p in modules), "unexpected review application content")
    require(archive["__main__.py"] == b"from veritas.review.review_queue import main\nraise SystemExit(main())\n"
            and sha256(archive["veritas/territories.py"]).hexdigest() ==
            "4d16834dbdfe39d43ad000af9dbba9151d6690b23bcdd429e2e84218297d4471", "invalid review launcher or notice")
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        guide = f"guides/queue{suffix}.html"
        require(f'href="{guide}"'.encode() in files.get("index" + suffix + ".html", b"")
                and f'<html lang="{lang}"'.encode() in files.get(guide, b""), "missing queue guide")
    reports = ("queue.json", "decisions.jsonl", "findings.tsv", "review.tsv", "README.md")
    require(files.get("review/audit.json") and files.get("review/plan.json") and files.get("review/positions.jsonl")
            and all(files.get(f"review/{reader}/{mode}/{f}") for reader in ("window", "gru")
                    for mode in ("whole", "profile") for f in reports), "incomplete review exercise")


def check_values(files, source):
    """Check all four self-contained examples, including the distinction between rules and model replies."""
    demo = {"explore/" + name + suffix + ".html" for name in ("Values-96","Practice") for suffix in ("",".cs")}
    subset = {p:b for p,b in files.items() if p in demo or p.startswith("values/")}
    require(sha256(inventory(subset)).hexdigest() == "ff6865d7d0069e849bb404abfada52fd5216997bb3ec6cd4e08278440074b4a7",
            "different value exercise, first-return example or observed counts")
    for path, pin in (("examples/value-exercise.csv","a1a4ddaee15b5b61fbe79a3c64634157039f9be5459c0e8c37e61c65236dc02d"),
                      ("experiments/values/first.json","0b7cb9fc9a2ef0e09525152786c4ef8b00b011cb674e26b90be0f32a3fec1393"),
                      ("experiments/values/frozen/value-plan.json","3ce7ee48d3fa6c56ce641623e9087cb2d7128554131be2d1c5c08d39f7a60129")):
        require(sha256(source.get(path,b"")).hexdigest() == pin, "different value exercise source " + path)
    expected = json.loads(source["experiments/values/first.json"])
    archive = "experiments/values/original/"
    actual = {k.removeprefix(archive):sha256(v).hexdigest() for k,v in source.items() if k.startswith(archive)}
    require(actual == expected, "different original value submissions")
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        home = files.get("index" + suffix + ".html", b"")
        for stem in ("guides/value-probe","explore/Practice","explore/Values-96"):
            key = stem + suffix + ".html"
            require(f'<html lang="{lang}"'.encode() in files.get(key, b"")
                    and f'href="{key}"'.encode() in home, "missing exercise link or page")


def check_pairs(files, source):
    pages = {"explore/Pairs.html", "explore/Pairs.cs.html"}
    related = {p: raw for p, raw in files.items() if p in pages or p.startswith("pairs/")}
    require(sha256(inventory(related)).hexdigest() == "e267f9476f7ef826cfbbefbce86d6d481cc84b51174317a1226ec6cfaae40b28",
            "different bilingual comparison or supporting files")
    report = json.loads(files["pairs/paired.json"])
    for reader, sub in zip(report["readers"], ("window", "gru"), strict=True):
        prefix = f"experiments/districts/original/{sub}/"
        for key, name in (("run_sha256", "run.json"), ("responses_sha256", "responses.jsonl")):
            require(sha256(source.get(prefix+name, b"")).hexdigest() == reader[key],
                    "paired comparison differs from original run")
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        home = files.get("index" + suffix + ".html", b"")
        for stem in ("guides/paired-review", "explore/Pairs"):
            key = stem + suffix + ".html"
            require(f'<html lang="{lang}"'.encode() in files.get(key, b"")
                    and f'href="{key}"'.encode() in home, "missing paired review link or page")


def check_overlap(files, source):
    """Check the isolated executable and the reviewed counts without executing any package code."""
    name = "overlap/Veritas-Overlap.pyz"
    require(files.get(name), "missing packet overlap checker")
    program = contents(files[name], limit=1024 * 1024)
    core = "__init__ data scoring batches ingest datasets baselines prompts packets protocol study_files submission report cli study_zip"
    review = "__init__ packet_overlap packet_signatures"
    required = {"LICENSE"} | {folder + "/" + key + ".py" for folder, items in
                              (("veritas", core), ("veritas/review", review)) for key in items.split()}
    require(set(program) == required | {"__main__.py", "veritas/territories.py"}
            and all(program[k] == source.get(k) for k in required), "unexpected overlap program content")
    require(program["__main__.py"] == b"from veritas.review.packet_overlap import main\nraise SystemExit(main())\n"
            and sha256(program["veritas/territories.py"]).hexdigest() ==
            "4d16834dbdfe39d43ad000af9dbba9151d6690b23bcdd429e2e84218297d4471", "invalid overlap launcher or notice")
    for key, pin in (("catalog.json","b1cff4ece2a386acded0f2063622c1530e90e64dce28b665cd712d563f97040b"),
                     ("comparisons.tsv","a7de8a98f576358194e14f22bf54ee890a3c9a12f085159f7bd112f86a313563"),
                     ("exercise.json","7effb1c3cf5d6df4e0abcc2a3a8cf5e74373d3c98aae1d5f5a9daaa042ac719c")):
        require(sha256(files.get("overlap/" + key, b"")).hexdigest() == pin, "different packet comparison " + key)
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        home = files.get("index" + suffix + ".html", b"")
        guide = "guides/overlap" + suffix + ".html"
        require(f'<html lang="{lang}"'.encode() in files.get(guide,b"") and f'href="{guide}"'.encode() in home
                and f'href="{name}"'.encode() in home and b'href="overlap/comparisons.tsv"' in home,
                "missing links to overlap tool or results")


def check_lab(files, source):
    require(files.get("Lab.py") and files["Lab.py"] == source.get("tools/lab_entry.py"),
            "missing or different project launcher")
    for module in ("lab", "lab_project", "lab_result", "lab_page"):
        require(source.get("tools/" + module + ".py"), "missing project module " + module)
    for suffix in ("", ".cs"):
        guide = "guides/lab" + suffix + ".html"
        home = files.get("index" + suffix + ".html", b"")
        require(f'href="{guide}"'.encode() in home and b"Lab.py practice" in files.get(guide, b"")
                and b"Lab.py verify" in files[guide], "missing project guide")


def check_stable(files, source):
    """Check the isolated handoff tool and the exact offline teaching pages as data."""
    name = "share/Veritas-Return.pyz"
    require(files.get(name), "missing return checker")
    program = contents(files[name], limit=1024 * 1024)
    core = ("__init__ data scoring batches ingest datasets baselines prompts packets protocol "
            "study_files submission report cli study_zip reader")
    modules = {"LICENSE"} | {folder + "/" + key + ".py" for folder, items in
                            (("veritas", core), ("tools", "__init__ assigned_reader return_check"))
                            for key in items.split()}
    require(set(program) == modules | {"__main__.py", "veritas/territories.py"}
            and all(program[k] == source.get(k) for k in modules), "unexpected return checker content")
    require(program["__main__.py"] == b"from tools.return_check import main\nraise SystemExit(main())\n"
            and sha256(program["veritas/territories.py"]).hexdigest() ==
            "4d16834dbdfe39d43ad000af9dbba9151d6690b23bcdd429e2e84218297d4471", "invalid return launcher or notice")
    shares = {p.removeprefix("share/"): b for p, b in files.items()
              if p.startswith("share/") and p != "share/SHA256SUMS"}
    require(files.get("share/SHA256SUMS") == inventory(shares), "different operator manifest")
    for lang, suffix, pin in (
            ("en", "", "158c0750bdb0508cf4574a425513a5abee4f47bc949e377d88264f986741badd"),
            ("cs", ".cs", "f37a84e39c46d817208c9ea67d1485b92f2881f32a125a6c697100c657dfadb4")):
        home = files.get("index" + suffix + ".html", b"")
        intro = "FirstSteps" + suffix + ".html"
        raw = files.get("explore/" + intro, b"")
        require(raw == source.get("docs/demo/" + intro) and sha256(raw).hexdigest() == pin,
                "different tutorial " + lang)
        require(f'href="explore/{intro}"'.encode() in home and f'href="{name}"'.encode() in home,
                "missing tutorial or return checker link")
        for topic, example in (("returns", b"--return-sha256"), ("compatibility", b"verify.py --strict")):
            guide = "guides/" + topic + suffix + ".html"
            page = files.get(guide, b"")
            require(f'<html lang="{lang}"'.encode() in page and example in page
                    and f'href="{guide}"'.encode() in home, "missing or incomplete guide " + guide)


def check_languages(files, source, version):
    """Check all entry points, source files and the isolated Python application without running them."""
    app = source.get(LANGUAGE_PAGE, b"")
    require(sha256(app).hexdigest() == LANGUAGE_DIGESTS[version], "different language page")
    parts = {p.removeprefix("languages/"): b for p, b in files.items() if p.startswith("languages/")}
    listing = parts.pop("SHA256SUMS", None)
    require(listing == inventory(parts), "language kit manifest differs")
    required = {LANGUAGE_PAGE, "Veritas-Languages.pyz", "README.md", "README.cs.md",
                "LICENSE", "vendor/NOTICE.txt", "verify.py", "checks/languages.json", "REVIEW.html",
                "index.html", "index.cs.html", "example/table.csv", "example/reader/requests.jsonl",
                "example/workspace.json", "example/report.json", "example/practice-id.jsonl",
                "example/practice-both.jsonl"}
    require(set(parts) == required and all(parts.values()) and parts[LANGUAGE_PAGE] == app,
            "incomplete language kit or mismatched workspace")
    require(parts["verify.py"] == source.get("tools/collection_verify.py")
            and parts["LICENSE"] == source.get("LICENSE")
            and all(parts[name] == source.get("tools/world/" + name) for name in ("README.md", "README.cs.md"))
            and parts["vendor/NOTICE.txt"] == source.get("tools/world/vendor/NOTICE.txt")
            and parts["vendor/NOTICE.txt"] in app, "different language guides, notices or verifier")
    modules = "__init__ data scoring batches ingest datasets baselines prompts packets protocol study_files submission report cli territories languages"
    expected = {"LICENSE", *(f"veritas/{name}.py" for name in modules.split()),
                *(f"veritas/world/{name}.py" for name in ("__init__", "__main__", "catalog", "engine", "results", "cli")),
                *(f"veritas/world/languages/{code}.json" for code in LANGUAGE_CODES)}
    if version in ("1.4.0", "1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        expected.update(f"veritas/world/{name}.py" for name in ("columns", "guided", "gate"))
    if version in ("1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        expected.update(f"veritas/world/{name}.py" for name in ("robust", "indicators"))
    if version in ("1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        expected.update(f"veritas/world/{name}.py" for name in (
            "diagnostics", "local", "local_run", "reminders", "trial", "trial_cli"))
    if version in ("1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        expected.update(f"veritas/world/{name}.py" for name in ("decision", "review"))
    program = contents(parts["Veritas-Languages.pyz"], limit=1024 * 1024)
    require(program.pop("__main__.py", None) == b"from veritas.world.cli import main\nraise SystemExit(main())\n"
            and set(program) == expected and all(program[k] == source.get(k) for k in expected),
            "different language application modules")
    for guide in ("index.html", "index.cs.html"):
        home, intro = files.get(guide, b""), parts[guide]
        for fragment in ("", *("#" + code for code in LANGUAGE_CODES)):
            require(f'href="languages/{LANGUAGE_PAGE}{fragment}"'.encode() in home
                    and f'href="{LANGUAGE_PAGE}{fragment}"'.encode() in intro, "missing language shortcut")
    packet = parts["example/reader/requests.jsonl"]
    require(sha256(packet).hexdigest() == "e59c28114e0a3bdd547e396c6ba73f20fb623f030d07c6ebe7ca0c7af2d0e01b",
            "different multilingual practice requests")


def check_replay(source):
    """Pin both complete studies and the unscored attempt without running downloaded code."""
    roots = ("experiments/signal48/frozen/suite/", "experiments/size_pair/planned/",
             "experiments/size_pair/interrupted/", *(
        f"experiments/{study}/{folder}/" for study in ("constrained", "matched")
        for folder in ("planned", "original", "results")))
    shared = {"experiments/signal48/frozen/Signal-48.zip", "experiments/gguf/local_reader.py",
              "experiments/constrained/reply.gbnf", "experiments/constrained/constrained.py",
              "experiments/matched/reader.py", "experiments/size_pair/reader.py"}
    records = {name: data for name, data in source.items() if name.startswith(roots) or name in shared}
    require(sha256(inventory(records)).hexdigest() == "3abe91ef1157c8cfaed193c23a025383f8f475d9e9cb79117b7a957c3a151afb",
            "different Signal-48 prompts, collection protocol, first replies or results")


def check_relay(source):
    """Match the registered materials, every first reply and the replay without executing the ZIP."""
    records = {name: data for name, data in source.items()
               if name.startswith("experiments/relay/") and not name.endswith(".md")}
    require(sha256(inventory(records)).hexdigest() == "7bdfd171adc42cf9547bd401eb6226c9f12e8c1228287032044f864a4cd59e2d",
            "different Relay-48 plan, evidence, auditor or results")
    results = sha256(records["experiments/relay/results.json"]).hexdigest().encode()
    for lang in ("", ".cs"):
        require(results in source.get(f"experiments/relay/RESULTS{lang}.md", b""),
                "missing Relay-48 report or results digest")


def check_anchor(source):
    """Verify all 1.6 research files with no imports from the downloaded archive."""
    records = {name: data for name, data in source.items() if name.startswith("experiments/anchor/")}
    require(sha256(inventory(records)).hexdigest() == "69d58afaeaac94b3b3554d5cf8dc637116b957f64c5cb4e3a1afa857a1ec9d8d",
            "different Anchor-72 plan, first replies, evaluation code or reports")
    results = sha256(records["experiments/anchor/results.json"]).hexdigest().encode()
    for lang in ("", ".cs"):
        require(results in records.get(f"experiments/anchor/RESULTS{lang}.md", b""),
                "missing Anchor-72 report or results digest")


def check_places(source, *, design_only=False):
    """Check the 18 registered files before checking the completed study. Never run downloaded code."""
    require(sha256(source.get("examples/review/places.csv", b"")).hexdigest()
            == "5a198073e69a69c4f69f0f1503dec65ff68e99c9714169c3e8d8898629589fd6",
            "different Places-72 walkthrough CSV")
    records = {name: data for name, data in source.items() if name.startswith("experiments/places/")}
    names = ("OPERATOR.md PROTOCOL.md __init__.py analysis.py aurora.csv clayton.csv collect.py evidence.py "
             "places.csv plan.json reference.jsonl register.py requests.jsonl source.py test_evidence.py "
             "test_plan.py verify.py ward.csv").split()
    design = {f"experiments/places/{name}" for name in names}
    packet = {name: data for name, data in records.items() if name in design}
    require(sha256(inventory(packet)).hexdigest() == "825095474ed07cf3161d07e7c4358efee1cd6c7f4f1839a16abef5bd9ee92ac0",
            "different Places-72 design or evaluator")
    if design_only:
        require(records == packet, "unexpected Places-72 responses in preview")
        return
    require(sha256(inventory(records)).hexdigest() == "01b5ef0ce45ac0ad4da1491851c1b511c2cb092096a1f38bf30140c8621d9824",
            "different Places-72 records, replay, reports or dependent results")
    results = sha256(records["experiments/places/results.json"]).hexdigest().encode()
    for lang in ("", ".cs"):
        require(results in records.get(f"experiments/places/RESULTS{lang}.md", b""),
                "missing Places-72 report or results digest")


def check_evidence(files, source):
    """The preview is separate from the classic dashboard and its historical grades."""
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        href = f'href="languages/{LANGUAGE_PAGE}?evidence=p01#{lang}"'.encode()
        require(href in files.get("index" + suffix + ".html", b""), "missing evidence entry point")
        require(b"veritas.evidence" in source.get(f"docs/evidence{suffix}.md", b""), "missing evidence guide")
    for item in ("evidence", "evidence_rules", "evidence_examples"):
        require(source.get("veritas/" + item + ".py"), "missing evidence module " + item)
    for name, pin in EDIT_PINS.items():
        require(sha256(source.get("experiments/edits/results/" + name, b"")).hexdigest() == pin,
                "changed post-hoc district record " + name)


def collection_source(files, version, wheel):
    """Verify the versioned collection, then expose its classic pages to the original checks."""
    require(version in COLLECTIONS, "unsupported collection version")
    saved = files.get("SHA256SUMS")
    require(saved == inventory({n: b for n, b in files.items() if n != "SHA256SUMS"}),
            "collection manifest, paths or hashes differ")
    demos = {f"explore/{name}{suffix}.html" for suffix in ("", ".cs")
             for name in ("Districts-576", "Signal-48", "Agreement", "Filters", "Beroun", "Names")}
    checks = (
        ("evidence/", demos, "b33042ef10938303a54bdc6b5e939548b0e73287ff54d64fe22969002fa23072"),
        ("audit/criteria/", set(), "8abd3c4ef90b47c696408bc3c10539080d7b605d8ad5535eb91db55bd6d0f676"),
        ("explore/reader-tasks/", set(), "85164f2399a26359026a4d5ad81310af74b25bc1b9405714eb850951e60d5394"),
    )
    for folder, extra, fingerprint in checks:
        subset = {n: b for n, b in files.items() if n.startswith(folder) or n in extra}
        require(sha256(inventory(subset)).hexdigest() == fingerprint, "different registered content in " + folder)
    for path, expected in (
            ("audit/Veritas-0.3.0.zip", "93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a"),
            ("share/veritas_table_bench-0.3.0-py3-none-any.whl",
             "bea74e49e29ba543f7c4a4da4035e20f0f09d9876e04e5b73c628c54c61777ef")):
        require(sha256(files.get(path, b"")).hexdigest() == expected, "altered original artifact " + path)
    for lang, suffix in (("en", ""), ("cs", ".cs")):
        home = files.get("index" + suffix + ".html", b"")
        require(f'<html lang="{lang}"'.encode() in home and b"<script" not in home.lower(),
                "missing or invalid language menu")
        for demo in (p for p in demos if p.endswith(".cs.html") == (lang == "cs")):
            require(f'href="{demo}"'.encode() in home, "missing demonstration link " + demo)
    source = {n.removeprefix("developer/"): b for n, b in files.items() if n.startswith("developer/")}
    require(files.get("verify.py") and files["verify.py"] == source.get("tools/collection_verify.py"),
            "the extracted verifier differs from its source")
    packaged = files.get(f"share/veritas_table_bench-{version}-py3-none-any.whl")
    require(packaged and (wheel is None or packaged == wheel), "missing or different packaged wheel")
    if version != "0.4.0":
        check_queue(files, source)
    if version not in ("0.4.0", "0.5.0"):
        check_values(files, source)
    if version not in ("0.4.0", "0.5.0", "0.6.0"):
        check_pairs(files, source)
    if version not in ("0.4.0", "0.5.0", "0.6.0", "0.7.0"):
        check_overlap(files, source)
    if version not in ("0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0"):
        check_lab(files, source)
    if version in ("1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        check_stable(files, source)
    if version in LANGUAGE_DIGESTS:
        check_languages(files, source, version)
    if version in ("1.3.0", "1.4.0", "1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        check_replay(source)
    if version in ("1.5.0", "1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        check_relay(source)
    if version in ("1.6.0", "1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        check_anchor(source)
    if version in ("1.7.0rc1", "1.7.0", "1.8.0", "1.9.0"):
        check_places(source, design_only=version == "1.7.0rc1")
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            if version in ("1.7.0", "1.8.0", "1.9.0"):
                href = f'href="languages/{LANGUAGE_PAGE}?guide=places&amp;set={lang}#{lang}"'.encode()
                require(href in files.get(f"index{suffix}.html", b""), "missing Places-72 entry point")
            path = f"guides/review{suffix}.html"
            case = f"guide=anchor&amp;table=ferries&amp;reader=qwen25-05&amp;set=en&amp;case=f08#{lang}"
            page = files.get(path, b"")
            require(f'href="{path}"'.encode() in files.get(f"index{suffix}.html", b"")
                    and case.encode() in page and b"veritas.world review" in page
                    and b"examples/review/places.csv" in page, "incomplete offline review guide")
    if version in ("1.8.0", "1.9.0"):
        check_evidence(files, source)
    if version == "1.9.0":
        require(source.get("tools/world/evidence_compare.js")
                and b"veritas-evidence-comparison-v1" in source["veritas/evidence.py"],
                "missing evidence comparison")
        for lang, suffix in (("en", ""), ("cs", ".cs")):
            link = f'href="languages/{LANGUAGE_PAGE}?evidence=p02&amp;view=compare#{lang}"'.encode()
            require(link in files[f"index{suffix}.html"], "missing comparison link")
    check_wheel(packaged, version, source)
    source["BUILD.txt"] = files.get("BUILD.txt", b"")
    for name in ("index.html", "Veritas.html", "START.html", "STUDY.html", "CS-EN.html",
                 "TABLES.html", "TERRITORIES.html", *(f"reader-tasks/{n}.zip" for n in PACKETS)):
        require("explore/" + name in files, "missing page or task " + name)
        if name in source:
            require(source[name] == files["explore/" + name], "source and published page differ")
        source[name] = files["explore/" + name]
    return source


def verify(folder: Path, *, only: str | None = None, expected: str | None = None,
           commit: str | None = None) -> dict:
    manifest = read(folder / "SHA256SUMS", 4096)
    fingerprint = sha256(manifest).hexdigest()
    require(expected is None or fingerprint == expected, "SHA256SUMS differs from the saved digest")
    rows = [line.split() for line in manifest.decode("ascii").splitlines()]
    require(len(rows) in (2, 3, 4) and all(len(r) == 2 and re.fullmatch("[0-9a-f]{64}", r[0]) for r in rows),
            "expected SHA-256 records for one versioned Veritas release")
    sums = {name: value for value, name in rows}
    require(len(sums) == len(rows), "repeated file in SHA256SUMS")
    versions = [m[1] for n in sums if (m := re.fullmatch(fr"Veritas-({VERSION})\.zip", n))]
    require(len(versions) == 1, "expected a versioned Veritas ZIP")
    version = versions[0]
    base = "Veritas-" + version
    names = {"html": base + ".html", "zip": base + ".zip",
             "wheel": f"veritas_table_bench-{version}-py3-none-any.whl"}
    if version in NO_PORTABLE_PAGE:
        del names["html"]
    if version in LANGUAGE_DIGESTS:
        names["languages"] = f"Veritas-Languages-{version}.zip"
    require(set(sums) == set(names.values()), "files do not belong to the same release")
    require(only is None or only in names, f"that download is unavailable for {version}")
    require(commit is None or only in (None, "zip"), "the source commit check requires the ZIP")
    data = {}
    for kind, name in names.items():
        if only is None or kind == only:
            data[kind] = read(folder / name)
            require(sha256(data[kind]).hexdigest() == sums[name], f"SHA-256 mismatch for {name}")
    source = None
    revision = None
    if "languages" in data:
        small = contents(data["languages"], f"Veritas-Languages-{version}/", limit=1024 * 1024)
        require(set(small) == {LANGUAGE_PAGE} and
                sha256(small[LANGUAGE_PAGE]).hexdigest() == LANGUAGE_DIGESTS[version],
                "unexpected language download")
    if "zip" in data:
        source = contents(data["zip"], base + "/", limit=2 * MAX_BYTES if version in COLLECTIONS else MAX_BYTES)
        if any(n.startswith(("developer/", "evidence/", "explore/")) for n in source):
            source = collection_source(source, version, data.get("wheel"))
        if version in LANGUAGE_DIGESTS:
            require(sha256(source.get(LANGUAGE_PAGE, b"")).hexdigest() == LANGUAGE_DIGESTS[version],
                    "different multilingual page in the source ZIP")
        build = source.get("BUILD.txt", b"").decode("ascii")
        match = re.fullmatch(rf"Veritas Table Bench {re.escape(version)}\nGit commit ([a-f0-9]{{40}})\n", build)
        require(match, "source ZIP has an invalid BUILD.txt")
        revision = match[1]
        require(commit is None or revision == commit, "unexpected source commit in BUILD.txt")
        require(f'__version__ = "{version}"'.encode() in source.get("veritas/__init__.py", b"").splitlines(),
                "source code has a different version")
        pages = {"START.html", "CS-EN.html"}
        if version not in STARTER_ONLY:
            pages.add("STUDY.html")
        if version not in NO_PORTABLE_PAGE:
            pages.add("Veritas.html")
        extras = {"TABLES.html": "Tables-576", "TERRITORIES.html": "Territories-80"}
        pages.update(page for page, task in extras.items() if task in task_names(version))
        require(all(source.get(page) for page in pages), f"missing offline page for {version}")
        if not re.fullmatch(r"0\.3\.0(?:\.dev1[0-7]|rc[1-7])", version):
            check_index(source.get("index.html", b""), pages, task_names(version))
        require("html" not in data or data["html"] == source.get("Veritas.html"), "standalone page and ZIP differ")
        check_packets(version, source.get("Veritas.html"), source)
        for page, task in extras.items():
            if page not in pages:
                continue
            links = Downloads()
            links.feed(source[page].decode("utf-8"))
            links.close()
            require(links.packets == {task + ".zip": source[f"reader-tasks/{task}.zip"]},
                    f"{task} page has a different reader task")
    elif "html" in data:
        check_packets(version, data["html"], None)
    if "wheel" in data:
        check_wheel(data["wheel"], version, source)
    return {"version": version, "files": [names[kind] for kind in data],
            "manifest_sha256": fingerprint, "declared_commit": revision}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="directory containing the versioned files and SHA256SUMS")
    parser.add_argument("--only", choices=("html", "zip", "wheel", "languages"), help="verify a single download")
    parser.add_argument("--manifest-sha256", help="SHA-256 retained separately for SHA256SUMS")
    parser.add_argument("--commit", help="full expected source commit for the ZIP")
    args = parser.parse_args()
    try:
        result = verify(args.folder, only=args.only, expected=args.manifest_sha256, commit=args.commit)
    except (OSError, ValueError, BadZipFile, csv.Error, RuntimeError, zlib.error, EOFError) as exc:
        parser.error(str(exc))
    for name in result["files"]:
        print(f"OK  {name}")
    if result["declared_commit"]:
        print("Declared source commit", result["declared_commit"])
    print("Manifest SHA-256", result["manifest_sha256"])
    if not args.manifest_sha256:
        print("Local consistency only. Verify the manifest origin separately.")


if __name__ == "__main__":
    main()
