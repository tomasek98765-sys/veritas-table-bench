"""Write a bilingual offline view of verified attempts without embedding unusable output."""

from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
from importlib.resources import files
from pathlib import Path

from .protocol import MAX_BYTES, Study, encoded
from .study_explain import Evidence, MESSAGES
from .study_plan import exposure_notes
from .submission import Submission
from . import territories


def _asset(name: str) -> str:
    return files("veritas").joinpath("assets").joinpath("review." + name).read_text(encoding="utf-8")


def _hash(source: str) -> str:
    return b64encode(sha256(source.encode("utf-8")).digest()).decode("ascii")


def _safe(item: object) -> bytes:
    # A JSON script block is an HTML raw-text element, even inside a JSON string.
    return encoded(item).replace(b"&", br"\u0026").replace(b"<", br"\u003c").replace(b">", br"\u003e")


def _summary(report: dict, table_versions: dict | None = None) -> str:
    lines = []
    for item in report["runs"]:
        system = item["manifest"]["system"]
        name = escape(system["provider"] + " / " + system["model"])
        c = item["counts"]
        prefix = ""
        if table_versions is not None:
            s = table_versions["runs"][item["run"] - 1]["counts"]
            prefix = f" · {s['all_six']}/{s['groups']} all six tables / všech šest tabulek"
        lines.append(f"<li><b>{item['run']} · {name}</b>{prefix} · {c['passed']}/{c['total']} exact / správně"
                     f" · {c['unsupported_number']} unsupported / nepodložených čísel"
                     f" · {c['invalid']} invalid / nepoužitelných</li>")
    notice = ""
    if "exposure_check" in report:
        en, cs = exposure_notes(report["exposure_check"])
        notice = f'<p>{escape(en)}</p><p lang="cs">{escape(cs)}</p>'
    return notice + "<ul>" + "".join(lines) + "</ul>"


def write_review(folder: Path, study: Study, runs: list[Submission], report: dict, cases: list[dict],
                 grouping: dict | None, analysis: dict | None, *, table_versions: dict | None = None,
                 table_task: bytes | None = None) -> None:
    """Keep scoring in Python. Serialize each prompt once even in a six-wording group."""
    evidence = Evidence(study, runs, report, cases)
    info = {"schema": "veritas-review-v1", "protocol": report["protocol"], **evidence.info,
            "messages": MESSAGES, "changes": report["changes"],
            "counts": [entry["counts"] for entry in report["runs"]],
            "by_language": [entry["by_language"] for entry in report["runs"]],
            "sets": [group["requests"] for group in grouping["groups"]] if grouping else [],
            "wordings": [row["counts"] for row in analysis["runs"]] if analysis is not None else []}
    if "exposure_check" in info:
        info["exposure_note"] = exposure_notes(info["exposure_check"])
    if table_versions is not None:
        if (grouping is not None or table_versions["requests_sha256"] != study.packet.sha256
                or table_versions["references_sha256"] != study.references_sha256
                or [r["run_sha256"] for r in table_versions["runs"]] != [r["run_sha256"] for r in info["readers"]]):
            raise ValueError("the table summary must refer to the same task and ordered runs")
        info["versions"] = {
            "groups": table_versions["groups"], "comparisons": table_versions["comparisons"],
            "scores": [r["counts"] for r in table_versions["runs"]],
            "original_plan": report.get("original_plan_sha256"),
            "focus": next((r["first_unsupported"] for r in table_versions["runs"] if r["first_unsupported"]), None),
        }
    pilot = (study.packet.sha256, study.references_sha256) == (territories.PACKET, territories.REFERENCES)
    if pilot:
        from .territory_review import navigation

        info["territories"], reader_zip = navigation(study, cases, len(runs))
        info["territories"]["original_plan"] = report.get("original_plan_sha256")
    for reader, run in zip(info["readers"], runs, strict=True):
        reader.update(date=run.system["date"], interface=run.system["interface"])
    script, styles = _asset("js"), _asset("css")
    head = (_asset("html").replace("SCRIPT_HASH", _hash(script)).replace("STYLE_HASH", _hash(styles))
            .replace("REVIEW_STYLES", styles).replace("STATIC_SUMMARY", _summary(report, table_versions)))
    if table_task is not None:
        if table_versions is None or report.get("exposure_check", {}).get("archive") != "tables-576":
            raise ValueError("only the public Tables-576 replay may embed its task")
        reader_zip = table_task
    if pilot:
        notice = ('<details id="sourceCredit"><summary>ČSÚ · 2024 &amp; 2025 · CC BY 4.0 · '
                  'Sources / Zdroje</summary><div>' + escape(territories.CREDIT.strip()) + '</div></details>')
        head = head.replace("<!--DATA_CREDIT-->", notice, 1)
    if pilot or table_task is not None:
        name = "Territories-80.zip" if pilot else "Tables-576.zip"
        link = (f'<a id="tableDownload" download="{name}" href="data:application/zip;base64,'
                + b64encode(reader_zip).decode("ascii") + '"><span lang="en">Task only</span>'
                '<span lang="cs">Jen zadání</span><span>· ZIP ↓</span></a>')
        head = head.replace("<!--TABLE_DOWNLOAD-->", link, 1)
    with (folder / "review.html").open("xb") as stream:
        def put(data: bytes) -> None:
            if stream.tell() + len(data) > MAX_BYTES:
                raise ValueError("review.html exceeds 64 MiB. Omit --html and use study explain.")
            stream.write(data)

        put(head.encode("utf-8"))
        put(b'<script type="application/json" id="review">{"info":')
        put(_safe(info))
        put(b',"cases":[')
        for number, uid in enumerate(evidence.verdicts):
            if number:
                put(b",")
            record = evidence.record(uid)
            if table_versions is not None or pilot:
                # Show every row to make absences independently checkable.
                record["rows"] = study.collection[record["suite"]].documents[record["document"]]
            form, = record.pop("forms")
            del record["selected"]
            put(_safe({**record, **form}))
        put(b"]}</script>\n<script>" + script.encode("utf-8") + b"</script>\n</body>\n</html>\n")
