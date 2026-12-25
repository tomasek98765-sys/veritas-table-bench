"""Reproduce an interrupted bilingual reader run and check byte-for-byte recovery."""

import argparse
import contextlib
import csv
import io
import json
from pathlib import Path

from veritas.cli import _new_output, main as cli
from veritas.data import FIELDS
from .scale_demo import STOPS, readings


def _call(folder: Path, *args, status=0):
    stream = io.StringIO()
    argv = [str(x) for x in args]
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        result = cli(argv)
    # Keep the temporary staging directory out of messages persisted by callers.
    text = stream.getvalue().replace(str(folder), ".")
    if result != status:
        raise ValueError(f"{args[0]} returned {result} instead of {status}\n{text}")
    return text


def _same_files(first: Path, second: Path) -> int:
    names = {p.name for p in first.iterdir()}
    if not names or names != {p.name for p in second.iterdir()}:
        raise ValueError("unexpected files in recovered output")
    for name in sorted(names):
        if (first / name).read_bytes() != (second / name).read_bytes():
            raise ValueError(f"recovered output differs in {name}")
    return len(names)


def generate(output: Path, *, lines: int = 10, batch_size: int = 25, paired: bool = False) -> dict:
    if not 1 <= lines <= 500 or batch_size < 1:
        raise ValueError("choose 1 to 500 lines and a positive batch size")
    total = lines * len(STOPS) * 2 * 6
    with _new_output(output) as work:
        table, suite, packet = work / "stations.csv", work / "suite", work / "packet"
        with table.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(readings(lines))
        _call(work, "build", "--table", table, "--lang", "paired" if paired else "both", "--out", suite)
        flags = ["--suite", suite, "--track", "text", "--batch-size", batch_size]
        policy = ["--require-full-pairing"] if paired else []
        _call(work, "export", *flags, "--out", packet)
        _call(work, "check", *flags, "--packet", packet, *policy)
        full = work / "continuous"
        _call(work, "read", "--packet", packet, "--out", full)
        partial = work / "partial"
        _call(work, "read", "--packet", packet, "--limit", total * 2 // 3 + 2, "--out", partial)
        received = []
        for attempt in (1, 2):
            info = json.loads(_call(work, "progress", "--packet", packet, "--answers",
                                   partial, "--json", status=1))
            received.append(info["received"])
            retry = work / f"retry-{attempt}"
            replies = work / f"replies-{attempt}"
            combined = work / f"combined-{attempt}"
            _call(work, "retry", "--packet", packet, "--answers", partial, "--out", retry)
            limit = ["--limit", (total - info["received"]) // 2] if attempt == 1 else []
            _call(work, "read", "--packet", retry, "--out", replies, *limit)
            _call(work, "merge", "--packet", packet, "--answers", partial, "--retry-packet", retry,
                  "--retry-answers", replies, "--out", combined, status=int(attempt == 1))
            partial = combined
        final = json.loads(_call(work, "progress", "--packet", packet, "--answers", partial, "--json"))
        if final["received"] != total or final["total"] != total or final["pending"]:
            raise ValueError("incomplete coverage after recovery")
        batches = _same_files(full, partial)
        for folder, name in [(full, "control"), (partial, "recovered")]:
            _call(work, "score", "--suite", suite, "--track", "text", "--run", f"reader={folder}",
                  "--breakdown", "lang", "--junit", "--out", work / name, *policy)
        files = _same_files(work / "control", work / "recovered")
        result = {"table_rows": total // 6, "questions": total, "received": [*received, total],
                  "batch_size": batch_size, "identical_batches": batches, "identical_score_files": files}
        if paired:
            diagnostic = json.loads((work / "recovered" / "languages.json").read_bytes())
            if diagnostic["aligned"] * 2 != total or diagnostic["runs"][0]["both_passed"] * 2 != total:
                raise ValueError("expected a passing response in both languages for every query")
            result["paired_queries"] = diagnostic["aligned"]
        (work / "verification.json").write_text(json.dumps(result, indent=2) + "\n",
                                                encoding="utf-8", newline="\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    parser.add_argument("--lines", type=int, default=10, help="train lines, 20 rows per line (1 to 500)")
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--paired", action="store_true",
                        help="match all CS/EN queries and verify both replies after recovery")
    args = parser.parse_args()
    try:
        result = generate(args.out, lines=args.lines, batch_size=args.batch_size, paired=args.paired)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    print(args.out / "recovered" / "report.html")


if __name__ == "__main__":
    main()
