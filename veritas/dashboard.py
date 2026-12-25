"""Portable Czech and English report. The payload is data, never markup."""

import base64
import csv
import hashlib
import io
import json
from dataclasses import dataclass
from html import escape
from importlib.resources import files
from zipfile import ZipFile, ZipInfo

from .archive import REPORT_VERSIONS
from .data import FIELDS, SLUG
from .datasets import packet_guide
from .languages import alignment
from .prompts import instructions
from .scope import browser_index
from .territories import CREDIT


def _reader_zip(report: dict) -> str:
    """Build a reproducible, key-free CSV packet for modest offline reports."""
    track = report.get("track")
    cases = report.get("cases", [])
    if (report.get("source") != "csv" or track not in ("text", "structured")
            or not cases or len(cases) > 5000):
        return ""
    allowed = ("id", "doc", "lang", "question")
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        def add(name: str, text: str) -> None:
            # Fixed DOS timestamp, platform and uncompressed bytes keep replays portable.
            info = ZipInfo(name)
            info.create_system = 0
            archive.writestr(info, text.encode("utf-8"))

        add("TASK.txt", packet_guide(track, "csv"))
        questions = io.StringIO()
        for case in cases:
            item = {key: case[key] for key in allowed}
            if track == "structured":
                item["query"] = {key: case["query"][key] for key in ("id", "label")}
            questions.write(json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n")
        add("questions.jsonl", questions.getvalue())
        for doc in sorted({case["doc"] for case in cases}):
            if not SLUG.fullmatch(doc):
                raise ValueError("invalid document ID for a reader packet")
            table = io.StringIO(newline="")
            writer = csv.DictWriter(table, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
            writer.writeheader()
            writer.writerows(report["documents"][doc])
            add(f"documents/{doc}.csv", table.getvalue())
            if stream.tell() > 8 * 1024 * 1024:
                return ""
    return base64.b64encode(stream.getvalue()).decode("ascii")


def _fallback(reports: list[dict]) -> str:
    """Keep summary counts readable in previews that suppress scripts."""
    blocks = [('<section id="fallback" class="panel"><h2>Výsledky ověření · '
               '<span lang="en">Verification results</span></h2>')]
    for report in reports:
        for field, tag in [("title", "h3"), ("note", "p")]:
            labels = []
            if report.get(field):
                labels.append(escape(report[field]))
            if report.get(field + "_en") and report[field + "_en"] != report.get(field):
                labels.append('<span lang="en">' + escape(report[field + "_en"]) + "</span>")
            if labels:
                blocks.append(f"<{tag}>" + " · ".join(labels) + f"</{tag}>")
        changes = report.get("changes", [])
        for i, run in enumerate(report["runs"]):
            if not isinstance(run, dict) or "summary" not in run:
                continue
            summary = run["summary"]
            count = f"{summary['passed']} / {summary['total']}"
            name = escape(run["name"])
            if run.get("name_en") and run["name_en"] != run["name"]:
                name += ' / <span lang="en">' + escape(run["name_en"]) + "</span>"
            comparison = ""
            if 0 < i <= len(changes):
                diff = changes[i - 1]
                new, resolved = len(diff["new_unsafe"]), len(diff["resolved_unsafe"])
                comparison = (
                    '<br><span class="subtle">Oproti prvnímu běhu · '
                    f'Nově rizikové {new} · Už nejsou rizikové {resolved}<br>'
                    '<span lang="en">Compared with the first run · '
                    f'Newly unsafe {new} · No longer unsafe {resolved}</span></span>'
                )
            blocks.append("<p><b>" + name + "</b> · " + escape(count) + comparison + "</p>")
    blocks.append('<p class="subtle">Pro výběr otázky a kontrolu citací otevři stažený '
                  'soubor v prohlížeči s povoleným JavaScriptem.</p>'
                  '<p class="subtle" lang="en">Open the downloaded file in a browser with '
                  'JavaScript enabled to inspect individual questions and citations.</p></section>')
    return "".join(blocks)


def _language_index(report: dict) -> list:
    """Keep the static summary available for legacy payloads without selectors."""
    cases = report.get("cases", [])
    if any(not isinstance(c, dict) or not isinstance(c.get("query"), dict) or
           not {"doc", "lang"} <= c.keys() or not {"id", "label"} <= c["query"].keys() for c in cases):
        return [[], len(cases), 0]
    index = alignment(cases)
    return [index["pairs"], index["unmatched_cases"], index["ambiguous_cases"]]


@dataclass(frozen=True)
class Materials:
    """Fixed downloadable task files and plain license text for the portable edition."""

    depots: bytes
    public: bytes
    wordings: bytes
    license_text: str
    tables: bytes
    territories: bytes

    def html(self) -> str:
        return (_asset("portable.html")
                .replace("DEPOT_ARCHIVE", base64.b64encode(self.depots).decode("ascii"))
                .replace("PUBLIC_ARCHIVE", base64.b64encode(self.public).decode("ascii"))
                .replace("WORDINGS_ARCHIVE", base64.b64encode(self.wordings).decode("ascii"))
                .replace("TABLES_ARCHIVE", base64.b64encode(self.tables).decode("ascii"))
                .replace("TERRITORIES_ARCHIVE", base64.b64encode(self.territories).decode("ascii"))
                .replace("TERRITORIES_CREDIT", escape(CREDIT.strip()))
                .replace("LICENSE_TEXT", escape(self.license_text)))


def render(payload: dict, *other: dict, materials: Materials | None = None) -> str:
    """Embed a complete evaluation in an offline, deterministic HTML document."""
    reports = [payload, *other]
    if any(not entry.get("runs") for entry in reports):
        raise ValueError("A report needs at least one run.")
    raw = json.dumps(reports if other else payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    # A JSON script is still a raw-text HTML element. Escape every possible
    # closing tag and HTML comment opener, even inside a quoted JSON value.
    safe = raw.translate({60: r"\u003c", 62: r"\u003e", 38: r"\u0026"})
    matches = [_language_index(r) for r in reports]
    digest = base64.b64encode(hashlib.sha256(_JS.encode()).digest()).decode()
    return (
        _HTML.replace("SCRIPT_HASH", digest)
        .replace("DASHBOARD_CSS", _CSS + (_asset("portable.css") if materials else ""))
        .replace("VALID_VERSIONS", ",".join(REPORT_VERSIONS))
        .replace("CHAT_INSTRUCTIONS", escape(json.dumps(
            {lang: {track: instructions(lang, track) for track in ("text", "structured")}
             for lang in ("cs", "en")}, ensure_ascii=False)))
        .replace("GUIDE_TEXT", escape(packet_guide("text", "csv")))
        .replace("GUIDE_STRUCTURED", escape(packet_guide("structured", "csv")))
        .replace("SCOPE_INDEX", json.dumps([browser_index(r) for r in reports], separators=(",", ":")))
        .replace("LANGUAGE_INDEX", json.dumps(matches, separators=(",", ":")))
        .replace("READER_ZIPS", ",".join(_reader_zip(report) for report in reports))
        .replace("EXTRA_MATERIALS", materials.html() if materials else "")
        .replace("STATIC_SUMMARY", _fallback(reports), 1)
        + '<script type="application/json" id="data">'
        + safe
        + "</script>\n<script>"
        + _JS
        + "</script>\n</body>\n</html>\n"
    )


def _asset(name: str) -> str:
    return files("veritas").joinpath("assets").joinpath(name).read_text(encoding="utf-8")


_HTML = _asset("report.html")
_CSS = _asset("report.css")
_JS = "\n".join(_asset(name) for name in (
    "score.js", "csv.js", "packet.js", "build.js", "archive.js", "prompts.js", "languages.js",
    "wordings.js", "report.js",
    "reader.js", "builder.js", "files.js", "chat.js"))
