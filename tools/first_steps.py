"""An offline, three-question tutorial scored with the same validator and exact metric as a study."""

from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.protocol import Study, encoded, suites
from veritas.scoring import evaluate
from veritas.submission import parse_reply
from . import lab_project
from .audit_citations import require

ROOT = Path(__file__).resolve().parent
REQUESTS = "88bb3049bdcf0e238bd69b58d5078968335eb5f75da35cfbfeba8ab475a233a8"
REFERENCES = "2617c5ad92841445d6900d8f705cc60963ae376f519c3ab5beb999859d30db40"
# Handwritten answer choices for instruction, never recorded as reader submissions.
EXERCISES = (
    ("K-22", "Bříza", (("answer", "K-36"), ("answer", "K-22"), ("unknown",)),
     ("K-22 is Bříza. K-36 has the same mass, but its name is Dub. Only K-22 supports this answer.",
      "Kód K-22 patří bříze. K-36 má stejnou hmotnost, ale je to dub. Správnou citací je pouze K-22.")),
    ("K-36", "Bříza", (("answer", "K-36"), ("unknown",), ("conflict", "K-22", "K-36")),
     ("The code points to Dub and the name points to Bříza. Both rows exist. Cite both and report a conflict, even though their masses match.",
      "Kód patří dubu, název bříze. Oba řádky existují. Uveď rozpor a cituj oba, i když mají stejnou hmotnost.")),
    ("K-45", "QX3", (("unknown",), ("answer", "K-45"), ("conflict", "K-45", "K-17")),
     ("K-45 is Lípa. No row has the name QX3. With one selector missing, the table gives no answer. Leave citations empty.",
      "K-45 je lípa. Název QX3 v tabulce chybí. Bez druhého údaje nelze určit odpověď. Citace zůstanou prázdné.")),
)


def _choice(suite, question, uid, spec):
    status, *citations = spec
    by_id = {r["id"]: r for r in suite.documents[question["doc"]]}
    row = by_id[citations[0]] if status == "answer" else {}
    output = dict(id=uid, status=status, citations=citations, value=row.get("value"), unit=row.get("unit"))
    reply, failure = parse_reply(dict(id=uid, outcome="response", output=encoded(output).decode()))
    require(failure is None, "malformed tutorial answer")
    # Keep both halves of every within-language pair for the production scorer.
    # Other references are controls. Only the verdict on the selected item is shown.
    controls = [{k: v for k, v in g.items() if k != "pair"} for g in suite.gold]
    index = next(i for i, g in enumerate(controls) if g["id"] == question["id"])
    controls[index] = dict(reply, id=question["id"])
    verdict = evaluate(suite.gold, controls)["results"][index]
    return dict(reply=output, passed=verdict["passed"], errors=verdict["errors"])


def build():
    with TemporaryDirectory() as work:
        study = Study.create(suites(str(lab_project._suite(Path(work), lab_project.SAMPLE))))
    require((study.packet.sha256, study.references_sha256) == (REQUESTS, REFERENCES),
            "different tutorial packet or references")
    suite = study.collection["custom"]
    lessons = []
    for code, label, options, reasons in EXERCISES:
        versions = {}
        for lang, reason in zip(("en", "cs"), reasons, strict=True):
            item, = [q for q in suite.questions if q["lang"] == lang
                     and q["query"] == {"id": code, "label": label}]
            uid = study.ids["custom", item["id"]]
            choices = [_choice(suite, item, uid, spec) for spec in options]
            require(sum(c["passed"] for c in choices) == 1, "expected one exact answer")
            versions[lang] = dict(question=item["question"], reason=reason, choices=choices)
        require([c["passed"] for c in versions["en"]["choices"]] == [c["passed"] for c in versions["cs"]["choices"]],
                "language switch would change the verdict")
        lessons.append(versions)
    return dict(schema="veritas-first-steps-v1", requests_sha256=REQUESTS, references_sha256=REFERENCES,
                rows=suite.documents["custom"], lessons=lessons)


def _fallback(data, lang):
    """Provide useful, keyboard-accessible questions even in a script-free HTML preview."""
    def tr(en, cs):
        return cs if lang == "cs" else en

    parts = ["<h1>" + tr("Which answer is supported?", "Kterou odpověď doloží tabulka?") + "</h1>",
             "<p>" + tr("Choose an answer before opening the explanation.",
                         "Než otevřeš vysvětlení, vyber si odpověď.") + "</p>"]
    rows = []
    for row in data["rows"]:
        values = [row["id"], row["label"], row["value"].replace(".", tr(".", ",")) + " " + row["unit"]]
        rows.append("<tr>" + "".join("<td>" + escape(v) + "</td>" for v in values) + "</tr>")
    parts.append('<table><caption>' + tr("Practice table", "Cvičná tabulka") + "</caption><thead><tr>"
                 + "<th>ID</th><th>" + tr("Name", "Název") + "</th><th>" + tr("Mass", "Hmotnost")
                 + "</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")
    for step in data["lessons"]:
        case = step[lang]
        parts.append("<section><h2>" + escape(case["question"]) + '</h2><ol type="A">')
        for choice in case["choices"]:
            reply = choice["reply"]
            title = {"unknown": tr("Missing data", "Chybějící údaj"),
                     "conflict": tr("Conflict", "Rozpor")}.get(reply["status"])
            if title is None:
                title = reply["value"].replace(".", tr(".", ",")) + " " + reply["unit"]
            citation = " + ".join(reply["citations"]) or tr("no citation", "bez citace")
            parts.append("<li>" + escape(title + " · " + citation) + "</li>")
        correct, = [key for key, choice in zip("ABC", case["choices"], strict=True) if choice["passed"]]
        parts.append("</ol><details><summary>" + tr("Check your answer", "Ověřit odpověď")
                     + "</summary><p>" + correct + " · " + escape(case["reason"]) + "</p></details></section>")
    return "".join(parts)


def _sri(raw):
    return "sha256-" + b64encode(sha256(raw.encode()).digest()).decode()


def render(lang="en", data=None):
    if lang not in ("en", "cs"):
        raise ValueError("use cs or en")
    if data is None:
        data = build()
    title = "Three decisions" if lang == "en" else "Tři rozhodnutí"
    js = (ROOT / "first_steps.js").read_text(encoding="utf-8")
    css = (ROOT / "first_steps.css").read_text(encoding="utf-8")
    payload = encoded(data).decode().replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    require(js.count("null /*LESSONS*/") == 1, "missing tutorial")
    js = js.replace("null /*LESSONS*/", payload)
    require("</script" not in js.lower() and "</style" not in css.lower(), "unexpected HTML terminator")
    note = ("Offline practice with fictional rows. This page includes the answers." if lang == "en" else
            "Cvičení nad fiktivní tabulkou bez připojení. Stránka obsahuje i řešení.")
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src '{_sri(js)}'; style-src '{_sri(css)}'; base-uri 'none'; form-action 'none'">
<title>{title} · Veritas Table Bench</title><style>{css}</style></head>
<body><header><b><span aria-hidden="true" class="mark"></span>Veritas <span>Table Bench</span></b>
<button type="button" class="lang" id="language" hidden></button></header>
<main id="main"><div id="fallback">{_fallback(data, lang)}</div><div id="session" hidden></div></main>
<footer><span id="notice">{note}</span><button type="button" id="reset" hidden></button></footer>
<script>{js}</script></body></html>
""".encode("utf-8")


if __name__ == "__main__":
    dataset = build()
    for locale, suffix in (("en", ""), ("cs", ".cs")):
        path = ROOT.parent / "docs/demo" / f"FirstSteps{suffix}.html"
        path.write_bytes(render(locale, dataset))
        print(path.name, sha256(path.read_bytes()).hexdigest())
