# Compare model settings and share a report

All steps on this page work without sending any data. Reports remove private fields by construction.
The full review file contains every raw reply and prompt. Keep it separate from report uploads.

## One replay, one issue

~~~sh
source=experiments/studio_preview/original
python -BS -m veritas.studio report "$source/table-case.json" "$source/table.json" --out runs/report
~~~

Open `runs/report/report.html`. The 490 CZK reply used an excluded source. Exit 1 is expected for
that failure. The redacted report shows the issue and the value, unit and citation checks without
the table, IDs, value itself, raw reply or model name. The same directory includes a JSON summary and
JUnit XML. Input may be a sealed table response, invoice trace, model session or an observed SDK record.
A missing receipt is distinct from a failed check. A blocked question is an authoring issue.

To add a print-ready `report.pdf` install ReportLab and use ordinary Python without `-S`.

~~~sh
python -m veritas.studio report "$source/table-case.json" "$source/table.json" --pdf --out runs/report-print
~~~

## Compare two verified journals

Use [model measurement](studio-models.md) to create two new run directories for the same case.
Pin the model revision in both. Keep the engine, runtime, seed, decoding, tool controls and budgets
fixed. Change the model and revision, **or** the extra instruction. Repeated recordings of one
configuration are also valid. The original task, measurements and paired settings must be complete.

~~~sh
python -BS -m veritas.studio compare runs/a runs/b --out runs/shared --private-out runs/private
python -BS -m veritas.studio review runs/private/review.json --out runs/rechecked
~~~

For a series add `--also runs/a2 runs/b2` once per additional case. Both sides must have the
same repeat count on each assignment. A single import supports up to 256 groups and 4 MiB.
Use smaller groups if needed. The input journals must not be modified, reordered within
a series or reused as an output directory. Review reads only the sealed file and replays
the recorded initial frames, observed replies, simulated tools, state and grades.

* `comparison.html`, `comparison.json` and the two separate JUnit files summarize first attempts.
  With `--pdf` a PDF is added. JSON also includes all-attempt counts. Inspect specific errors
  against the original records before interpreting differences.
* The exact score includes every assigned task in its denominator. Ungraded results do not earn
  a pass. Pair outcomes separate trials with missing evidence. The reported difference is
  B passes minus A passes across all assignments, even when either side has a gap.
* The 95% Wilson interval uses the number of assignments. JSON stores its limits in basis points.
  Small or related samples cannot establish a general ranking. A repeated trial cannot increase
  the number of independent cases. Known translations and derived variants must be kept separate
  by the experimenter. The checker rejects identical and reordered copies.
* `compare` and `review` return 0 for successful comparison, 2 for invalid inputs or changed
  conditions, 3 for ungraded first pairs. An individual failure can still be compared.
  Use `report` for a pass/fail CI gate. It returns 0 for pass, 1 for an observed failure, 2 for
  bad input or blocked tasks, 3 for incomplete evidence without another failure.
* The privacy filter omits original identifiers, table and prompt strings, model and runtime names,
  revision digests and raw outputs. It discloses counts, case order, origin categories, reason codes
  and step numbers. Review even aggregate statistics before releasing a sensitive study.
  Checksums detect inconsistent edits. They do not prove identity, completeness outside the supplied
  journal or that the claimed service honored its settings.
## Inspect a specific decision offline

Build `python -BS -m veritas.studio.webpage runs/Studio.html`. Open the **Compare** tab.
The initial price demonstration is scripted. Its timestamp is a fixed epoch marker. In the export
menu, the JSON and HTML summaries omit raw inputs. Printing uses the same restricted view,
including browser print shortcuts. Confirm that print headers or file names reveal nothing private.
Files below the private heading contain the underlying records.

Use **Open comparison** to load the private `review.json` from `compare`. The browser independently
reconstructs the model messages, turn order, tool receipts, ledger state and scores. Select a group
such as **Only B passed**, switch between cases, then expand the original reply and tool results.
When several attempts exist the score remains based on the first attempt. Changing language,
switching cases or filtering cannot change that denominator. Use the full private record to examine
any disagreement. Replays never contact an inference service.
