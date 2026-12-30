"""Cross two equivalent wordings with two orders without changing the model-facing ID."""
from __future__ import annotations

from dataclasses import replace
from itertools import product

from veritas.languages import _differences
from veritas.protocol import Requests, digest, encoded
from .catalog import instructions
from .engine import MAX_PACKET, Project


MODES = ("stress", "stress-six", "stress-all")
ALTERNATE = {
    "cs": "Najdi v tabulce hodnotu pro název „{label}“ a ID {id}.",
    "de": "Finde in der Tabelle den Wert für die Bezeichnung „{label}“ und die ID {id}.",
    "en": "Find the value in the table for the label “{label}” and ID {id}.",
    "es": "Busca en la tabla el valor para el nombre «{label}» y el ID {id}.",
    "fr": "Trouve dans le tableau la valeur pour le libellé « {label} » et l’identifiant {id}.",
    "pt": "Encontre na tabela o valor para o nome “{label}” e o ID {id}.",
    "ru": "Найдите в таблице значение для названия «{label}» и идентификатора {id}.",
    "zh": "请在表中查找名称为“{label}”、编号为 {id} 的条目对应的数值。",
    "ja": "表から、名称が「{label}」で ID が {id} の項目の値を求めてください。",
    "hi": "तालिका में “{label}” नाम और {id} आईडी के लिए मान खोजें।",
    "bn": "সারণিতে “{label}” নাম এবং {id} আইডির জন্য মানটি খুঁজুন।",
    "id": "Cari nilai dalam tabel untuk nama “{label}” dan ID {id}.",
    "ar": "ابحث في الجدول عن القيمة الخاصة بالاسم «{label}» والمعرّف {id}.",
    "ur": "جدول میں نام «{label}» اور آئی ڈی {id} کے لیے درج قدر تلاش کریں۔",
}


def expand(base: Project) -> Project:
    """The variant ID is a transport key. Only the stable echo appears in the prompt."""
    if len(base.codes) != 1 or base.track != "text" or base.prompts != "match":
        raise ValueError("use one language with matched text prompts")
    code, = base.codes
    intro = instructions(code, "text")
    cases, requests = [], []
    size = 0
    if len(encoded(base.rows)) * len(base.cases) * 4 > MAX_PACKET:
        raise ValueError("stability test exceeds 32 MiB, use fewer cases or rows")
    echoes = set()
    for c in base.cases:
        echo = "r-" + c["id"][2:12]
        if echo in echoes or "variant" in c:
            raise ValueError("ambiguous selector identity")
        echoes.add(echo)
        alt = ALTERNATE[code].format(**c["query"])
        if alt == c["question"]:
            raise ValueError("expected a separate wording")
        for variant in range(4):
            rows = base.rows[::-1] if variant & 1 else base.rows
            text = alt if variant & 2 else c["question"]
            q = dict(doc=c["doc"], lang=code, id=echo, question=text)
            body = dict(document=c["doc"], questions=[q], rows=rows)
            prompt = intro + "\n" + encoded(body).decode() + "\n"
            checksum = digest(prompt.encode())
            ticket = "v-" + checksum[:32]
            requests.append(dict(id=ticket, prompt_sha256=checksum, prompt=prompt))
            size += len(encoded(requests[-1])) + 1
            if size > MAX_PACKET:
                raise ValueError("stability test exceeds 32 MiB, use fewer cases or rows")
            suffix = f"/{variant}"
            pair = c["gold"]["pair"]
            gold = dict(c["gold"], id=ticket, pair=pair + suffix if pair else None)
            cases.append(dict(c, question=text, id=ticket, gold=gold, echo=echo, selector=c["group"],
                              variant=variant, group=c["group"] + suffix))
    return replace(base, cases=sorted(cases, key=lambda item: item["id"]), packet=Requests.create(requests))


def summarize(cases: list[dict], items: dict) -> dict:
    """Pass changes include every attempt. Field changes require two parsed replies."""
    groups = {}
    for case in cases:
        row = groups.setdefault(case["selector"], {})
        if case["variant"] in row:
            raise ValueError("repeated variant")
        row[case["variant"]] = items[case["id"]]
    if not groups or any(set(row) != {0, 1, 2, 3} for row in groups.values()):
        raise ValueError("incomplete stability groups")
    n = [sum(x["passed"] for x in row.values()) for row in groups.values()]
    stats = dict(groups=len(n), all_passed=n.count(4), none_passed=n.count(0),
                 mixed=len(n) - n.count(0) - n.count(4))
    for axis, pairs in (("order", ((0, 1), (2, 3))), ("wording", ((0, 2), (1, 3)))):
        counts = dict(total=2 * len(n), losses=0, gains=0, comparable=0, changed=0)
        for group, (left, right) in product(groups.values(), pairs):
            a, b = group[left], group[right]
            counts["losses"] += int(a["passed"] and not b["passed"])
            counts["gains"] += int(not a["passed"] and b["passed"])
            if not (a["failure"] or b["failure"]):
                counts["comparable"] += 1
                counts["changed"] += int(bool(_differences(a["prediction"], b["prediction"])))
        stats[axis] = counts
    return stats
