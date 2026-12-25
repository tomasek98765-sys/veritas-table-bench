"""Render an offline review sheet from the public projection alone."""

from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from string import Template

from veritas.protocol import encoded


def _source(name):
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


def _hash(text):
    return b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii")


def render(task, lang="en", *, practice=False):
    if lang not in ("en", "cs"):
        raise ValueError("use cs or en")
    style = _source("key_sheet.css")
    script = _source("key_inputs.js") + "\n" + _source("key_sheet.js")
    # Keep user text inert, including HTML end tags and template-like strings.
    data = encoded(task).decode().replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    page = Template(_source("key_sheet.html")).substitute(
        lang=lang, practice=int(practice), title="Kontrola zadání" if lang == "cs" else "Question review",
        data=data, style=style, script=script, style_hash=_hash(style), script_hash=_hash(script))
    return page.encode("utf-8")
