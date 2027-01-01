# Veritas Studio · test an action that leaves no visible damage

[Česky](studio.cs.md) · [Browser quick start](../tools/studio/START-EN.txt)

For the [2.0.0-rc2 preview](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v2.0.0-rc2), use Python 3.10+ in the source checkout or the full download’s `developer` folder. These commands do not call a model, a payment service or a remote server.

## Open the offline app

In the complete ZIP, open `index.html` after extracting the folder. To build just the Studio
page from source, choose a new output file and run `python -BS -m veritas.studio.webpage ../Studio.html`.
Open the resulting file in a browser with JavaScript enabled. Follow [the invoice example](studio-contract.md)
or [check a citation](studio-tables.md). Save your private project before refreshing the page.

For a supervised first visit, read the [five-minute protocol](studio-tryout.md) separately.
Give volunteers only a clean copy of Studio and the [task card](../examples/studio/tryout/TASK.txt).
The observer keeps the worksheet. No results go back to the project automatically.

## Turn the invoice example into a regression test

1. Reproduce the trace in [the contract](studio-contract.md). The first command prepares a private example. The replay deliberately returns **1** because the demonstration agent changed BETA before undoing the edit.

~~~sh
python -m veritas.studio example rollback --out runs/original
python -m veritas.studio replay runs/original/case.json runs/original/trace.json --out runs/summary
~~~

2. Rerun a faulty teaching policy with progressively fewer rows. Each retained reduction must preserve the matching invoices, instruction and first violation including the affected ID. The original trace is preserved. The report lists tries and hits, even for rejected changes.

~~~sh
python -m veritas.studio reduce runs/original/case.json runs/original/trace.json --policy amount-first --repeats 3 --out runs/small
python -m veritas.studio run runs/small/case.json --policy exact --out runs/checked --private-out runs/capture
~~~

The search removes one row at a time in input order. It may stop on a budget and makes no global minimality claim. `--min-hits` defaults to all repetitions. A different policy that reproduces a failure demonstrates that failure class in the new policy. It cannot prove a fresh run of the original model.

3. Export a private project that runs without the rest of the repository.

~~~sh
python -m veritas.studio regression runs/small/case.json runs/small/trace.json --separate examples/studio/invoice-transfer.json --out runs/kit
cd runs/kit
python -BS -m unittest -v test_regression
~~~

Expect three passing tests. Edit `agent.py` in the kit to try your own decision function. The bundled reference policy passes. Substituting `from veritas.studio.runner import amount_first as decide` should fail. The kit includes a read-only GitHub Actions example. Review all inputs before copying anything to a repository. Never publish private tables or hidden tasks.

## Transfer checks

Use `--separate PATH` with `regression` for a separately sourced invoice task. The third test is explicitly skipped when this input is absent. Veritas rejects exact public input copies and known generated variants. It cannot certify independent authorship. Choose and freeze transfer inputs separately from the tasks used while editing the agent.

`python -m veritas.studio variant runs/original/case.json --recipe duplicate --out runs/two` creates an additional open match. The correct decision changes from paying the invoice to asking for its ID. Other deterministic recipes reverse rows, replace an ID, change the target price, close the match, add a near name, insert an equal amount or a different currency, or edit an unrelated cell. An independent SQLite query cross-checks the expected IDs before each variant can be saved.

## Outputs and privacy

Replay and fresh checks return 0 for passing checks, 1 for an observed failure, 2 for invalid input or a blocked task, 3 for insufficient evidence. Reduction returns 3 when the fault cannot be replicated or a run budget is exhausted. Example, variant and test-kit commands report successful creation independently of their embedded demonstration.

Only the summary directory of a replay or run is designed to be shared. It contains aggregate counts, ordinal indices and reason codes in HTML, JSON and JUnit. The private directory contains raw inputs, traces, snapshots and answers. The reader file contains **the table** and the question, without the solution or outcome. Send it only to systems approved to receive those data. Choose a new directory for every export.

## From a first model failure to an executable check

Return to the source root or `developer` folder first. The same `regression` command accepts a sealed model session or a sealed table response. This example starts with a real, local model's wrong citation. It needs no model installation or network.

~~~sh
python -BS -m veritas.studio regression experiments/studio_preview/original/table-case.json experiments/studio_preview/original/table.json --separate examples/studio/table-transfer.json --out runs/first-citation
cd runs/first-citation
python -BS -m unittest -v test_regression
~~~

The test preserves the raw first reply, configuration and source checksum. A separate input asks for the weight of recovered materials at the west depot. The answer is 28.25 kg with two data citations and a join citation. Returning the fixed answer `490 CZK / P2` no longer passes. To exercise agent actions instead, replace the three occurrences of `table` in the file names with `invoice`. The transfer task then requires disambiguation before any change.

These separately authored fixtures are public development examples in this source tree. No human validation or hidden sample is implied. The example replacement is a reference script. To assess a real fix, supply your own decision function and a separately chosen task. The harness replays the old record and executes the replacement. It cannot change any model weights or certify that a future invocation of that model will pass.

For a second walk-through, follow the [CSV citation exercise](studio-tables.md). The [collection](../experiments/bench20/COLLECTION.md) contains 5,000 known development tasks, including the 30 used in the [recorded pilot](../experiments/bench20/README.md).

Open **Benchmark → Citation checks** to test a two-row sum and a fare with a date exception.
Try changing only the cited rows or the date. Compare the nine [recorded replies](../experiments/bench20/CITATIONS.md)
with the manual demonstration. These synthetic questions have a separate denominator.

For an extraction check follow [one table in six formats](studio-formats.md). To compare runs and
export scores, use [the report guide](studio-comparison.md). Keep your existing work with
[1.x recovery](studio-recovery.md). Before a clean rebuild, see [packaging and verification](studio-package.md).

To repeat the 30-task pilot with fresh calls, read the [replication protocol](../experiments/bench20/REPLICA.md).
For a new local generation see [model sessions](studio-models.md). For an existing runner see [Promptfoo and the OpenAI Agents SDK](studio-adapters.md). For an end-to-end account of the original failure see [the first two model trials](../experiments/studio_preview/README.md).
