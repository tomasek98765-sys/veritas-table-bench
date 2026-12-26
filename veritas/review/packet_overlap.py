"""Check a reader packet against prior tasks before collection. No answer key or model required."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.batches import is_link
from veritas.cli import _new_output
from veritas.protocol import digest, encoded

from . import packet_signatures as sig


def release_paths(root):
    if is_link(root) or not root.is_dir():
        raise ValueError("use the extracted explore/reader-tasks folder")
    files = {f.name for f in root.iterdir() if f.suffix.casefold() == ".zip"}
    if files != {name + ".zip" for name in sig.RELEASE}:
        raise ValueError("expected exactly the twelve named ZIP files in the Veritas collection")
    return [(name, root / (name + ".zip"), name) for name in sig.RELEASE]


def check(candidate, references, *, details=False, fail_on=()):
    """Summarize every comparison and count each candidate once per test in the union."""
    triggers = set(fail_on)
    if not triggers.issubset(sig.RULES):
        raise ValueError("unrecognized failure condition")
    union = sig.Index()
    items = {}
    for key, other in references:
        union.add(key, other)
        index = sig.Index()
        index.add(key, other)
        summary, _ = sig.compare(candidate, index)
        items[key] = dict(source=other.description(), comparison=summary)
    result, records = sig.compare(candidate, union, details=details)
    rules = [k for k in sig.RULES if k in triggers]
    triggered = [k for k in rules if result["matching_requests"][k]]
    body = b"".join(encoded(row) + b"\n" for row in records) if details else None
    data = dict(schema="veritas-reader-overlap-v1", candidate=candidate.description(),
                reference_order=list(items), references=items, union=union.description(), comparison=result,
                evidence_sha256=digest(body) if body is not None else None,
                fail_on=rules, triggered=triggered, human_review_required=True)
    return data, body


def markdown(data):
    count = data["candidate"]["count"]
    hits = data["comparison"]["matching_requests"]
    scope = data["union"]
    lines = ["# Reader packet comparison · Porovnání zadání", "",
             f"Candidate / Nová sada · **{count}**  ",
             f"Reference packets / Srovnávací sady · **{scope['packets']}**  ",
             f"Requests / Požadavky · {scope['count']}  ",
             f"Distinct prompts / Různé vstupy · {scope['distinct']['exact']}", "",
             f"Any match / Alespoň jedna shoda · **{hits['any']}/{count}**", "",
             "Every column counts requests in the candidate. A request can match several rules or packets. "
             "The union counts it once per rule. Do not add columns or packet rows.", "",
             "Každý sloupec počítá požadavky v nové sadě. Tentýž požadavek může vyhovět několika pravidlům "
             "nebo být ve více sadách. V souhrnu se pro každé pravidlo započte jednou. Sloupce ani řádky nesčítejte.", "",
             "| Packet / Sada | Exact | Ordered | Content | Question | Table | Row | Any |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key in [*data["reference_order"], None]:
        row = data["references"][key]["comparison"] if key else data["comparison"]
        values = " | ".join(str(row["matching_requests"][rule]) for rule in sig.RULES)
        lines.append(f"| {key or 'Union / Celkem'} | {values} |")
    lines += ["", "## Rules · Pravidla", "",
              "* **Exact** · Identical prompt bytes, including IDs. Stejné bajty zadání včetně ID.",
              "* **Ordered** · Same language, literal question and rows in order. Only document and request IDs "
              "may differ. Stejný jazyk, doslovná otázka a řádky ve stejném pořadí. ID dokumentu a požadavku se mohou lišit.",
              "* **Content** · Also ignore row order. Navíc se nepřihlíží k pořadí řádků.",
              "* **Question** · Matching normalized text even on a different table. Shoda normalizované otázky "
              "i nad jinou tabulkou.",
              "* **Table** · Identical row strings in any order, with any question. Stejné řádky v libovolném "
              "pořadí bez ohledu na otázku.",
              "* **Row** · At least one displayed code and normalized name in common as a pair. Alespoň jedna "
              "shodná dvojice kódu a normalizovaného názvu v zobrazených řádcích.",
              "* **Any** · One or more matches. Alespoň jedna shoda.", "",
              "The check cannot establish training exposure or independence. Reused rows, reordered tables and "
              "changed document names can all be deliberate. Inspect the sources and retain evaluator checks.", "",
              "Kontrola nedokládá nezávislost dat ani jejich použití při tréninku. Stejné řádky, změny pořadí "
              "i změny názvu dokumentu mohou být záměrné. Ověřte původ dat a zachovejte kontroly hodnotitele.", "",
              "Requested / Požadováno · " + (", ".join(data["fail_on"]) or "—"), "",
              "Triggered / Spuštěno · " + (", ".join(data["triggered"]) or "—"), "",
              "[Fingerprints and distinct counts / Otisky a různé vstupy](overlap.json)", ""]
    if data["evidence_sha256"] is not None:
        lines += ["[Request IDs for private review / ID pro soukromou kontrolu](matches.jsonl)", ""]
    return "\n".join(lines).encode()


def write(folder, data, body):
    if (digest(body) if body is not None else None) != data["evidence_sha256"]:
        raise ValueError("different request evidence")
    files = {"overlap.json": encoded(data) + b"\n", "OVERLAP.md": markdown(data)}
    if body is not None:
        files["matches.jsonl"] = body
    for name, blob in files.items():
        with (folder / name).open("xb") as file:
            file.write(blob)


def execute(candidate, prior, release, out, *, details=False, fail_on=(), expected=None):
    if not prior and release is None:
        raise ValueError("provide --against or --release")
    sources = [candidate, *prior]
    if release is not None:
        sources.append(release)
    if any(out.resolve().is_relative_to(p.resolve()) for p in sources):
        raise ValueError("save the review outside all input packets and release data")
    if out.exists() or is_link(out):
        raise ValueError("choose a new output directory")
    entries = release_paths(release) if release is not None else []
    entries.extend((f"ref-{i}", path, None) for i, path in enumerate(prior, 1))
    current = sig.from_file(candidate)
    refs = ((key, sig.from_file(path, release_name=task)) for key, path, task in entries)
    outcome, body = check(current, refs, details=details, fail_on=fail_on)
    if expected is not None and digest(encoded(outcome) + b"\n") != expected:
        raise ValueError("the comparison differs from the saved overlap.json digest")
    with _new_output(out) as staged:
        write(staged, outcome, body)
    return outcome


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--candidate", required=True, type=Path, help="Reader.zip or three-file packet directory")
    cli.add_argument("--against", type=Path, action="append", default=[], help="a prior packet, repeat for more")
    cli.add_argument("--release", type=Path, help="extracted explore/reader-tasks folder with all twelve ZIPs")
    cli.add_argument("--out", type=Path, required=True, help="new private report directory")
    cli.add_argument("--fail-on", action="append", default=[], choices=sig.RULES,
                     help="exit 1 for any match of this kind after saving the report, repeat for more")
    cli.add_argument("--details", action="store_true", help="include private request IDs for matching witnesses")
    cli.add_argument("--sha256", help="reject changes to the previously recorded overlap.json digest")
    args = cli.parse_args(argv)
    try:
        data = execute(args.candidate, args.against, args.release, args.out,
                       details=args.details, fail_on=args.fail_on, expected=args.sha256)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, RuntimeError) as exc:
        cli.error(str(exc))
    print("overlap.json SHA-256", digest(encoded(data) + b"\n"))
    print(data["comparison"]["matching_requests"]["any"], "of", data["candidate"]["count"],
          "candidate requests matched at least one rule.")
    print(" | ".join(f"{rule} {data['comparison']['matching_requests'][rule]}" for rule in sig.FIELDS_TO_CHECK))
    print("Independent review required. Saved", args.out / "OVERLAP.md")
    if data["triggered"]:
        print("Triggered", ", ".join(data["triggered"]))
    return int(bool(data["triggered"]))


if __name__ == "__main__":
    raise SystemExit(main())
