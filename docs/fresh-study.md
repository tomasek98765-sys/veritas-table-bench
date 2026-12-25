# Register a new comparison

[Česky](fresh-study.cs.md) · [System fields](submissions.md#describe-the-reader) · [Assignment checks](assignments.md) · [Public results](submissions.md#recompute-a-contribution)

Use a trusted companion source checkout and Python 3.10 or later. This tool runs offline. It creates a separate assignment per reader, checks for overlap with twelve known tasks and records the settings before anyone collects replies. Each reader then receives only its own inputs.

For an existing public study use **tools.review_run**. Historical first runs retain their own plans. This tool is for a new set of questions.

## Rehearse on a table you can disclose

Start with a UTF-8 CSV named **local.csv** with columns **id,label,value,unit** and at least three different rows. Give each row a distinct ID and label. Use decimal points. Choose data whose use you can authorize. These commands create paired Czech and English questions and exercise the full registration path using two deterministic rules.

~~~sh
python -BS -m veritas build --table local.csv --lang paired --out runs/questions
python -BS -m tools.fresh_study plan --suite runs/questions --practice --out runs/registration
~~~

Copy the printed **registration SHA-256** to a trusted record outside the output. Replace `REGISTRATION` in the next commands with those 64 characters. This digest covers the plan, input checks, reader order and both assignments. It differs from each reader's own assignment digest. An operator can [check an assignment](operator.md) with its separate digest before collection.

~~~sh
python -BS -m tools.fresh_study check --suite runs/questions --registration runs/registration --sha256 REGISTRATION
python -BS -m veritas study example --packet runs/registration/reader-1/Reader.zip --method id --out runs/id
python -BS -m veritas study example --packet runs/registration/reader-2/Reader.zip --method both --out runs/both
python -BS -m tools.fresh_study score --suite runs/questions --registration runs/registration --sha256 REGISTRATION --run runs/id --run runs/both --html --out runs/report
~~~

Open **runs/report/review.html**. Compare **changes.json** with **evidence/reader-1/EVIDENCE.md**. A number can be in the table and still be unwarranted. **junit.xml** counts reader failures. Successful verification keeps those failures. **--practice** declares public exposure. No data are published. Retire this exercise from any future first evaluation of those readers.

## Register a real comparison

Use the [offline review sheet](key-review.md) before registration if you want to compare a second reading with the reference key. Add **--key-review runs/review.json** to the plan command to require a complete match. Keep **key-review.json** with the evaluator. Do not send it to the readers.

1. Keep test data and references outside training, tuning and demonstrations. Check the source license. Review translations, contradictions, missing data and correct citations before answering. Have an independent person check the key. Keep a dated record of the review, methods, model versions and evaluator revision.
2. Prepare one [system definition](submissions.md#describe-the-reader) per reader. Omit the date while planning. Supply actual version identifiers and known settings. The plan requires matched interfaces and exposure, plus identical generation parameters when applicable. Put the baseline first. Additional training sets belong in **--disjoint-from**. Repeat that flag in order on all three steps.
3. Replace the practice command with the one below on your new, trusted suite. Add **--require-wordings 2** if each query in each language has exactly two phrasings. The saved plan carries this choice through verification and scoring.

~~~sh
python -BS -m tools.fresh_study plan --suite data/new --system readers/a.json --system readers/b.json --disjoint-from data/train --out runs/new
~~~

4. Save the registration digest independently before collecting any replies. Verify it with the original suite. Give each operator only one folder, **reader-1/** or **reader-2/**, and the corresponding assignment digest through a separate trusted channel. Supply any required data credits separately. The evaluator keeps **registration.json**, **plan.json**, **PLAN.md** and the source suite including the key.
5. [Collect the exact first attempts](operator.md). Use a fresh context for every request. Keep unusable replies and confirmed failures. Do not retry an uncertain call or replace an answer. One submission contains only **run.json** and **responses.jsonl**. Keep the order fixed.

~~~sh
python -BS -m tools.fresh_study check --suite data/new --registration runs/new --sha256 REGISTRATION --disjoint-from data/train
python -BS -m tools.fresh_study score --suite data/new --registration runs/new --sha256 REGISTRATION --disjoint-from data/train --run runs/a --run runs/b --html --out runs/new-report
~~~

Check the digest when the plan is first issued and again before relying on the result. To validate all submissions without scoring them, append the same **--run** arguments to **check**. A changed record, task or assignment returns exit status 2. A successful **score** checks the inputs and writes the report. Assess model failures separately.

## What the overlap check covers

The original 0.3.0 checks cover Public-500, Depots-864 and its six wordings, Tables-576 and Territories-80. This companion also verifies the registered [Signal-48](../experiments/signal48/README.md), [Districts-576](../experiments/districts/README.md), [Filters-756 and Order-1512](filters.md), Beroun-576, Placement-768 and Names-240 inputs. It checks all four development suites, the archived indexes and all seven companion studies regardless of the declared exposure. Depots overlaps its wording set. Order reuses the rows and selectors from Filters. Placement reuses 192 direct Beroun questions. Names reuses two source rows from Beroun. The original receipts preserve the nine-task screen for Beroun and the eleven-task screen for Names. New plans cannot request either historical exception. Keep counts separate. For a registration made with an older screen, retain its original evaluation code and record the coverage.

Shared question text or an ID and label pair appearing in rows or selectors can block registration. Comparisons normalize canonical Unicode equivalents, case and whitespace in text and labels. ID case stays significant. Even an absent row named in a question can recur elsewhere. A rejected registration leaves the old data intact. Use a public replication for a reused task.

This check cannot detect all paraphrases, translations, related sources, prior model training or access outside the recorded studies. A matching digest does not establish a timestamp or prove who answered. Keep human provenance review separate. The [original planning commands](plans.md) remain available for reproducing earlier protocols.
