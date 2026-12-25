"""Retrospective citation sensitivity on the eight archived reader pairs. No inference."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import criteria_plot
from experiments.agreement import verify as historical
from experiments.districts import audit as districts
from experiments.filters import audit as filters
from experiments.order import audit as order
from tools import compare_checks as compare, review_run
from tools.audit_citations import require
from veritas import study_plan
from veritas.cli import _new_output
from veritas.protocol import digest, encoded, read_file
from veritas.study_metrics import score
from veritas.submission import Submission

LATER = {"Filters-756": filters, "Order-1512": order}
ARCHIVES = ("Districts-576", "Signal-48", *LATER, "Territories-80", "Tables-576", "Depots-864", "Wordings-5184")
NEURAL = frozenset(ARCHIVES[:4])
MANIFEST = "42f17d2011d54e7d353861ef2b522a116511896b7349321415c5a13798efa646"


def inputs(name, work):
    """Keep the original exposure and chronology attached to the original submissions."""
    if name not in LATER:
        study, runs = historical.inputs(name, work)
        cases = historical.archive(name, study, runs)
        return study, runs, cases
    archive = LATER[name]
    study, checks = review_run.companion_inputs(name.lower())
    original = archive.ROOT / "original"
    keys = ("window", "gru")
    runs = [Submission.load(study.packet, original / key) for key in keys]
    for key, run in zip(keys, runs, strict=True):
        require(digest(run.bytes()) == archive.OUTPUTS[key] and run.system["date"] == "2026-12-25",
                "different archived response or collection date")
    folder = archive.ROOT / "frozen"
    pins = json.loads(read_file(folder / "pins.json"))
    study_plan.verify(folder / "plan.json", pins["plan"], study, checks, 2 if name == "Order-1512" else None, runs)
    _, cases = score(study, runs)
    return study, runs, cases


def _district_grade(raw, uid, expected):
    """Second implementation restricted to the exact, pinned Districts transcripts."""
    row = json.loads(raw)
    require(row["id"] == uid and set(row) == {"id", "status", "value", "unit", "citations"}
            and isinstance(row["citations"], list) and "\n" not in raw and "\r" not in raw,
            "unexpected Districts reply structure")
    # These transcripts use the reference strings verbatim for a correct measurement.
    # This equality check is specific to these files, not a generic decimal parser.
    if any(row[key] != expected[key] for key in ("status", "value", "unit")):
        return "failed"
    ids = row["citations"]
    if len(set(ids)) != len(ids):
        require(row["status"] == "conflict", "unexpected repeated citation")
        return "citation_format"
    require(row["status"] != "unknown" or not ids, "unexpected missing-term citation")
    return "exact" if sorted(ids) == sorted(expected["citations"]) else "citation_set"


def district_subsets(rows):
    """Delete each matched pair as targets. Their rows stay in all visible tables."""
    cases = districts.audit(districts.ROOT / "frozen")
    require(len(rows) == len(cases) == 576 and {row["request"] for row in rows} == set(cases),
            "different Districts requests")
    for pos, (side, model) in enumerate((("first", "window"), ("second", "gru")), 1):
        texts = districts.transcripts(model, cases, pos)
        for row in rows:
            uid = row["request"]
            case = cases[uid]
            require(row[side] == _district_grade(texts[uid], uid, case["expected"])
                    and row["lang"] == case["lang"] and row["expected"] == case["expected"]["status"],
                    "independent check differs for " + uid)

    def value(row, key):
        return cases[row["request"]]["factors"][key]

    def by(key):
        return {str(k): compare.paired([r for r in rows if value(r, key) == k])
                for k in sorted({value(r, key) for r in rows})}

    require(Counter(value(row, "match") for row in rows) == {i: 48 for i in range(1, 13)},
            "unexpected matched-pair design")
    blocks = {str(i): compare.paired([r for r in rows if value(r, "match") != i]) for i in range(1, 13)}
    return dict(style=by("style"), year=by("year"), tied=by("tied"), leave_one_pair_out=blocks)


def entry(name, dest):
    with TemporaryDirectory() as work:
        study, runs, cases = inputs(name, Path(work))
        folder = dest / name
        folder.mkdir()
        report = compare.write(folder, study, runs, cases)
        if name == "Districts-576":
            rows = [json.loads(line) for line in read_file(folder / "pairs.jsonl").splitlines()]
            subsets = district_subsets(rows)
            (folder / "subsets.json").write_bytes(encoded(subsets) + b"\n")
        return report


def markdown(data, subsets):
    lines = ["# Citation sensitivity / Vliv kontroly citací", "",
             "Exploratory analysis of saved first replies. Only the exact check determines the benchmark score.",
             "Each cell gives the first and second pass counts over the same n. The tasks overlap. Do not pool them.",
             "", "Dodatečný rozbor prvních odpovědí. Pro skóre je závazná přesná shoda.",
             "V buňce je počet úspěchů prvního a druhého systému ze stejných n otázek. Sady se překrývají. Nesčítej je.",
             "", "| Task / Sada | A · B | n | Exact / Přesně | Valid format / Platný formát | Ignore citations / Bez citací |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for name in ARCHIVES:
        group = data[name]["all"]
        names = "Window · GRU" if name in NEURAL else "Bayes · Tree"
        scores = [f"{group[key]['first']} · {group[key]['second']}" for key in compare.RULES]
        lines.append(f"| [{name}]({name}/CHECKS.md) | {names} | {group['total']} | " + " | ".join(scores) + " |")
    lines += ["", "## Districts-576", "",
              "Each row below omits the 48 questions targeting one district pair. The source tables are unchanged.",
              "A − B counts passes for Window minus passes for GRU. These are sensitivity checks, not independent samples.",
              "", "Každý řádek vynechává 48 otázek k jedné dvojici okresů. Zdrojové tabulky zůstávají stejné.",
              "Rozdíl A − B je počet úspěchů Window po odečtení úspěchů GRU. Přepočty nejsou nezávislé vzorky.", "",
              "| Omitted pair / Vynechaná dvojice | n | Exact / Přesně | Valid / Platný formát | Ignore / Bez citací |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for pair, row in sorted(subsets["leave_one_pair_out"].items(), key=lambda item: int(item[0])):
        values = [f"{row[rule]['first_minus_second']:+d}" for rule in compare.RULES]
        lines.append(f"| {pair} | {row['total']} | " + " | ".join(values) + " |")
    lines += ["", "### Wording, year and equal ages / Formulace, rok a shoda věku", "",
              "| Subset / Skupina | n | Exact / Přesně | Valid / Platný formát | Ignore / Bez citací |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for axis in ("style", "year", "tied"):
        for name, row in subsets[axis].items():
            values = [f"{row[rule]['first']} · {row[rule]['second']}" for rule in compare.RULES]
            lines.append(f"| {axis} · {name} | {row['total']} | " + " | ".join(values) + " |")
    return ("\n".join(lines) + "\n").encode()


def verify(out):
    require(not out.resolve().is_relative_to(historical.PROJECT / "experiments")
            and not out.resolve().is_relative_to(historical.PROJECT / "examples"),
            "use an output folder outside the archives")
    with _new_output(out) as dest:
        results = {}
        for name in ARCHIVES:
            results[name] = entry(name, dest)
            all_rows = results[name]["all"]
            print(name, *(f"{all_rows[k]['first']}/{all_rows[k]['second']}" for k in compare.RULES), flush=True)
        criteria_plot.check(results["Districts-576"], historical.PROJECT / "docs/demo")
        subsets = json.loads(read_file(dest / "Districts-576" / "subsets.json"))
        (dest / "SUMMARY.md").write_bytes(markdown(results, subsets))
        inventory = b"".join((digest(read_file(path)) + "  " + path.relative_to(dest).as_posix() + "\n").encode()
                             for path in sorted(dest.rglob("*"), key=lambda p: p.relative_to(dest).as_posix())
                             if path.is_file())
        require(digest(inventory) == MANIFEST, "different paired records, charts or counts")
        (dest / "SHA256SUMS").write_bytes(inventory)
        print("SHA256SUMS", digest(inventory))
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--out", type=Path, required=True)
    verify(cli.parse_args().out)
