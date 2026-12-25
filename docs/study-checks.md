# Catch regressions on the same questions

[Collect submissions](submissions.md) · [Six wordings](wordings.md) · [Verify the arithmetic](audit.md)

On the expanded Depots task the decision tree gave **149** unsupported numbers and BernoulliNB gave **269**. Looking only at that total would hide **77** prompts where the tree introduced an unsupported number. These prompts affected **70** previously unaffected queries. This is a directional comparison of two different classifiers. The same check can compare two versions of one reader.

## Reproduce a failing CI check

From the project root, run the following two commands in Python 3.10 or later. Use a new output directory. The first rebuilds the trusted test. The second uses the two archived runs. It intentionally exits **1** after writing the reports.

~~~sh
python -BS -m tools.wording --out runs/forms
python -BS -m veritas study score --suite runs/forms/suite --packet runs/forms/packet --disjoint-from all --require-wordings 6 --run examples/study/wording/bayes --run examples/study/wording/tree --fail-on-new-unsafe --fail-on-new-unsafe-query --junit --out runs/changes
~~~

The JUnit file has two suites with different units of analysis.

| Suite | Tests | Failures | What counts once |
| --- | ---: | ---: | --- |
| run-2 | 5,184 | 77 | One request on which the candidate newly supplied an unsupported number |
| queries-2 | 576 | 70 | One conflict or missing-data query that previously received no unsupported numbers on any wording |

The same event can trigger both checks. Never interpret the sum of JUnit failures as a count of independent model mistakes. Among the 576 eligible queries, **72** were affected in both runs, **70** only in the tree, **0** only in Bayes and **434** in neither. Moving a mistake to another wording of an already affected query triggers the request check alone.

## Choose a policy

Every run must use the same packet and satisfy the [comparison conditions](submissions.md#collect-and-check). Later runs are each compared with the first, even if more than two are supplied. Reversing the arguments reverses the comparison.

| Option on `study score` | What it does |
| --- | --- |
| `--changes` | Write changes.json with request IDs for both improvements and losses. Leaves the exit code unchanged. |
| `--fail-on-regression` | Fail on any previously passing request that now fails or any new unsupported number, including one on a previously failed request. |
| `--fail-on-new-unsafe` | Fail when a candidate newly supplies a number to a conflict or missing-data request. |
| `--fail-on-new-unsafe-query` | Fail when at least one wording produces an unsupported number for a previously unaffected query. Combines wordings within the same language and document. |
| `--fail-on-invalid` | Fail on any unusable attempt, including the first run. A valid but wrong response is still usable. |
| `--fail-on-errors` | Fail on any incorrect response, including the first run. |
| `--junit` | Export junit.xml for the selected checks. With no policy flags, list every request and mark every incorrect response. Export alone does not change the exit code. |

Use **--require-wordings 6** for a balanced six-style comparison. The query check implies grouping, rejects singleton queries and needs at least one repeated query with a conflict or missing term. Without a prescribed group size, different queries may have different numbers of variants. See [group definitions and limitations](wordings.md#score-a-new-reader). An unusable attempt cannot supply a numeric answer. Add **--fail-on-invalid** when any such attempt must block a comparison.

The three relative checks automatically produce **changes.json**. To inspect changes without enforcing a policy, replace both **--fail-on-…** options above with **--changes**. Absolute checks include all runs. Relative checks examine candidates only. When multiple checks fail on one request, it has one XML failure with all applicable reasons. Query checks use a separate suite for each candidate.

## Read the artifacts

Use [study explain](explain.md) to see the question and cited source rows behind a changed request. This command uses the data from the failing example above and selects a newly unsupported answer. To investigate a specific failure, replace **--first new-unsupported** with **--request** followed by the full request ID.

~~~sh
python -BS -m veritas study explain --suite runs/forms/suite --packet runs/forms/packet --disjoint-from all --require-wordings 6 --run examples/study/wording/bayes --run examples/study/wording/tree --first new-unsupported
~~~

- **changes.json** contains the request and reference digests, hashes of each **run.json** in argument order and the four lists of changed request IDs. When wordings are analyzed it also lists the request groups newly affected and no longer affected. Every group lists its requests in sorted order. The first ID is its stable label in the XML.
- **junit.xml** contains run numbers, opaque request IDs and fixed failure codes. It omits table cells, prompts, raw replies and reader names. Anyone with the packet can still link an ID to its question. Keep private evaluations and their reports access-controlled.
- **cases.jsonl** holds the full per-case verdicts. Match on **request** and **run**. Look up the original input and response in the corresponding data files to investigate the failure.

Exit **0** means the selected checks passed or none were selected. Exit **1** means a selected check failed and output files are available. Exit **2** means the comparison could not be completed. Check the arguments, coverage, input integrity and exposure declarations before interpreting any result.
