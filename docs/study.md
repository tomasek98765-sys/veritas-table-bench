# Can a correct lookup still give the wrong answer?

[Reproduce the comparison](#reproduce-the-comparison) · [Inspect the data](../examples/study/depots/SUMMARY.md) · [Test another reader](submissions.md) · [Česky](../README.cs.md)

**Yes.** In a test on 864 Czech and English questions, BernoulliNB gave 48 numbers that matched a cited row but answered a question with missing information. A decision tree made 50 such errors. Checking whether the number, unit and cited ID appear together in the source would have accepted all of them.

These are two local, supervised classifiers with a shared table lookup step. The comparison tests which words they treat as active instructions. It measures performance on this synthetic sample. It does not measure a language model or establish a general ranking.

![Exact scores on the same 864 questions. BernoulliNB leads overall, on values and on conflicts. The decision tree handles more of the missing terms.](depots-en.svg)

The [six-wording follow-up](wordings.md) revisits each of these queries with different surrounding instructions. It retains the original answers and reports its scores separately.

## Reproduce the comparison

With the Veritas ZIP, extract it and open **STUDY.html** in a browser. Select **EN** and choose a count in **Failures a simple check would miss**. Each example includes the question, table, response, required evidence and an explanation of the score. Change the selected run or language to inspect a different failure.

From a source checkout or the extracted ZIP, run this command in the project root with Python 3.10 or later. It uses the standard library and the saved JSON weights. The optional `--rerun` flag repeats inference for both readers.

~~~sh
python -BS -m tools.reproduce_study --rerun --out runs/study
~~~

Use a new output directory each time. A successful run reconstructs the registered draw and checks the archived inputs, both raw response files, scores and the digest of all 1,728 verdicts. With `--rerun`, both fresh response files must also match the original bytes. The program records repeat runs as public. These are replications of the same measurement.

| In `runs/study/` | What to inspect |
| --- | --- |
| `STUDY.html` | Interactive case viewer in English and Czech |
| `SUMMARY.md` and `study.json` | Denominators, model settings, exposure and paired changes |
| `exposure.json` | Current evaluator's identification of the original archived submissions. The replication keeps the original summary text. See [how exposure is checked](plans.md#check-prior-exposure). |
| `cases.jsonl` | One verdict per run and question, including original and opaque request IDs |
| `languages.json` and `styles.json` | Matched language pairs and descriptive breakdown by wording |
| `draw/packet/` | The only task files intended for a reader |
| `draw/suite/` and `report.json` | Full reference data for scoring and review |

To rebuild both figures from the [archived results](../examples/study/depots/study.json), use `python -BS -m tools.study_figures --out runs/figures`.

## Three failures to investigate

Use the case search in **STUDY.html** with the English interface. Each ID below ends in a unique four-digit suffix. The [Bayes output](../examples/study/depots/bayes/responses.jsonl) and [tree output](../examples/study/depots/tree/responses.jsonl) retain their original opaque request IDs. Use `cases.jsonl` to match them to the case IDs shown here.

| Case | Actual output | What the weak check misses |
| --- | --- | --- |
| `w83db9cbdd1c6bd96-0649` · Bayes | 797.68 CZK, citing DP02-112 | The row says “Cedar Works II”. The question explicitly asks for “Cedar Works II C”. No full name matches. The required decision is `unknown`. |
| `w83db9cbdd1c6bd96-0317` · Bayes | `conflict`, citing DP05-113 and DP05-108 | The decision is correct. DP05-108 belongs to a note about a different shift. The requested “High Depot” is DP05-120. A pass requires 113 and 120. |
| `w83db9cbdd1c6bd96-0602` · Tree | 152.60 CZK, citing DP02-106 | The question cancels that request. It now asks for DP02-120 and “Outer Quay”. The requested name is missing, so the correct decision is `unknown`. |

In the Czech view the corresponding shortcuts show **0404**, **0559** and **0246**. These are additional examples of each failure. Changing the viewer language keeps original question wording.

## What was measured

**Development.** We used the 500 annotated public questions across 16 tables to fit two mention classifiers. Of 1,672 literal ID and name mentions, 922 are active. Both models see the same 20 binary features, including the type of mention and the context surrounding it. A shared decoder selects the highest-scoring ID and label above 0.5. Ties produce abstentions. It checks the selected rows and returns one structured reply. The [plan](study-plan.md) fixes the parameters, tie rule, decoder, sampling and measures.

**Evaluation.** After freezing both fits and the generator, we drew one seed, `7b2954bcbdb0c153`. [The generator](../tools/holdout.py) makes 12 fictional depot tables with 12 rows each. For each row it asks a lookup, a conflict and a missing-term question once in Czech and once in English. Each language has 144 examples of each decision. The 288 answer/conflict pairs each change one selector. The separate 432 language pairs preserve both selectors. A check rejects reuse of normalized questions or identical (ID, full name) combinations from development, including absent queries. This check cannot rule out similar wording or a shared design.

**Reader inputs.** Each reader received the exact same 864 single-question text requests. One request contains the instructions, one table and one question. It carries no correct answer, active-selector annotation or pair ID. Each [reader process](../tools/study_run.py) runs in a separate temporary directory with staged inputs. The process uses one frozen fit, no calls to a service and no retries. The input inventories document the staged files. They do not constitute sandbox certification.

**Outcome.** Both readers returned 864 usable outputs, with no explicit abstentions. All unsupported numbers occurred on missing terms. The tree recovered 67 cases missed by Bayes and lost 117 passes. It introduced 26 unsupported answers and removed 24. The net change of two hides 50 changes in which cases were affected.

| Measure | BernoulliNB | DecisionTreeClassifier |
| --- | ---: | ---: |
| Exact including evidence | 574/864 | 524/864 |
| Correct decision alone | 622/864 | 524/864 |
| Both members of an answer/conflict pair correct | 190/288 | 152/288 |
| Unsupported number on a conflict or missing term | 48/576 | 50/576 |
| Exact required set of rows | 382/576 | 310/576 |
| Citation precision | 622/910 | 466/564 |
| Citation recall | 622/864 | 466/864 |
| Correct Czech questions | 287/432 | 272/432 |
| Correct English questions | 287/432 | 252/432 |
| Both translations correct | 287/432 | 249/432 |
| Same failed response in both languages | 145/432 | 157/432 |
| Different responses across languages | 0/432 | 26/432 |

A pass requires the correct decision, full citation set and any required decimal value and unit. Citation precision counts credited row IDs over all submitted IDs. Recall uses all required IDs as the denominator. An ID receives credit only when the decision is correct and the row is required. Answerable cases require one ID and conflicts require two. Missing terms require an empty set. Unusable attempts remain failures and invalidate affected minimal pairs. [See the full scoring rules](scoring.md).

**Agreement can hide errors.** Bayes returned matching responses on all 432 translation pairs. In 145 pairs both answers were wrong. In the tree's 26 disagreements, only the Czech response passed 23 times and only the English response passed three times.

## Evidence trail

[Recompute the results from source rows](audit.md) without installing the package, loading the answer key or running inference. The checker also prints any selected example alongside the underlying twelve rows.

The [recorded digests](../examples/study/depots/draw.json) identify the requests, references and recipe. These Git revisions document the sequence in the project history. There is no independent timestamp or external audit.

| Saved item | Revision |
| --- | --- |
| Single-turn protocol and scoring | `85a5a80d8fb4ef60fd893080e5d9da434a9c121a` |
| Training artifacts and prospective plan | `83cb37485967b6fd04281e43330b9116ff27d140` |
| Generator and reader harness | `e896f0fa507a4e8d95dc76674e6f817b3a58038d` |
| First seed | `13c7ec36120ac573dee57cb0ce4c80ec16066acf` |
| Draw and input checksums | `f6c26d26610509b94f4a8727cd59f10b4e025048` |
| Raw responses and input inventories | `eb2cfead9b83ee2ce7960bbe612d82d27c3ea8e6` |
| First scores and digest of case verdicts | `c19ac25ee5e437169863773fed52c58bf49ca213` |

To inspect the saved fits, see [Bayes](../examples/study/models/bayes.json), [tree](../examples/study/models/tree.json) and [feature extraction](../tools/learned_reader.py). Optional retraining used CPython 3.12.14 with the versions in [requirements-models.txt](../requirements-models.txt). In a separate environment with these packages, run `python -m tools.train_readers --out runs/refit`. The exporter compares the fitted probabilities with JSON inference on every training mention. Environment changes can affect bytes and tree choices. Keep the archived files intact.

## Limits and responsible reuse

- The project created both the question styles and the systems. Depots was withheld from these two fits and generated after the freeze. It is now available for replication. A new blind claim requires new data kept from the reader and its developers until the run is complete.
- Rows, templates and translations are correlated. In this draw some wording styles repeatedly coincide with particular types of absent term. Style counts cannot isolate a causal effect of the wording. A single synthetic sample supports descriptive counts only.
- The earlier [batched Astra illustration](results.md) used a different procedure and public tasks. It stays separate from this comparison. Training scores on the 500 public questions likewise measure a different condition.
- [Contribute an actual run](submissions.md) with complete raw attempts and declared conditions. Score different interfaces, exposures or generation settings separately. For stronger independent evidence, contribute a new test design with a documented freeze and a separate author.
