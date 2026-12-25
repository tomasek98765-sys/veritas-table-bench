"""Write a bilingual offline view of verified attempts without embedding unusable output."""

from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
from importlib.resources import files
from pathlib import Path

from .protocol import MAX_BYTES, Study, encoded
from .study_explain import Evidence, MESSAGES
from .study_plan import EXPOSURE_NOTES
from .submission import Submission


def _asset(name: str) -> str:
    return files("veritas").joinpath("assets").joinpath("review." + name).read_text(encoding="utf-8")


def _hash(source: str) -> str:
    return b64encode(sha256(source.encode("utf-8")).digest()).decode("ascii")


def _safe(item: object) -> bytes:
    # A JSON script block is an HTML raw-text element, even inside a JSON string.
    return encoded(item).replace(b"&", br"\u0026").replace(b"<", br"\u003c").replace(b">", br"\u003e")


def _summary(report: dict) -> str:
    lines = []
    for item in report["runs"]:
        system = item["manifest"]["system"]
        name = escape(system["provider"] + " / " + system["model"])
        c = item["counts"]
        lines.append(f"<li><b>{item['run']} · {name}</b> · {c['passed']}/{c['total']} exact / správně"
                     f" · {c['unsupported_number']} unsupported / nepodložených čísel"
                     f" · {c['invalid']} invalid / nepoužitelných</li>")
    notice = ""
    if "exposure_check" in report:
        en, cs = EXPOSURE_NOTES[report["exposure_check"]["status"]]
        notice = f'<p>{escape(en)}</p><p lang="cs">{escape(cs)}</p>'
    return notice + "<ul>" + "".join(lines) + "</ul>"


def write_review(folder: Path, study: Study, runs: list[Submission], report: dict, cases: list[dict],
                 grouping: dict | None, analysis: dict | None) -> None:
    """Keep scoring in Python. Serialize each prompt once even in a six-wording group."""
    evidence = Evidence(study, runs, report, cases)
    info = {"schema": "veritas-review-v1", "protocol": report["protocol"], **evidence.info,
            "messages": MESSAGES, "changes": report["changes"],
            "counts": [entry["counts"] for entry in report["runs"]],
            "by_language": [entry["by_language"] for entry in report["runs"]],
            "sets": [group["requests"] for group in grouping["groups"]] if grouping else [],
            "wordings": [row["counts"] for row in analysis["runs"]] if analysis is not None else []}
    if "exposure_check" in info:
        info["exposure_note"] = EXPOSURE_NOTES[info["exposure_check"]["status"]]
    for reader, run in zip(info["readers"], runs, strict=True):
        reader.update(date=run.system["date"], interface=run.system["interface"])
    script, styles = _asset("js"), _asset("css")
    head = (_asset("html").replace("SCRIPT_HASH", _hash(script)).replace("STYLE_HASH", _hash(styles))
            .replace("REVIEW_STYLES", styles).replace("STATIC_SUMMARY", _summary(report)))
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
            form, = record.pop("forms")
            del record["selected"]
            put(_safe({**record, **form}))
        put(b"]}</script>\n<script>" + script.encode("utf-8") + b"</script>\n</body>\n</html>\n")
