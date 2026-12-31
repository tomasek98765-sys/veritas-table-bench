"""Prepare two static web pages for review in a new directory. No deployment or remote access."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools.world import anchor, board, page, places, recording
from veritas.cli import _new_output
from veritas.studio import webpage
from veritas.studio.contracts import check

HERE = Path(__file__).parent
CLASSIC = "cf7d3186be8ec0fbf6a93f5c08b8fcba3b3526a6e0e2005de28f966799105065"
LINKS = {
    "en": ["Latest download", "Three questions in Veritas 1.9"],
    "cs": ["Stáhnout poslední vydání", "Tři otázky ve Veritas 1.9"],
    "de": ["Neueste Version herunterladen", "Drei Fragen in Veritas 1.9"],
    "es": ["Descargar la última versión", "Tres preguntas en Veritas 1.9"],
    "fr": ["Télécharger la dernière version", "Trois questions dans Veritas 1.9"],
    "pt": ["Baixar a última versão", "Três perguntas no Veritas 1.9"],
    "ru": ["Скачать последнюю версию", "Три вопроса в Veritas 1.9"],
    "zh": ["下载最新版", "在 Veritas 1.9 中试答三道题"],
    "ja": ["最新版をダウンロード", "Veritas 1.9 で 3 問に挑戦"],
    "hi": ["नवीनतम संस्करण डाउनलोड करें", "Veritas 1.9 के तीन सवाल"],
    "bn": ["সর্বশেষ সংস্করণ ডাউনলোড করুন", "Veritas 1.9-এ তিনটি প্রশ্ন"],
    "id": ["Unduh versi terbaru", "Tiga pertanyaan di Veritas 1.9"],
    "ar": ["تنزيل أحدث إصدار", "ثلاثة أسئلة في Veritas 1.9"],
    "ur": ["تازہ ترین ورژن ڈاؤن لوڈ کریں", "Veritas 1.9 کے تین سوالات"],
}


def options():
    def ids(prefix, total):
        return [f"{prefix}{n:02}" for n in range(1, total+1)]

    tables = [*anchor.TABLES, *places.TABLES]
    return {
        "languages": list(webpage.LOCALES), "evidence": ids("e", 13)+ids("p", 9),
        "view": ["single", "compare", "check"], "models": ["1"], "study": list(board.GROUPS),
        "try": ["1"], "replay": list(recording.CASES), "model": [*recording.JOURNALS, "own"],
        "guide": ["1", "trial", "anchor", "places", "relay", "matched", "constrained"],
        "reader": [*anchor.ROUTES.values(), *places.ROUTES.values()], "set": ["en", "cs"], "table": tables,
        "case": [*recording.CASES, *ids("r",48), *(i for t in tables for i in ids(t[0],12) if t[0] != "s")],
    }


def hosted():
    check(LINKS.keys() == webpage.LOCALES.keys(), "missing web navigation")
    payload = json.dumps(dict(options=options(), links=LINKS), ensure_ascii=False, separators=(",", ":"))
    script, css = webpage.assets()
    js = "\n".join([script, "const SiteData=" + payload + ";",
                    (HERE/"shortcuts.js").read_text(encoding="utf-8"),
                    (HERE/"hosted.js").read_text(encoding="utf-8")])
    return webpage.document(js, css + "\n" + (HERE/"hosted.css").read_text(encoding="utf-8"))


def pages():
    classic = page.page(hosted=True)
    check(sha256(classic).hexdigest() == CLASSIC, "the archived 1.9 live demo changed")
    return {"index.html": hosted(), "classic.html": classic}


def stage(out):
    contents = pages()
    with _new_output(out.absolute()) as directory:
        for name, body in contents.items():
            (directory/name).write_bytes(body)
    return {name: sha256(body).hexdigest() for name, body in contents.items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("out", type=Path, help="new directory for the two review files")
    print(json.dumps(stage(cli.parse_args().out), indent=2))
