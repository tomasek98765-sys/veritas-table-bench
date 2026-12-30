"""Build the same complete, deduplicated label inventory for the audit and review page."""
from __future__ import annotations

import re
import unicodedata

from veritas.protocol import digest, encoded
from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG
from veritas.world.robust import ALTERNATE
from veritas.world.reminders import REMINDERS

from . import guide, hosted, recording
from .page import SUPPORT, interface


def _numbers(text: str) -> list[int]:
    """Accept the locale's own decimal digits without changing any prompt bytes."""
    return sorted(int(x) for x in re.findall(r"\d+", text))


def check_terms(code, groups):
    """Lock factual and technical anchors without treating these checks as a translation review."""
    ui, replay, web = (groups[k] for k in ("interface", "replay", "web"))
    for name, rows in groups.items():
        for key, value in rows.items():
            if (not value or value != value.strip() or not value.isprintable()
                    or "\ufffd" in value or unicodedata.normalize("NFC", value) != value):
                raise ValueError(f"{code}: unsafe or unnormalized {name}.{key}")
    for field in ("csvHelp", "rowCount"):
        if 200 not in _numbers(ui[field]):
            raise ValueError(f"{code}: row bound differs in {field}")
    help_text = groups["guide"]
    for field, arm in (("invalidBefore", "A"), ("invalidAfter", "B"),
                       ("reviewRepeat", "A"), ("reviewCandidate", "B"), ("wasHidden", "A"),
                       ("residualWarning", "B"), ("riskWarning", "B"),
                       ("newUnsafe", "B"), ("resolvedUnsafe", "A")):
        if re.findall(r"\b[AB]\b", help_text[field]) != [arm]:
            raise ValueError(f"{code}: wrong comparison side in {field}")
    for key in ("trialHint", "trialInvalid", "trialExample"):
        if help_text[key].count("{qid}") != 1:
            raise ValueError(f"{code}: question-ID placeholder changed in {key}")
    if "800" not in help_text["trialInvalid"] or "Ollama" not in help_text["localGuide"] or (
            "LM Studio" not in help_text["localGuide"] or "result/test.json" not in help_text["localHelp"]):
        raise ValueError(f"{code}: missing trial limits or local runner terms")
    for field, term in (("userTable", "CSV"), ("report", "HTML"),
                        ("schemaHint", "JSON Schema"), ("markdownFence", "Markdown"), ("lineBreaks", "JSON"), ("printReport", "PDF")):
        if term not in help_text[field]:
            raise ValueError(f"{code}: missing technical term in {field}")
    if re.findall(r"\b[AB]\b", help_text["placesDesign"]) != ["A", "B"] or "JSON" not in help_text["placesNote"]:
        raise ValueError(f"{code}: missing Places-72 condition or output constraint")
    for field, expected in (("placesAll", [216]), ("placesNote", [2025]),
                            ("anchorAll", [360]), ("anchorSlice", [12]),
                            ("smallWarning", [5]), ("wilsonNote", [95]),
                            ("shortSet", [3]), ("mediumSet", [6]), ("mapError", [3, 128]),
                            ("nameError", [60]), ("archiveNote", [48])):
        if _numbers(help_text[field]) != expected:
            raise ValueError(f"{code}: changed guided-test count in {field}")
    if (_numbers(help_text["relayNote"]) != [0, 8, 12, 48] or "Q8_0" not in help_text["relayNote"]
            or "JSON" not in help_text["relayNote"] or "JSON" not in help_text["formatHelp"]):
        raise ValueError(f"{code}: missing method or sample counts")
    for term in ("id,label,value,unit", "prompt_sha256", "workspace.json", "Web Crypto"):
        if sum(v.count(term) for v in ui.values()) != 1:
            raise ValueError(f"{code}: missing or repeated {term}")
    for key, fields in (
        ("replay", {"invalid": ("answer", "null"), "format": ("JSON",), "constrained": ("JSON",),
                    "constrainedNote": ("JSON",), "sizeNote": ("Qwen2.5", "JSON", "Q8_0")}),
        ("web", {"signalNote": ("SmolLM3",),
                 "public": ("GitHub",), "draft": ("GitHub",), "privacy": ("GitHub",),
                 "support": ("GitHub",)}),
    ):
        for field, terms in fields.items():
            if not all(token in groups[key][field] for token in terms):
                raise ValueError(f"{code}: missing technical term in {field}")
    if re.findall(r"[A-Z]{3}-\d+", replay["brief"]) != ["SVP-861", "SVP-672"]:
        raise ValueError(f"{code}: changed pressure selectors")
    if _numbers(replay["pairs"]) != [48] or _numbers(replay["chooseCase"]) != [48]:
        raise ValueError(f"{code}: incorrect study size")
    # Japanese uses an explicit digit for the zero exact replies in this stratum.
    counts = _numbers(web["signalNote"].replace("SmolLM3", ""))
    if counts != ([0, 16, 32] if code == "ja" else [16, 32]):
        raise ValueError(f"{code}: incorrect fixed-structure counts")


def inventory():
    ui, replay, web = interface(), recording.labels(), hosted.labels()
    guided = guide.labels()
    result = {}
    for code in LANGUAGES:
        specific = {k: v for k, v in web[code].items() if k not in recording.REUSE}
        specific["support"] = SUPPORT[code]
        groups = dict(interface=ui[code], replay=replay[code], web=specific,
                      guide=dict(guided[code], trialExample=REMINDERS[code]))
        check_terms(code, groups)
        result[code] = groups
    return result


def revision(code, groups):
    return digest(encoded([CATALOG[code], ALTERNATE[code], groups]))
