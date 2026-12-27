"""Build the localized, script-free README replay from the archived Districts example."""
from __future__ import annotations

import argparse
from html import escape
import json
from zipfile import ZipFile

from veritas.protocol import digest, read_file
from veritas.world import LANGUAGES
from veritas.world.catalog import CATALOG
from .hosted import labels
from .portable import ROOT

OUT = ROOT / "docs/demo/replay"
CASE = "q-d2406e49703fd68204c00cbe"
SOURCE = ROOT / "experiments/districts"
# Short captions reflect the two rows shown in the guides. The original prompt is Czech.
CAPTIONS = {
    "cs": ("Sokolov, vynech Cheb", "43,2 roku"),
    "de": ("Sokolov, Cheb auslassen", "43,2 Jahre"),
    "en": ("Sokolov, ignore Cheb", "43.2 years"),
    "es": ("Sokolov, omite Cheb", "43,2 años"),
    "fr": ("Sokolov, exclure Cheb", "43,2 ans"),
    "pt": ("Sokolov, ignore Cheb", "43,2 anos"),
    "ru": ("Sokolov, исключи Cheb", "43,2 года"),
    "zh": ("查询 Sokolov，忽略 Cheb", "43.2 岁"),
    "ja": ("Sokolov について、Cheb は除外", "43.2 歳"),
    "hi": ("Sokolov, Cheb को छोड़ दें", "43.2 वर्ष"),
    "bn": ("Sokolov, Cheb বাদ দিন", "৪৩.২ বছর"),
    "id": ("Sokolov, abaikan Cheb", "43,2 tahun"),
    "ar": ("عن Sokolov مع استبعاد Cheb", "43.2 سنة"),
    "ur": ("ضلع Sokolov، ضلع Cheb کو چھوڑ دیں", "43.2 سال"),
}


def verify_example() -> None:
    with ZipFile(SOURCE / "frozen/Districts-576.zip") as archive:
        path, = [name for name in archive.namelist() if name.endswith("/requests.jsonl")]
        request, = [r for r in map(json.loads, archive.read(path).splitlines()) if r["id"] == CASE]
    payload = json.loads(request["prompt"].splitlines()[-1])
    question, = payload["questions"]
    rows = {r["id"]: r for r in payload["rows"]}
    if (question["lang"] != "cs" or "„Sokolov“ (kód CZ0413)" not in question["question"]
            or not question["question"].endswith(" Okres „Cheb“ (CZ0411) vynech.")):
        raise ValueError("the question changed")
    for key, name in (("CZ0413", "Sokolov"), ("CZ0411", "Cheb")):
        row = rows[key]
        if (row["label"], row["value"], row["unit"]) != (name, "43.2", "years"):
            raise ValueError("the source rows changed")
    for model in ("window", "gru"):
        data = read_file(SOURCE / "original" / model / "responses.jsonl")
        response, = [r for r in map(json.loads, data.splitlines()) if r["id"] == CASE]
        if (response["prompt_sha256"] != digest(request["prompt"].encode())
                or response["outcome"] != "response" or json.loads(response["output"]) != dict(
                    id=CASE, status="answer", citations=["CZ0411"], value="43.2", unit="years")):
            raise ValueError(f"{model} reply differs from this illustration")


def alternative(code: str, words: dict) -> str:
    prompt, answer = CAPTIONS[code]
    return (f"{prompt}. Window + GRU → {answer} · Cheb (CZ0411). "
            f"{words['wrongRow']} · Sokolov (CZ0413).")


MOTION = """  @media (prefers-reduced-motion:no-preference) {
    .response {animation:respond 10s both}
    .match {animation:match 10s both}
    .citation {animation:trace 10s both}
    .error {animation:check 10s both}
    .decision {animation:finish 10s both}
  }
  @keyframes respond {0%,15%{opacity:0} 21%,100%{opacity:1}}
  @keyframes match {0%,31%{opacity:0} 37%,100%{opacity:1}}
  @keyframes trace {0%,48%{stroke-dashoffset:140;opacity:0} 50%{opacity:1} 62%,100%{stroke-dashoffset:0}}
  @keyframes check {0%,62%{opacity:0} 68%,100%{opacity:1}}
  @keyframes finish {0%,76%{opacity:0} 85%,100%{opacity:1}}
"""


def replay(code: str, words: dict, *, animate: bool = True) -> bytes:
    prompt, answer = map(escape, CAPTIONS[code])
    number = answer.split()[0]
    direction = CATALOG[code]["dir"]
    title = escape(words["wrongRow"])
    alt = escape(alternative(code, words))
    # An external SVG can have its own media preferences. The README selects the still
    # file in the parent document, so that variant must contain no animation rules.
    motion = MOTION if animate else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="340" viewBox="0 0 800 340"
     lang="{code}" role="img" aria-labelledby="title description">
<title id="title">{title}</title>
<desc id="description">{alt}</desc>
<style>
  text {{font:600 24px system-ui, 'Segoe UI', sans-serif;fill:#f4fffc;text-anchor:middle}}
  .label {{font-size:21px;fill:#b8d7d4}}
  .code {{font:600 23px ui-monospace, Consolas, monospace}}
  .title {{font-size:28px;font-weight:700}}
  .row {{fill:#1c4147}}
  .good {{fill:#7bf1bf}}
  .bad {{fill:#ffb493}}
  .trace {{fill:none;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}}
{motion}</style>
<rect width="800" height="340" rx="22" fill="#0e3036"/>
<rect x="27" y="21" width="40" height="40" rx="10" class="good"/>
<path d="M37 33h20M37 41h13M37 49h20" stroke="#0e3036" stroke-width="4" stroke-linecap="round"/>
<text x="345" y="51" class="title" direction="{direction}">{prompt}</text>
<text x="684" y="49" class="label">2024-01-01</text>
<rect x="27" y="85" width="424" height="72" rx="13" class="row"/>
<rect x="27" y="171" width="424" height="72" rx="13" class="row"/>
<rect x="508" y="85" width="265" height="158" rx="13" fill="#173c43"/>
<text x="641" y="119" class="label">Window + GRU</text>
<g class="match">
  <rect x="347" y="98" width="88" height="46" rx="10" fill="#236055"/>
  <rect x="347" y="184" width="88" height="46" rx="10" fill="#236055"/>
</g>
<text x="115" y="130">Sokolov</text><text x="260" y="129" class="code">CZ0413</text>
<text x="391" y="130">{number}</text>
<text x="115" y="216">Cheb</text><text x="260" y="215" class="code">CZ0411</text>
<text x="391" y="216">{number}</text>
<g class="response">
  <text x="662" y="165" direction="{direction}">{answer}</text>
  <text x="662" y="215" class="code">CZ0411</text>
</g>
<g class="match">
  <circle cx="548" cy="156" r="15" class="good"/>
  <path d="M540 156l5 5 10-11" class="trace" stroke="#0e3036"/>
</g>
<path d="M532 207h-74m13-12-13 12 13 12" class="trace citation" stroke="#ffb493" stroke-dasharray="140"/>
<g class="error">
  <rect x="27" y="85" width="424" height="72" rx="13" class="trace" stroke="#7bf1bf"/>
  <rect x="27" y="171" width="424" height="72" rx="13" class="trace" stroke="#ffb493"/>
  <path d="M209 228h102" stroke="#ffb493" class="trace"/>
  <circle cx="548" cy="207" r="15" class="bad"/>
  <path d="M542 201l12 12m0-12-12 12" class="trace" stroke="#0e3036"/>
</g>
<path d="M27 263H773" stroke="#36565b"/>
<text x="400" y="312" class="title decision" direction="{direction}">{title}</text>
</svg>
""".encode()


def files() -> dict:
    verify_example()
    if set(CAPTIONS) != set(LANGUAGES):
        raise ValueError("missing replay language")
    copy = labels()
    assets = {}
    for code in LANGUAGES:
        assets[OUT / f"{code}.svg"] = replay(code, copy[code])
        assets[OUT / "still" / f"{code}.svg"] = replay(code, copy[code], animate=False)
    return assets


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--write", action="store_true", help="rebuild the 14 animations and their still frames")
    args = parser.parse_args()
    pages = files()
    if args.write:
        for path, content in pages.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if set(OUT.rglob("*.svg")) != set(pages) or any(read_file(k) != v for k, v in pages.items()):
        raise SystemExit("README replay differs from the archived case or the localized captions")
    print(f"Checked {len(LANGUAGES)} README animations and still frames against both original replies.")


if __name__ == "__main__":
    main()
