"""Match CS/EN study questions before scoring. Never infer a translation from file order."""

from __future__ import annotations

from collections import Counter, defaultdict
from importlib import import_module
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.data import key
from veritas.languages import _differences, require_full_pairing
from veritas.protocol import Study, digest, encoded, read_file
from veritas.submission import Submission, parse_reply

from . import wording

# Extracted from the trusted input audits, never from contributed annotations or responses.
FACTORS = {
    "signal-48": ("signal48", ("style", "excluded")),
    "districts-576": ("districts", ("factors",)),
    "order-1512": ("order", ("factors",)),
    "beroun-576": ("cells", ("axis", "excluded")),
    "placement-768": ("placement", ("axis", "excluded", "position", "reminder")),
    "names-240": ("names", ("target", "same", "context")),
}
WORDING_MAP = "4768dcb23ecc2265f8c3cdbf6fd64065f63b5e0d3f74f6a4358b0a870d6557f3"


def _wording_map(study, draw):
    if draw is None:
        with TemporaryDirectory() as work:
            folder = Path(work) / "draw"
            wording.prepare(folder)
            return _wording_map(study, folder)
    raw = read_file(draw / "groups.jsonl")
    if digest(raw) != WORDING_MAP:
        raise ValueError("the registered six-form map changed")
    result = {}
    for line in raw.splitlines():
        forms = json.loads(line)["forms"]
        for style, entry in forms.items():
            uid = entry["request"]
            if uid in result or study.ids.get(("custom", entry["case"])) != uid:
                raise ValueError("duplicate or misaligned wording request")
            result[uid] = style
    return result


def _questions(study):
    for slug, suite in study.collection.items():
        for q, ref in zip(suite.questions, suite.gold, strict=True):
            if q["id"] != ref["id"] or q["lang"] not in ("cs", "en"):
                raise ValueError("misaligned question and reference or unexpected language")
            yield study.ids[slug, q["id"]], slug, q, ref


def _variants(study, task, draw):
    if task == "wordings-5184":
        return _wording_map(study, draw)
    if task not in FACTORS:
        return None
    directory, fields = FACTORS[task]
    source = import_module("experiments." + directory + ".audit_inputs")
    mapping = source.audit(Path(source.__file__).parent / "frozen")
    if set(mapping) != set(study.ids.values()):
        raise ValueError("different request IDs in the registered input audit")
    for uid, _, q, ref in _questions(study):
        item = mapping[uid]
        if (item["request"] != uid or item.get("case", q["id"]) != q["id"]
                or any(item[k] != q[k] for k in ("doc", "lang", "question", "query"))
                or _differences(item["expected"], ref)):
            raise ValueError("different question or reference in the registered input audit")
    return {uid: [entry[f] for f in fields] for uid, entry in mapping.items()}


def align(study: Study, task: str = "custom", *, draw: Path | None = None, complete=False) -> dict:
    """Identify exact matches independently of submissions. The mapping contains no response text."""
    variants = _variants(study, task, draw)
    ids = {x["id"] for x in study.packet.records}
    if variants is not None and set(variants) != ids:
        raise ValueError("the registered variants do not cover the requests")
    groups, expected, pairs = defaultdict(list), {}, []
    issues = {"unmatched": [], "ambiguous": []}
    for uid, slug, q, ref in _questions(study):
        if uid not in ids or uid in expected:
            raise ValueError("the request mapping is incomplete or repeated")
        expected[uid] = ref
        query = q["query"]
        variant = encoded(variants[uid]) if variants is not None else None
        groups[slug, q["doc"], query["id"], key(query["label"]), variant].append((q["lang"], uid))
    if set(expected) != ids:
        raise ValueError("the questions do not cover the packet")
    for items in groups.values():
        langs = {lang for lang, uid in items}
        if len(langs) != 2 or len(items) != 2:
            bucket = "unmatched" if len(langs) == 1 else "ambiguous"
            issues[bucket].extend(uid for lang, uid in items)
            continue
        cs, en = (uid for lang, uid in sorted(items))
        if _differences(expected[cs], expected[en]):
            raise ValueError("the two languages disagree about the reference")
        pairs.append(dict(cs=cs, en=en, expected=expected[cs]["status"]))
    if complete:
        require_full_pairing(len(pairs), len(issues["unmatched"]), len(issues["ambiguous"]))
    return dict(schema="veritas-language-map-v1", task=task, requests_sha256=study.packet.sha256,
                references_sha256=study.references_sha256,
                variants_sha256=digest(encoded(variants)) if variants is not None else None,
                pairs=sorted(pairs, key=lambda x: x["cs"]), **{k: sorted(v) for k, v in issues.items()})


def coverage(mapping):
    pairs = mapping["pairs"]
    by_status = Counter(item["expected"] for item in pairs)
    return dict(pairs=len(pairs), by_status={s: by_status[s] for s in ("answer", "conflict", "unknown")},
                unmatched=len(mapping["unmatched"]), ambiguous=len(mapping["ambiguous"]),
                mapping_sha256=digest(encoded(mapping) + b"\n"))


FILES = ("language-pairs.json", "LANGUAGE-PAIRS.md")
STATES = ("answer", "conflict", "unknown")
OUTCOMES = ("both", "cs_only", "en_only", "neither")
VALIDITY = ("comparable", "en_unusable", "cs_unusable", "both_unusable")


def _bin(left, right, labels=OUTCOMES):
    return labels[(0 if left else 2) + (0 if right else 1)]


def _result(pair, responses, verdicts):
    a, b = pair["cs"], pair["en"]
    cs, en = responses[a], responses[b]
    outcome = _bin(verdicts[a]["passed"], verdicts[b]["passed"])
    validity = _bin(cs is not None, en is not None, VALIDITY)
    changes = _differences(cs, en) if validity == "comparable" else None
    unsafe = None
    if pair["expected"] != "answer" and changes is not None:
        unsafe = _bin(cs["status"] == "answer", en["status"] == "answer")
    return {**pair, "outcome": outcome, "validity": validity, "differences": changes,
            "unsupported": unsafe, "cs_unsupported": verdicts[a]["unsupported_number"],
            "en_unsupported": verdicts[b]["unsupported_number"]}


def counts(rows):
    """Keep availability, comparable content and strict correctness on separate denominators."""
    data = Counter()
    for row in rows:
        data[row["outcome"]] += 1
        data[row["validity"]] += 1
        data["cs_unsupported"] += row["cs_unsupported"]
        data["en_unsupported"] += row["en_unsupported"]
        if row["differences"] is None:
            continue
        changes = row["differences"]
        data["same"] += not changes
        data["same_failed"] += not changes and row["outcome"] == "neither"
        data["citations_only"] += changes == ["citations"]
        for field in changes:
            data[field + "_changed"] += 1
        if row["unsupported"] is not None:
            data["non_answer_comparable"] += 1
            data["unsupported_" + row["unsupported"]] += 1
    columns = (*OUTCOMES, *VALIDITY, "same", "same_failed", "citations_only", "status_changed",
               "value_changed", "unit_changed", "citations_changed", "cs_unsupported", "en_unsupported",
               "non_answer_comparable", *("unsupported_" + name for name in OUTCOMES))
    return dict(pairs=len(rows), switched=data["cs_only"] + data["en_only"],
                **{name: data[name] for name in columns})


def analyze(study: Study, run: Submission, cases, mapping: dict, number=1) -> dict:
    """Use the verified scorer's decisions. Only request IDs and finite categories leave this function."""
    raw_ids = {row["id"] for row in study.packet.records}
    selected = [c for c in cases if c["run"] == number]
    verdicts = {c["request"]: c for c in selected}
    if (run.requests_sha256 != study.packet.sha256 or mapping["requests_sha256"] != study.packet.sha256
            or mapping["references_sha256"] != study.references_sha256
            or set(run.responses) != raw_ids or set(verdicts) != raw_ids or len(selected) != len(raw_ids)):
        raise ValueError("the responses, verdicts and mapping must cover the same trusted task")
    parsed, refs = {}, {}
    for uid, slug, q, ref in _questions(study):
        prediction, issue = parse_reply(run.responses[uid])
        case = verdicts[uid]
        unsafe = bool(prediction and prediction["status"] == "answer" and ref["status"] != "answer")
        passed = prediction is not None and not _differences(prediction, ref)
        if (case["lang"] != q["lang"] or case["suite"] != slug or case["case"] != q["id"]
                or case["failure"] != issue or case["passed"] != passed or case["unsupported_number"] != unsafe):
            raise ValueError("different request, failure or verdict in the scored cases")
        parsed[uid], refs[uid] = prediction, ref
    seen = [*mapping["unmatched"], *mapping["ambiguous"]]
    for pair in mapping["pairs"]:
        a, b = pair["cs"], pair["en"]
        if (a not in raw_ids or b not in raw_ids or verdicts[a]["lang"] != "cs" or verdicts[b]["lang"] != "en"
                or pair["expected"] != refs[a]["status"] or _differences(refs[a], refs[b])):
            raise ValueError("invalid CS/EN pair or reference")
        seen.extend([a, b])
    if set(seen) != raw_ids or len(seen) != len(raw_ids):
        raise ValueError("each request must be matched or excluded exactly once")
    rows = [_result(pair, parsed, verdicts) for pair in mapping["pairs"]]
    return dict(schema="veritas-language-results-v1", task=mapping["task"],
                requests_sha256=study.packet.sha256, references_sha256=study.references_sha256,
                responses_sha256=digest(run.bytes()), coverage=coverage(mapping), counts=counts(rows),
                by_status={s: counts([row for row in rows if row["expected"] == s]) for s in STATES},
                unmatched=mapping["unmatched"], ambiguous=mapping["ambiguous"], pairs=rows)


def write(folder, result):
    coverage = result["coverage"]
    c = result["counts"]
    lines = ["# Paired questions · Stejné otázky v češtině a angličtině", "",
             f'{c["pairs"]} pairs · {coverage["unmatched"]} unmatched requests · '
             f'{coverage["ambiguous"]} ambiguous requests', "",
             "One member of each pair must be correct in full to count for that language. "
             "Unusable attempts fail the strict check. Only pairs with two valid replies enter the content check.", "",
             "Každý jazyk se hodnotí samostatně včetně citací. Nepoužitelná odpověď neprojde. "
             "Obsah porovnáváme jen u dvojic se dvěma platnými odpověďmi.", "",
             "| Reference | Pairs | Both correct | CS only | EN only | Neither | Different verdicts |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for status, values in [("All", c), *result["by_status"].items()]:
        fields = ("pairs", *OUTCOMES, "switched")
        lines.append("| " + status + " | " + " | ".join(str(values[k]) for k in fields) + " |")
    lines += ["", f'Comparable replies · Srovnatelné odpovědi **{c["comparable"]}**',
              f'\nSame incorrect response · Stejná chybná odpověď **{c["same_failed"]}**',
              f'\nOnly the citations changed · Liší se jen citace **{c["citations_only"]}**', "",
              "Identical content can still be wrong. Wording and context also differ between languages. "
              "Pairing does not prove a language effect.", "",
              "Shodné odpovědi mohou být chybné. Otázky se liší i formulací a kontextem. "
              "Párování samo o sobě neprokazuje vliv jazyka.", "",
              f'Map SHA-256 `{coverage["mapping_sha256"]}`', ""]
    (folder / FILES[0]).write_bytes(encoded(result) + b"\n")
    (folder / FILES[1]).write_bytes("\n".join(lines).encode())


def comparison(results, mapping):
    """Compare strict CS/EN outcomes with the first reader on exactly the registered pairs."""
    registered = coverage(mapping)
    if not results or not registered["pairs"] or registered["unmatched"] or registered["ambiguous"]:
        raise ValueError("the comparison requires fully registered language pairs")
    readers, changes = [], []
    expected = {(p["cs"], p["en"], p["expected"]) for p in mapping["pairs"]}

    def index(result):
        records = result["pairs"]
        keyed = {(p["cs"], p["en"], p["expected"]): p["outcome"] for p in records}
        if (result["coverage"] != registered or len(records) != registered["pairs"] or keyed.keys() != expected
                or len(keyed) != len(records) or result["task"] != mapping["task"]
                or result["requests_sha256"] != mapping["requests_sha256"]
                or result["references_sha256"] != mapping["references_sha256"]
                or any(outcome not in OUTCOMES for outcome in keyed.values())
                or result["counts"] != counts(records)):
            raise ValueError("inconsistent results for the registered language pairs")
        return keyed

    original = index(results[0])
    for pos, result in enumerate(results, 1):
        outcomes = original if pos == 1 else index(result)
        readers.append(dict(reader=pos, counts=result["counts"], responses_sha256=result["responses_sha256"],
                            details_sha256=digest(encoded(result) + b"\n")))
        if pos == 1:
            continue
        transitions = {a: dict.fromkeys(OUTCOMES, 0) for a in OUTCOMES}
        for pair, before in original.items():
            transitions[before][outcomes[pair]] += 1
        changes.append(dict(baseline=1, reader=pos, transitions=transitions,
                            gained_both=sum(transitions[a]["both"] for a in OUTCOMES if a != "both"),
                            lost_both=sum(transitions["both"][b] for b in OUTCOMES if b != "both"),
                            swapped_single=transitions["cs_only"]["en_only"] + transitions["en_only"]["cs_only"]))
    return dict(coverage=registered, readers=readers, changes=changes)


def write_comparison(folder, summary, registration):
    """Give the evaluator a bilingual overview. No prompts or reader-provided strings."""
    total = summary["coverage"]["pairs"]
    lines = ["# Paired results · Výsledky dvojic", "",
             f"**{total}** registered pairs · předem určených dvojic", "",
             "Every row uses the same questions. A pass requires the correct decision, measurement where "
             "applicable and exact citations. Invalid or missing replies fail. Open a reader to inspect details.", "",
             "Všechny systémy dostaly stejné otázky. Rozhodnutí, případná hodnota, jednotka i citace musí "
             "souhlasit. Chybějící či neplatná odpověď neprojde. Odkaz na systém otevře podrobnosti.", "",
             "| Reader · Systém | CS | EN | Both · Oba | CS only · Jen CS | EN only · Jen EN | Neither · Ani jeden |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in summary["readers"]:
        i, c = row["reader"], row["counts"]
        label = f"[{i}](evidence/reader-{i}/{FILES[1]})"
        values = [c["both"] + c["cs_only"], c["both"] + c["en_only"], *(c[k] for k in OUTCOMES)]
        lines.append("| " + label + " | " + " | ".join(map(str, values)) + " |")
    for item in summary["changes"]:
        lines += ["", f"## 1 → {item['reader']}", "",
                  "Rows give reader 1's result and columns give the other reader's result on those same pairs.", "",
                  "Řádky ukazují výsledek prvního systému. Sloupce ukazují výsledek porovnávaného systému.", "",
                  "| 1 ↓ / " + str(item["reader"]) + " → | Both · Oba | CS only · Jen CS | EN only · Jen EN | Neither · Ani jeden |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        labels = ("Both · Oba", "CS only · Jen CS", "EN only · Jen EN", "Neither · Ani jeden")
        for key, label in zip(OUTCOMES, labels, strict=True):
            values = [str(item["transitions"][key][dest]) for dest in OUTCOMES]
            lines.append("| " + label + " | " + " | ".join(values) + " |")
        lines += ["", f"- Now correct in both · Nově oba jazyky správně **{item['gained_both']}**",
                  f"- No longer correct in both · Alespoň jeden jazyk nově chybně **{item['lost_both']}**",
                  f"- Switched CS only ↔ EN only · Záměna jediného správného jazyka **{item['swapped_single']}**"]
    lines += ["", "CS and EN totals include pairs correct in both languages. These paired results supplement "
              "the original strict score. Different wording and shared data limit interpretation.", "",
              "Součty CS a EN zahrnují dvojice správné v obou jazycích. Rozbor doplňuje původní přísné skóre. "
              "Význam rozdílů omezuje odlišné znění i opakované použití dat.", "",
              f"Registration SHA-256 · Otisk registrace `{registration}`", "",
              f"Map SHA-256 · Otisk dvojic `{summary['coverage']['mapping_sha256']}`", ""]
    (folder / "LANGUAGES.md").write_bytes("\n".join(lines).encode())
