# Veritas Table Bench

[Česky](README.cs.md) · [Run your model](docs/submissions.md) · [Scoring](docs/scoring.md) · [Contribute](CONTRIBUTING.md)

**Does the cited row answer the question?** Veritas checks the decision, value, unit and exact source rows. It tests corrections, conflicting selectors and missing data in English and Czech.

**1.0.0** · **[Download the full ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.zip)** · [Standalone HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/veritas_table_bench-1.0.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/SHA256SUMS)

Extract **Veritas-1.0.0.zip** and open **index.html** or **index.cs.html** for Czech. Choose **Try three questions**. Start with a four-row table where two values match. Then try a conflict and a missing name. You only need a browser.

Use **Download the full ZIP** above. GitHub’s automatic **Source code (zip)** contains the source tree. For just the tutorial, choose **Download raw file** on [the three-question page](docs/demo/FirstSteps.html).

## What a citation check catches

![Both readers returned the correct age of 43.2 for Sokolov but cited Cheb. The published ages are identical.](docs/demo/overview.png)

On 192 lookups in real [Czech Statistical Office data](experiments/districts/CREDIT.txt), two small locally trained models gave **40** and **20** correct measurements with incorrect citations. A value-and-unit check missed all of these. [See the first replies and reproduce the result](experiments/districts/README.md).

## Try a comparison without an API

Run this in the folder containing **Lab.py** with Python 3.10 or later.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html**. Both lookup rules get 8/8 ordinary questions right. Include conflicts and missing names and the ID-only rule gets **12/24**. The rule checking both ID and name gets **24/24**. All 12 wrong numbers appear in the rows cited. This exercise compares two rules. The studies below measure model responses separately.

[Use your own CSV or resume a run](docs/lab.md) · [Verify the files you receive](docs/returns.md) · [Check versions and downloads](docs/compatibility.md)

<details>
<summary>More results, guides and the original 0.3.0 release</summary>

**[Check for overlap before testing](docs/overlap.md)** · The 12 public task packets contain 11,680 requests but 10,816 distinct prompts. Compare a new packet without the answer key. Try two controlled copies that defeat an exact ID check.

**[Find regressions behind a higher score](docs/paired-review.md)** · GRU got 31 more answers right than Window 6 on the same 576 requests. It also lost 32 correct answers and introduced 42 unsupported numbers. Open **explore/Pairs.html** to see which ones.

**[Try your own CSV](docs/value-probe.md)** · Change a value the reader should ignore. In the [four-row example](experiments/values/README.md), both models passed 32/32 ordinary lookups and 0/32 missing-name questions. A number and unit check against the cited row would miss 60 of those 64 errors.

**[Review answers before opening the key](docs/queue.md)** · Try both archived readers and see when checking uncertain replies first beats reviewing by ID, and when it misses errors.

**For existing users** · [Version 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0) is still available. The study engine stays at 0.3.0 so the original plans and reports remain reproducible.

[Open the Districts-576 example](docs/demo/Districts-576.html) · [Get started](docs/research.md) · [Check a saved batch](docs/batch-responses.md)

</details>

## Try it

On GitHub, choose **Download raw file** on an HTML page and open the saved file in your browser. The pages run offline and contain the answer keys.

| What you have | Where to start |
| --- | --- |
| [Districts-576](docs/demo/Districts-576.html) | Switch years, remove the exclusion or check your own reply against a table of 50 Czech districts. |
| [Missing rows and word order](docs/demo/Filters.html) | The same 54 English questions with a missing name give Window **45 passes with the name first and 1 with the code first**. [Check both replies or test a CSV](docs/filters.md). |
| [How scoring changes the result](docs/criteria.md) | GRU passed 31 more Districts cases. A check ignoring citations entirely would accept three more Window replies. Inspect all eight archived comparisons. |
| [Shared errors](docs/demo/Agreement.html) | Inspect the **18 out of 157** matching, row-supported numbers that both models got wrong on Districts. [Run the same check](docs/agreement.md) on two submissions. |
| [Signal-48](docs/demo/Signal-48.html) | Compare the first replies to 24 pairs of instrument questions. [Study and limitations](experiments/signal48/README.md) |
| [Same score, different errors](docs/demo/Beroun.html) | Find the [28 disagreements](experiments/placement/README.md) or inspect the [Chrustenice citation](experiments/cells/README.md). |
| [Five places called Olešná](docs/demo/Names.html) | Which row would you cite? Compare the [first replies and controls](experiments/names/README.md) on 240 questions. |
| Full offline ZIP | Open **index.html** for English or **index.cs.html** for Czech. The **explore/reader-tasks/** folder contains the twelve task packets without answer keys. |
| Verify the results | Run `python -BS -m tools.recheck` from the source root. [Rebuild the evidence](docs/research.md#verify-a-trusted-extraction) for 9,636 neural replies and 4,848 separate rule checks without a model service. |
| Source checkout | Open **START.html** for 500 Czech and English questions, or run the command below for the five original task packets and their offline dashboard. |
| Your own table | Open **START.html** or **Veritas.html** and choose **Build from CSV → Try an example**. [CSV and Excel guide](docs/usage.md#custom-tables) |

~~~sh
python -BS -m tools.portable --include-files --out runs/demo
~~~

Open **runs/demo/index.html**. Use Python 3.10 or later in the project root and a new output directory. No account, model service or extra packages are needed.

[Check a download](docs/downloads.md) · [Build the full ZIP from source](CONTRIBUTING.md#build-the-download-locally) · [MIT license](LICENSE)

[Check the key independently](docs/key-review.md) · [Register a new test](docs/fresh-study.md) · [Give one planned assignment to a reader](docs/assignments.md) · [Check settings](docs/operator.md) · [Walkthrough](docs/walkthrough.md)

The [proposed Qwen3 and SmolLM3 comparison](experiments/gguf/README.md) has no model results yet.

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

**What did a check of the answer miss?** In the Czech statistics pilot BernoulliNB flagged a conflict but cited the wrong district in two age questions. [Inspect the rows and repeat the citation audit](docs/citations.md) for four studies. To create a standalone review from this checkout run `python -BS -m tools.portable --include-files --out runs/demo`, then `python -BS -m tools.citation_review . --packets runs/demo/reader-tasks --out runs/citations.html`.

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
