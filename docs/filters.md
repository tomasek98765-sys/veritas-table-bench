# Missing rows and word order

[Česky](filters.cs.md) · [Register a new test](fresh-study.md) · [Review a public contribution](submissions.md#recompute-a-contribution)

## Try a table in one command

Use Python 3.10+ in the source checkout or the extracted **developer** folder. Choose a new output directory. This uses the standard library, two deterministic lookup rules and the four rows supplied with the project.

~~~sh
python -BS -m tools.filtered_tables --table examples/tiny.csv --demo --out runs/views
~~~

Open **runs/views/demo/review.html**. The first rule looks for a code and returns 24 unsupported numbers across 56 questions. The second checks the name too and passes all 56 here. See **demo/id/FILTERS.md** for comparisons and **demo/id/view-pairs.jsonl** for the paired decisions. The failures in **demo/junit.xml** are part of the example.

To compare the two word orders under identical table conditions, repeat the exercise in a different folder.

~~~sh
python -BS -m tools.filtered_tables --table examples/tiny.csv --orders --demo --out runs/orders
~~~

Inspect **runs/orders/demo/id/ORDER.md**. The first rule passes 64/112, the second 112/112. These simple rules are insensitive to this swap on the example. For each pair, the first-only and second-only columns expose changes that could cancel in the total. The rules read the exact prompt text and can fail on ambiguous natural language.

## Two studies on real rows

In the collection open **explore/Filters.html**. In the source tree open **docs/demo/Filters.html**. Switch between the two experiments at the top. The interface and question languages have separate controls. Expand the saved raw reply or full prompt to check the grade.

**Filters-756.** The Czech Statistical Office published populations on 1 January 2025. We used 55 municipalities from one page and removed one at a time. In the English example, the name Hulice disappears but code 529745 still points to Hvězdonice. Window reports 343 people. Both the number and code are real. With Hulice absent, the correct decision is unknown with no citations. A number-in-row check misses this error.

**Order-1512.** The first study prompted a follow-up on the same cases. Move the two intact name and code phrases. Keep the table, instructions and words fixed within a pair. The request ID changes. In the 54 English cases with only the name missing, Window passes 45 with the name first and 1 with the code first. There are 44 losses and no gains. GRU passes 54 and 52. In Czech both pass all 54 in either order. The sample was selected after seeing the first study. Different language versions also change instructions. Avoid causal claims about language.

| Exact passes including evidence | Window | GRU | Code + name rule |
| --- | ---: | ---: | ---: |
| Filters-756 | 701/756 | 754/756 | 756/756 |
| Order-1512 | 1439/1512 | 1504/1512 | 1512/1512 |

Both small neural generators were trained on 500 development requests. Each runs locally with greedy token selection. The first replies include malformed JSON and duplicate citations. The rules are separate controls. Cases share rows and prompts, so keep the two studies separate. The follow-up has prior exposure. There is no general-purpose model or independent external test in these results.

## What does an answer-only check miss?

This extra analysis was chosen after reading the results. Keep the original JSON, request ID, decision, value and unit checks. Ignore the citation field entirely. Count every attempt in both scores. This describes one precisely defined diagnostic judge.

~~~sh
python -EBS -m tools.review_run --task order-1512 --submission experiments/order/original/window --evidence --out runs/order-evidence
~~~

Read **runs/order-evidence/EVIDENCE.md**. Window would pass 1,481 of 1,512 instead of 1,439. All 42 extra passes are invalid replies. There are 32 correct unknown decisions with a repeated code and 10 correct conflict decisions repeating the same row. The remaining 30 invalid replies still fail the relaxed check. The separate GRU run gains six passes. The deterministic control gains none.

On the 54 English missing-name prompts with the code first, a judge ignoring citations accepts **33/54** Window replies. Strict grading accepts **1/54**. The other 32 repeat a code twice. Run **python -BS -m unittest tests.test_citation_gap** to check the original records and subgroup. Use **--fail-on-citation-gap** for exit status 1 after the report is saved if even one extra pass is found.

## Rebuild the reports from first replies

~~~sh
python -BS -m experiments.filters.verify --out runs/check-views
python -BS -m experiments.order.verify --out runs/check-order
~~~

Each command rebuilds the questions, checks receipts, recalculates every verdict and independently verifies the paired counts. Read **window/** or **gru/** in each output, or open **models/review.html**. Inspect the matching **DESIGN.md**, **frozen/plan.json** and **original/** in **experiments/filters/** or **experiments/order/**. With the pinned numerical environment, replace **-BS** with **-B** and append **--inference** to repeat generation.

For replication keep **experiments/filters/CREDIT.txt** with either reader ZIP. In the collection the same credit is named **CREDIT-MUNICIPALITIES.txt**. It describes the Czech Statistical Office source and our adaptations under CC BY 4.0. Give readers only the actual prompts. Review an authorized two-file submission with **tools.review_run --task filters-756** or **--task order-1512**. The original Filters run is preserved under its earlier plan. A new public contribution cannot claim a fresh holdout.

## Register your own matched comparison

Use a separate UTF-8 **local.csv** with columns **id,label,value,unit**. Choose at least four distinct IDs and names. Each adjacent pair trades places in one slot. The next row is a stable control, wrapping around on an even table. With five rows, the fifth serves only as a control or background. Check the generated questions, ambiguity, translations, key and permission to use every row before collection.

~~~sh
python -BS -m tools.filtered_tables --table local.csv --orders --out runs/input
python -BS -m tools.fresh_study plan --suite runs/input/suite --require-wordings 2 --system readers/a.json --system readers/b.json --out runs/plan
~~~

Follow the [registration guide](fresh-study.md) to prepare real system descriptions, preserve the digest, check exposure and collect first replies. Keep **suite/**, the source table and **factors.json** away from the readers. The complete **Reader.zip** still contains visible rows and may disclose the entire original table across prompts. Only use authorized data. Replace **REGISTRATION** below with the saved digest.

~~~sh
python -BS -m tools.fresh_study score --suite runs/input/suite --registration runs/plan --sha256 REGISTRATION --run runs/a --run runs/b --filtered-table local.csv --html --out runs/result
~~~

The evaluator rebuilds the mapping from the CSV and checks the requests and references before writing **evidence/reader-1/ORDER.md** and the second reader's report. To test missing rows with the original wording, omit both **--orders** and **--require-wordings 2**. Then read **FILTERS.md** in each reader's evidence folder. A practice run or a known packet must stay separate from a new unseen test.
