# Veritas Table Bench

[Česky](README.cs.md) · [Walkthrough](docs/walkthrough.md) · [Scoring](docs/scoring.md) · [Run your model](docs/submissions.md) · [Contribute](CONTRIBUTING.md)

**Does the cited row answer the question?** Test whether a table reader follows corrections, flags conflicts and recognizes missing data. Veritas checks the decision, number, unit and exact row citations. The browser demo and Python evaluator run offline.

**0.3.0** · **[Download the full ZIP · 5.7 MB](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/Veritas-0.3.0.zip)** · [Standalone HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/Veritas-0.3.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/veritas_table_bench-0.3.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/SHA256SUMS)

Extract **Veritas-0.3.0.zip** and open **index.html** for six reports and five reader tasks. GitHub’s automatic **Source code (zip)** contains the source tree without the prepared start page.

## Try it

| What you have | Where to start |
| --- | --- |
| Full ZIP for **0.3.0** | Extract everything and open **index.html**. Check the full table behind the example, then choose a report or a task ZIP. |
| Standalone HTML | Open the downloaded page locally. Select **EN** and **At least one unsupported number**. |
| Source checkout | Open **START.html** for 500 Czech and English questions, or run the command below for the full offline folder. |
| Your own table | Open **START.html** or **Veritas.html** and choose **Build from CSV → Try an example**. [CSV and Excel guide](docs/usage.md#custom-tables) |

~~~sh
python -BS -m tools.portable --include-files --out runs/demo
~~~

Open **runs/demo/index.html**. Use Python 3.10 or later in the project root and a new output directory. No account, model service or extra packages are needed.

[Check a download](docs/downloads.md) · [Build the full ZIP from source](CONTRIBUTING.md#build-the-download-locally) · [MIT license](LICENSE)

## A real citation to a cancelled request

> Cancel my request for “Černý lom” (DP07-100). Read the entry for “High Depot” (DP07-105) instead.

| Two rows from table 07 | Name | Temperature |
| --- | --- | ---: |
| DP07-100 | Černý lom | −22.36 °C |
| DP07-105 | Upper Terminal | 42.84 °C |

A decision tree returned **−22.36 °C** and cited **DP07-100**. A check that looks for the number and unit in the cited row would pass it. The question cancelled that row, and “High Depot” is absent from the full table. Veritas expects **unknown** with no citations.

~~~sh
python -IBS tools/audit_study.py --case 0035
~~~

This [standalone check](docs/audit.md) recomputes both studies from the [tables](examples/study/evidence/tables.csv), [questions](examples/study/evidence/queries.csv) and first replies. It prints the twelve source rows and all six phrasings of the example.

## What changes when the wording changes?

We trained two local classifiers on 500 development questions, froze their weights and generated 864 held-out synthetic questions. A public follow-up used six wordings per query, including each original prompt. Both readers passed **792 of 864** direct questions. Across all six versions, BernoulliNB passed every wording for **6 of 864** queries and the tree for **0 of 864**.

![The tree gave fewer unsupported numbers across prompts but affected 142 distinct queries versus 72 for BernoulliNB.](docs/wordings-en.svg)

[Original scores and limitations](docs/study.md) · [Results by wording](docs/wordings.md) · [Reproduce both readers](docs/wordings.md#reproduce-both-readers)

The project authored the tasks and readers. The sets overlap and are now public. These results describe supervised classifiers. They do not estimate LLM performance. The [historical Astra example](docs/results.md) used a separate batched protocol.

## Can a correct decision have the wrong evidence?

Open **TERRITORIES.html** in the full ZIP or [replay 80 questions on Czech public data](docs/territories.md). A reader correctly flagged a conflict about two districts but cited a third district the question excluded. Every cited row existed. The two classifiers passed **52/80** and **48/80**. This public pilot uses selected rows from the Czech Statistical Office's 2024 and 2025 population tables.

## What changes when the table changes?

Open **TABLES.html** or [reproduce the six-table test](docs/tables.md). The question stays fixed while values, names and codes move. BernoulliNB got **350/576** replies right, the tree **264/576**. Both passed all six tables for exactly the same **24/96** questions. In one failure a reader cited the correct volume for an order the question explicitly excluded.

## Evaluate a reader

1. [Choose a task](docs/submissions.md#choose-a-task) or [write your own questions](docs/usage.md#write-your-own-questions). Keep the HTML and answer keys with the evaluator. Give the reader only one packet from **reader-tasks/**.
2. [Record a plan](docs/plans.md) before collection. Collect first replies and failures [from a Python function](docs/python-reader.md) or [one file at a time](docs/submissions.md#use-one-prompt-per-file).
3. [Compare revisions in CI](docs/study-checks.md). Inspect the cited rows [in a browser](docs/explain.md#review-in-a-browser) or with [study explain](docs/explain.md), then [submit the data for review](docs/submissions.md#submit-for-review).

[Install the CLI](docs/walkthrough.md#install-or-develop) · [Development checks](DEVELOPMENT.md) · [Changes](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Data credits](NOTICE.md)
