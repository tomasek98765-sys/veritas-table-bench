# Check the numbers from the source rows

[Original comparison](study.md) · [Six wordings](wordings.md) · [Run checks in CI](study-checks.md) · [Česky](walkthrough.cs.md#jak-si-ověřit-výsledek)

The score tables and charts come from the main evaluator. This second implementation starts from plain CSV and the recorded first replies. It does not use the Veritas package, the question generator, the original answer key or an inference library. The same project wrote both implementations.

## Check one case in a minute

Use Python 3.10 or later from the extracted source ZIP or checkout. You do not need to install packages or connect to a service.

~~~sh
python -IBS tools/audit_study.py --case 0035
~~~

The script checks both complete experiments before printing a case. Look for **DP07-105** and **DP07-100** in the twelve source rows. The first row of interest is named **Upper Terminal**. No row is named **High Depot**. The second row, **Černý lom**, has **−22.36 °C** and was explicitly cancelled. The tree answered the direct request correctly and copied the cancelled number in the replacement request. The reference decision stays **unknown** throughout.

Try **0048** for a Czech example. Choose any original four-digit number from **0001** through **0864**. The case and all twelve replies appear below the totals. The printed request IDs correspond to the **id** fields in the archived response files. The marked original also occurs in the first study.

~~~sh
python -IBS tools/audit_study.py
python -IBS tools/audit_study.py --case 0048 --json
~~~

The first command prints the two summaries. The second also includes the selected table, six wordings, individual verdicts and raw parsed answer objects in UTF-8 JSON. A successful check exits 0. Inconsistent data or a malformed command exits 2. Optional **--json** includes hashes, totals and language counts. A wrong classifier response remains part of the score and does not indicate an error in the audit.

## What to inspect

| Material | Contents |
| --- | --- |
| [tables.csv](../examples/study/evidence/tables.csv) | All 144 rows in twelve tables, with ID, full label, signed value and unit |
| [queries.csv](../examples/study/evidence/queries.csv) | Original case ID, table, language, active selectors, answer/conflict pairing, original style and all six verbatim requests |
| [CS instructions](../examples/study/evidence/instructions-cs.txt) and [EN instructions](../examples/study/evidence/instructions-en.txt) | Fixed text before the table and question in each language |
| [First study](../examples/study/depots/) and [follow-up](../examples/study/wording/) | The two original manifests and raw JSONL files per experiment, registered hashes and published counts for comparison |
| [Fitted models](../examples/study/models/) | Plain JSON, used to verify the declared algorithms, parameters and revision digests |
| [Standalone checker](../tools/audit_study.py) | Standard-library implementation with no downloads or external programs |

The evidence CSVs are for **reviewers only**. The requested terms and pair memberships tell a reader how the question should be interpreted. Send only a [task packet without answers](submissions.md#choose-a-task) to a model.

For a small, isolated review, copy **tools/audit_study.py** and **examples/study/** with those relative paths intact into a fresh folder. Inspect the script first. The flags **-I**, **-B** and **-S** isolate Python from the working directory and user environment, prevent bytecode writes and omit site packages. They provide no operating-system sandbox. Run code only from a source you trust.

## What the checker verifies

1. Rebuild both sets of request bytes from the literal text, language instructions and source rows. Check the opaque IDs and each prompt digest against the archived attempts. The request files have the same SHA-256 values as the registered [first](../examples/study/depots/draw.json) and [expanded](../examples/study/wording/draw.json) draws.
2. Derive the decision by matching the case-sensitive requested ID and the normalized full name. A missing term requires **unknown** and no citations. A match on two different rows requires **conflict** and both citations. A match on one row requires its exact decimal value, unit and ID.
3. Recompute 27 counts per run and language, including exact passes, absent terms, paired passes, row evidence and numeric answers to conflicts or missing terms. Check the changes between readers on each prompt. The same request may count as a lost pass and a new unsupported number.
4. Check that all 1,728 original replies recur unchanged. Recompute the [breakdown by wording](../examples/study/wording/BY_STYLE.md), the distribution of unsupported replies across queries, the language and missing-term groups and the example selections.

From a checkout, `python -BS -m tools.reproduce_wording --rerun --out runs/wordings` takes the other route. It generates the complete studies and repeats local inference. It extracts new reviewer CSVs and instructions into **runs/wordings/evidence/** and compares them to the four saved files. The release build runs the isolated checker as well as this replay.

## Limits

The checks cover these two fixed pairs of classifier runs. They assume the active ID and label in **queries.csv** were annotated correctly. Read the question and cited rows to check that assumption. The program checks consistency across saved files. It cannot establish who created them, when a reader saw a prompt or whether someone changed all records together. There is no external audit or independent timestamp. For untrusted contributions or non-classifier outputs, use the [submission reviewer](submissions.md#recompute-a-contribution).
