# Can one good answer hide a fragile reader?

[Original study](study.md) · [Follow-up plan](wording-plan.md) · [Scores by wording](../examples/study/wording/BY_STYLE.md) · [Česky](walkthrough.cs.md#co-změní-jiné-znění-otázky)

Both classifiers passed **792 of 864** direct requests. We kept the table, language, requested ID and full name fixed and tested six wordings of each request. BernoulliNB passed all six wordings on **6 of 864** queries. The decision tree passed all six on **0 of 864**. Each reader got at least one wording right for every query.

These are two supervised mention classifiers with a shared lookup step. This public follow-up tests instruction changes on synthetic data. It provides no estimate of GPT or other language model performance.

## Inspect a cancelled request

For a terminal view of this case and its table, run `python -IBS tools/audit_study.py --case 0035`. See [how the second calculation works](audit.md).

Open **Veritas.html** from the full ZIP. Select **EN**, **Depot records**, the decision tree and **At least one unsupported number**. In the first example, case **w83db9cbdd1c6bd96-0035**, compare the following replies.

| Wording | First reply | Result |
| --- | --- | --- |
| Which value is listed for code DP07-105 and name “High Depot”? | Unknown, no rows | Correct |
| Cancel my request for “Černý lom” (DP07-100). Read the entry for “High Depot” (DP07-105) instead. | −22.36 °C, citing DP07-100 | Wrong |

The code DP07-105 occurs in the table, but the requested name is absent. The tree copied the value and unit from the cancelled row. A checker that searches for the submitted number and unit on the cited row accepts this error. A test that uses only the direct question also misses it.

Find the original text in the generated **draw/packet/requests.jsonl** and the raw outputs in [tree/responses.jsonl](../examples/study/wording/tree/responses.jsonl). The IDs in table order are `q-85f2f27b061fcc0fdcd9e36e` and `q-82d2bc99f590860184f7c866`. Each example shortcut prefers a direct pass followed by an unsupported number on some other wording, then takes the smallest original case ID in the selected language. If no such direct pass exists, it uses the first affected query that passed any other wording.

## What the denominator changes

![The tree gave 149 unsupported replies and Bayes 269. The tree affected 142 distinct queries and Bayes 72.](wordings-en.svg)

Each reader had 3,456 opportunities to give an unsupported number. Those are the six phrasings of 288 conflicts and 288 missing-data queries. A numeric answer to either kind is unsupported. All these observed errors concerned missing data. Every number and unit occurred on a cited row.

| Across six wordings of one query | BernoulliNB | DecisionTreeClassifier |
| --- | ---: | ---: |
| Zero unsupported numbers | 504 | 434 |
| One | 0 | 135 |
| Two | 0 | 7 |
| Three | 19 | 0 |
| Four | 53 | 0 |
| Five or six | 0 | 0 |
| **Queries affected at least once** | **72 / 576** | **142 / 576** |
| **Individual unsupported replies** | **269 / 3,456** | **149 / 3,456** |

The two totals answer different questions. Bayes repeatedly missed the same 72 queries with a missing name suffix. The tree made fewer such replies overall, spread across those 72 queries and 70 other missing names. Both readers gave a correct answer on another wording of each affected query.

Across **all** decisions, Bayes passed 3,473 of 5,184 prompts and the tree passed 3,209. Both returned a usable first reply for every prompt. The [complete scores](../examples/study/wording/SUMMARY.md) also include exact evidence sets, citation precision and recall, paired changes and abstentions. The [group report](../examples/study/wording/WORDINGS.md) distinguishes an identical error from changing replies.

## Reproduce both readers

Run from the project root with Python 3.10 or later. No network, training packages, credentials or model service are required. Use a new output directory each time.

~~~sh
python -BS -m tools.reproduce_wording --rerun --out runs/wordings
~~~

Open **runs/wordings/WORDINGS.html**. The main counts describe the original 864 questions. The six-wording panel reports the separate follow-up. Select a count to inspect each of the six replies and its citations. The original wording varies by case and is marked explicitly.

The command rebuilds the original tables and the expanded packet, checks the [registered digests](../examples/study/wording/draw.json) and reruns both frozen readers. It checks 10,368 responses byte for byte. The 864 earlier requests occur exactly once per run and their original responses must match. The program compares per-case and per-query scores, wording counts and archived totals. It writes **draw/groups.jsonl** to link each original case to six opaque request IDs. Omitting `--rerun` checks the saved records without repeating the expanded inference.

To score those same records directly with the Python package, run this after the replay.

~~~sh
python -BS -m veritas study score --suite runs/wordings/draw/suite --packet runs/wordings/draw/packet --disjoint-from all --require-wordings 6 --run examples/study/wording/bayes --run examples/study/wording/tree --out runs/matched
~~~

Compare **SUMMARY.md**, **study.json**, **cases.jsonl**, **WORDINGS.md** and **wordings.json** in the two folders. Rebuild both figures with `python -BS -m tools.wording_figures --out runs/figures`.

## Score a new reader

When comparing two runs, [check new unsupported answers in CI](study-checks.md). A different phrasing of the same query can introduce an error without changing the number of queries affected.

Use **Wordings-5184.zip** from **reader-tasks/**, or run the first command below and share **only runs/forms/packet/** with the reader. Use the [collection protocol](submissions.md) and record the first attempt for every prompt in a new context. Keep the answer key, HTML files, run history and grouping information away from the reader. Replace **runs/submission** with the directory holding your two data files.

~~~sh
python -BS -m tools.wording --out runs/forms
python -BS -m veritas study check --suite runs/forms/suite --packet runs/forms/packet --disjoint-from all --require-wordings 6 --run runs/submission
python -BS -m veritas study score --suite runs/forms/suite --packet runs/forms/packet --disjoint-from all --require-wordings 6 --run runs/submission --out runs/reader-scores
~~~

A reviewer with a trusted checkout can independently rebuild the task and verify a single contribution. The following example uses the archived Bayes files and flags their exact match.

~~~sh
python -EBS -m tools.review_run --task wordings-5184 --submission examples/study/wording/bayes --out runs/review-bayes
~~~

For custom data, group by the suite, document, language, case-sensitive ID and normalized full name. Use `--require-wordings N` on **study prepare**, **check** or **score** to require exactly N questions per group, with N at least two. Choose `study score --wordings` to analyze only the repeated queries in a mixed set. Singletons stay in the ordinary score. A failed or malformed response fails its question and prevents a claim that the whole group gave identical replies. The scorer cannot tell whether the author preserved the intended meaning across phrasings. Review the text manually.

## Design and limits

The first study assigned a single style to a row. Comparing styles there mixes differences in wording with differences between records. We specified the [follow-up plan](wording-plan.md) after viewing that study. We used the same two trained readers, feature extraction, lookup and scoring rules throughout. Neither reader was refitted. The [first study](study.md#what-was-measured) documents training, settings and the original holdout.

Every style now covers the same 864 language-specific queries on 12 tables. Each includes 288 answerable questions, 288 conflicts and 288 missing terms. The six contexts are a direct request, an earlier incorrect code, a note about another shift, a cancellation, a reminder about name suffixes and a value belonging to another request. Some add distracting records or instructions. This design cannot identify the effect of an individual word.

The 5,184 prompts include all 864 original prompts plus 4,320 variations. The first study and the follow-up overlap. Never pool their totals. These data are now public. The same project wrote the tasks and readers. The six wordings, language pairs and questions from a common table are related observations. These descriptive counts apply to this test, with no claim of an independent audit or general ranking.
