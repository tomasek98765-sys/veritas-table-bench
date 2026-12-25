# Does the answer change with the table?

[Česky](tables.cs.md) · [First run](../README.md) · [Protocol before collection](table-change-plan.md) · [All counts](../examples/study/tables/TABLES.md) · [Two-file submissions](submissions.md)

Open **TABLES.html** in the full ZIP. The first example shows a number that is in the cited row. Read the question, then follow the other five tables for the same question. Switch between the readers and compare the translation. The original prompt and replies stay in their original language.

> Find the entry for MV39-196 “Nová cesta”. Leave out MV39-116 “Lesní zahrada”, which belongs to another order.

| Selected rows | Name | Value |
| --- | --- | ---: |
| MV39-196 | Nová brána | 46.79 m³ |
| MV39-116 | Lesní zahrada | 60.41 m³ |

BernoulliNB cites **MV39-116** and returns **60.41 m³**. The question explicitly excludes this row. “Nová cesta” is absent from all eight rows, so the tree's **unknown** with no citations passes. Search for `q-3d76e5ec9964c8aab889d0ee`. This is the first unsupported number in the order set out in the protocol.

Try `q-04fe73fab81fe610754d0563`, the first error for both readers. The active code **MV18-132** points to Old Field. The requested **New Court** exists under **MV18-138**. Both readers say **unknown**. With both selectors present on different rows, the required decision is **conflict**, citing both IDs. Withholding a number alone misses the problem.

## What the comparison shows

We held each question fixed across **six versions of its table**. Two versions require different numbers, two require a conflict and two lack either the code or the name. A question passes only if all six decisions, numbers, units and citation sets are correct. This differs from the [six-wording study](wordings.md), which changed the question while keeping the table fixed.

| Outcome | BernoulliNB | Decision tree |
| --- | ---: | ---: |
| **All six correct** | **24/96** | **24/96** |
| Individual requests correct | 350/576 | 264/576 |
| Both values correct | 46/96 | 24/96 |
| Both conflicts correct | 46/96 | 24/96 |
| Both missing cases correct | 70/96 | 72/96 |
| Number given on conflict or absence | 2/384 | 0/384 |
| Entire families correct | 6/24 | 6/24 |

The 86 extra correct replies did **not** yield an extra complete question. Both readers passed exactly the same 24 direct questions (144/144 replies each). Neither passed all six versions of any of the other 72. Both unsupported replies came from one English table family and matched the value and unit in a row the reader was told to leave out.

The [two supervised classifiers](study-plan.md#freeze-before-sampling) learned which literal mentions to keep from 500 development questions. Both use the same deterministic lookup step. This experiment measures those systems only. It contains no LLM results. The 96 questions include 48 Czech–English pairs, drawn from four paired templates and 24 fictional families. Counts are descriptive. The 576 requests are related. The project designed this diagnostic after seeing the earlier study and supplied both readers. It did not commission an independent evaluation.

## Verify it locally

From the extracted full ZIP or trusted source root, use Python 3.10+ and fresh output directories. These commands use the standard library, with no service or training step.

~~~sh
python -IBS tools/audit_tables.py
python -BS -m tools.reproduce_tables --rerun --out runs/tables
python -EBS -m tools.review_run --task tables-576 --submission runs/tables/rerun/bayes --html --out runs/check
~~~

1. The [standalone checker](../tools/audit_tables.py) reconstructs the requests and decisions from the [CSV evidence](../examples/study/tables/evidence) and raw replies without importing the evaluator. Add **--json** for examples and counts by slice.
2. The second command checks the archived plan and files, rebuilds the draw and rescoring outputs, then repeats both public runs in separate local processes. All **1,152** fresh replies must match the stored replies byte for byte. Open **runs/tables/review.html**. The tables and answer keys belong with the evaluator.
3. The last command reviews only the two submitted files. Inspect **runs/check/review.json** and **runs/check/TABLES.md**. A matching response hash identifies the stored baseline. It does not prove who ran it. To evaluate your reader, give it only **reader-tasks/Tables-576.zip** or **runs/tables/Tables-576.zip** and [collect each first attempt](submissions.md#collect-and-check). Substitute your own submission directory.

## Plan a public replication

This optional exercise uses **runs/tables/draw** from above. It registers a fresh public comparison before collecting the next set of replies. For different systems, supply their [declarations](submissions.md#describe-the-reader) without the date, in order. Use the same task, interface and conditions. Collect their replies separately in place of the bundled classifier command.

~~~sh
python -BS -m tools.table_trial plan --draw runs/tables/draw --system examples/study/public-bayes.json --system examples/study/public-tree.json --out runs/locked
~~~

Keep the printed 64-character digest separately **before** collection. Replace `SAVED_DIGEST` below with that value. The plan binds the exact six-table groups, measures, methods, reader settings and order. A different version of the evaluator requires its own plan.

~~~sh
python -BS -m tools.study_run --packet runs/tables/draw/packet --exposure public --out runs/collected
python -BS -m tools.table_trial score --draw runs/tables/draw --plan runs/locked/tables-plan.json --plan-sha256 SAVED_DIGEST --run runs/collected/bayes --run runs/collected/tree --out runs/compared
~~~

Compare **runs/compared/TABLES.md** with the [stored report](../examples/study/tables/TABLES.md). For the frozen classifier example the counts should match. Questions and answers are distributed with the source. Use `public` for this exercise. A new trial on these questions cannot claim `unseen`.

## Trace the first attempts

The [archive](../examples/study/tables) contains the method hashes, one seed, two reader input inventories, first replies and original scores. The weights were frozen before the draw. The protocol and methods preceded the seed, the plan preceded collection and both runs preceded scoring. These are local version history records, without an independent timestamp or independent authorship guarantee.

| Record | Identifier |
| --- | --- |
| Local commits, in order | `22aa737` freeze → `7bf59e2` seed → `1fbd8ad` plan → `3bb280b` raw replies → `c3580b5` scoring |
| Original evaluator | `0.3.0rc4` |
| [Original plan](../examples/study/tables/tables-plan.json) SHA-256 | `6bb428e0de4c98f61b1f0befb8947b47e47beddcc4b93eb5112614d358d41251` |
| requests.jsonl SHA-256 | `31c49503dc2bee3b5f9e4d6b2a29280319cf02599fdd5364d6aeb4d39748822f` |

A current replay preserves the historic declaration as `archived_replay`. A new public run has its own date and exposure. Matching raw responses across them is expected for these deterministic readers.
