"""Run a fixed public exercise offline. Only this practice assignment is accepted."""

from __future__ import annotations

import argparse
from pathlib import Path

from veritas.protocol import read_file
from veritas.territories import PACKET
from . import assigned_example as rule
from . import assigned_reader as operator

PRACTICE_PLAN = "872ec3aba9f2d568e51975a84757bf0974152484efab7cbb2206f055cdebfcfe"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cs", action="store_true", help="české zprávy")
    parser.add_argument("--work", type=Path, default=Path("practice-run"), help="new private output folder")
    args = parser.parse_args()

    def show(en, cs):
        print(cs if args.cs else en)

    root = Path(__file__).resolve().parents[1]
    assignment = root / "practice"
    if not assignment.is_dir():
        parser.error("Run this command in the extracted reader demo. Spusť příkaz v rozbalené ukázce.")
    # In this fixed tutorial only, the trusted demo bundle includes the expected assignment digest.
    try:
        expected = read_file(root / "practice-sha256.txt", 65).decode("ascii").removesuffix("\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    options = dict(system=rule.settings("both"), expected_sha256=expected)

    def respond(prompt):
        return rule.respond(prompt, method="both")

    try:
        state = operator.preflight(assignment, **options)
        if (state.count != 80 or state.reader != 1 or state.requests_sha256 != PACKET
                or state.plan_sha256 != PRACTICE_PLAN):
            raise ValueError("unexpected practice assignment")
        show("Checked all 80 public prompts. Running the local ID and label rule offline.",
             "Ověřeno 80 veřejných zadání. Místní pravidlo pracuje s kódem a názvem bez připojení.")
        first = operator.run(assignment, args.work, respond, limit=7, **options)
        saved = operator.inspect(assignment, args.work, **options)
        if first.recorded != 7 or saved.recorded != 7 or saved.pending is not None:
            raise ValueError("unexpected practice checkpoint")
        show("Saved and checked 7 first replies. Resuming the same run.",
             "Uloženo a ověřeno 7 prvních odpovědí. Pokračuji ve stejném běhu.")
        final = operator.run(assignment, args.work, respond, resume=True, **options)
        if final.added != 73 or final.recorded != 80 or not final.submission:
            raise ValueError("incomplete practice submission")
        show("Added 73. All 80 attempts are recorded. Only the evaluator checks correctness.",
             "Přidáno 73. Uloženo všech 80 pokusů. Správnost kontroluje až hodnotitel.")
        show("Two practice files in", "Dva soubory z ukázky najdeš ve složce")
        print(final.submission)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
