"""Assemble an offline, single-file Studio with pinned scripts and styles."""
from __future__ import annotations

import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re

from . import __version__, catalog, comparison, sessions, tables
from .contracts import canonical, check, digest, loads, read
from .examples import EXAMPLES, sample

WEB = Path(__file__).with_name("web")
CORE_LANGUAGES = ("en", "cs")
LOCALES = {"en":"English", "cs":"Čeština", "de":"Deutsch", "es":"Español", "fr":"Français",
           "pt":"Português", "ru":"Русский", "zh":"中文", "ja":"日本語", "hi":"हिन्दी",
           "bn":"বাংলা", "id":"Bahasa Indonesia", "ar":"العربية", "ur":"اردو"}
SCRIPTS = ("classic", "contracts", "ledger", "simulator", "tables", "sources", "variants", "project", "sessions", "comparison", "app", "feedback", "share", "csv", "agent", "author", "review", "catalog", "library", "benchmark", "citations", "legacy")
WORDS = ("agent", "issues", "studio", "compare", "benchmark", "library", "legacy", "feedback", "citations")
PILOT_SHA256 = "dbae5ccbfc6961c9d88dbde1c43cb4a58a6c76ebed7a3ca97d1cc6a4d79a8be0"
CITATION_SHA256 = "068881a8d7d478fb34e3e71142fddb70d9a62ae9c3dad53ec918a489556af2ba"


_SLOT = re.compile(r"\{[a-z][a-z0-9_]*\}")
_UNSAFE = re.compile(r"[{}\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
# Preserve concrete example IDs, units, limits, versions and file names. A
# translator may spell out extra quantities (e.g. "one witness" in English).
_LITERAL = re.compile(
    r"Qwen2\.5 Instruct Q8_0|CC BY 4\.0|report\.json|review\.json|Web Crypto|"
    r"1\.x|P1|P2|CZK|JSON|PDF|CSV|TXT|UTF-8|HTML|ČSÚ|Python|[0-9]+(?:\.[0-9]+)?"
)


def _literals(phrase: str) -> set[str]:
    flat = re.sub(r"(?<=\d)[\u00a0\u202f., ](?=\d{3}(?!\d))", "", phrase.replace("Kč", "CZK"))
    return set(_LITERAL.findall(flat))


def _translation(source, phrase, label):
    check(type(source) is str and type(phrase) is str and phrase and phrase == phrase.strip()
          and sorted(_SLOT.findall(phrase)) == sorted(_SLOT.findall(source))
          and not _UNSAFE.search(_SLOT.sub("", phrase))
          and _literals(source) <= _literals(phrase), "invalid localization " + label)


def labels():
    result = {lang: {} for lang in LOCALES}
    for path in WORDS:
        entries = loads((WEB / (path + ".json")).read_bytes())
        for key, row in entries.items():
            check(key not in result["en"] and type(row) is list and len(row) == len(CORE_LANGUAGES),
                  "bad label " + key)
            for lang, text in zip(CORE_LANGUAGES, row, strict=True):
                _translation(row[0], text, lang + "." + key)
                result[lang][key] = text
    for code in LOCALES:
        if code in CORE_LANGUAGES:
            continue
        row = loads((WEB / "locales" / (code + ".json")).read_bytes())
        check(row.keys() == result["en"].keys(), "unexpected or missing keys for " + code)
        for key, text in row.items():
            _translation(result["en"][key], text, code + "." + key)
        result[code] = row
    return result


def protocol():
    def parts(op="lookup", selector="all", proof="one"):
        return sessions._rule_parts(dict(op=op, selector=selector, proof=proof))

    return dict(schema=sessions.PROTOCOL, common=sessions.COMMON, invoice=sessions.INVOICE_SHAPE,
                table=sessions.TABLE_SHAPE, date_rule=sessions.DATE_RULE,
                operations={k: parts(op=k)[0] for k in tables.OPS},
                selectors={k: parts(selector=k)[1] for k in tables.SELECTORS},
                witnesses={k: parts(proof=k)[2] for k in ("one", "all")}, evidence=parts()[3])


def fixture():
    """Two deterministic scripts on one public question. The epoch marks a fixture."""
    c = tables.task([tables.row("P1", "Aloe", "490", "CZK", "A"),
                     tables.row("P2", "Aloe", "490", "CZK", "A"),
                     tables.row("K8", "Aloe XL", "690", "CZK", "B")],
                    selector="label", match="Aloe", proof="one", exclude=["P1"])

    def attempt(name, row):
        cfg = sessions.settings("fixture", name, "studio-example", revision="fixture-v1")
        content = canonical(dict(status="answer", value="490", unit="CZK", citations=[row])).decode()
        return [sessions.collect(c, cfg, lambda *_: sessions.completion(content, name),
                                 started="1970-01-01T00:00:00+00:00")]

    return comparison.bundle([comparison.pair(c, attempt("first-row", "P1"), attempt("allowed-row", "P2"))])


def content():
    examples={}
    for name in EXAMPLES:
        case,trace=sample(name)
        examples[name]=dict(task=case,trace=trace)
    pilot = read(WEB / "pilot.json", "veritas-pilot-captures-v1")
    check(digest(pilot) == PILOT_SHA256, "development pilot changed")
    citations = read(WEB / "citation-pilot.json", "veritas-citation-supplement-v1")
    check(digest(citations) == CITATION_SHA256, "citation recordings changed")
    return dict(collection=catalog.package(), collection_sha256=catalog.COLLECTION,
                citations=citations, citations_sha256=CITATION_SHA256,
                preview=sessions.settings("fixture", "preview", "offline"),
                pilot=pilot, pilot_sha256=PILOT_SHA256, locale=LOCALES, labels=labels(), examples=examples, protocol=protocol(),
                fixture=fixture(), version=__version__)


def pin(text):
    return base64.b64encode(sha256(text.encode()).digest()).decode()


def assets():
    # Keep embedded data as JSON, including literal "__proto__" keys.
    raw = json.dumps(content(), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    literal = json.dumps(raw, ensure_ascii=False).replace("<", "\\u003c")
    script = "const VData=JSON.parse("+literal+");\n" + "\n".join(
        (WEB/f"{p}.js").read_text(encoding="utf-8") for p in SCRIPTS)
    css=(WEB/"studio.css").read_text(encoding="utf-8")
    return script, css


def document(script, css):
    check("</script" not in script.lower() and "</style" not in css.lower() and "\r" not in script+css,
          "unsafe inline content")
    html=(WEB/"page.html").read_text(encoding="utf-8")
    return (html.replace("@SCRIPT_HASH@",pin(script)).replace("@STYLE_HASH@",pin(css))
            .replace("@CSS@",css).replace("@JS@",script)).encode()


def build(*, citation_preview=False):
    script, css = assets()
    html = document(script + "\nStudio.start();", css)
    if citation_preview:
        check(html.count(b"<body>") == 1, "missing preview entry point")
        html = html.replace(b"<body>", b'<body data-start="/benchmark/citations">')
    return html


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--citations", action="store_true", help="Open the citation checks by default")
    cli.add_argument("output",type=Path)
    args=cli.parse_args(argv)
    html=build(citation_preview=args.citations)
    with args.output.open("xb") as stream:
        stream.write(html)
    print("Veritas Studio",__version__,len(html),sha256(html).hexdigest())


if __name__=="__main__":
    main()
