# Which rows prove the answer?

[Česky](evidence.cs.md) · [Classic scoring](scoring.md) · [Recorded district edits](../experiments/edits/README.md)

[Open the price example](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#en) or choose **Practice → Which rows prove the answer?** in **Veritas-Languages.html** offline. Leave row B selected. The Wednesday price for plan P is 10 JPY. A and B each establish it. Choose **Exclude B**. The amount is still correct, but B can no longer support this answer. Choose A alone to repair it.

The **22 English and Czech exercises** are constructed checks. The Sokolov question uses two [published ages](../experiments/districts/CREDIT.txt). Its follow-up displays actual recordings on the full table separately. The app checks examples locally. Choose **Paste JSON** to copy just the question and try a reply. Only the structured Python mode below accepts new tables for these exercises. Existing CSV workspaces and frozen benchmarks retain their original rules.

## Try it offline

Use Python 3.10+ from the **developer** folder or install the supplied wheel. No model or network is needed. Use fresh folders.

~~~sh
python -BS -m veritas.evidence demo --out exercise
python -BS -m veritas.evidence score --cases exercise/cases.jsonl --predictions exercise/review/worked.jsonl --out first-check
~~~

For an installed wheel use `python -m veritas.evidence` or `veritas-evidence`. The **22/22** check uses generated example answers. It is not a measurement of a reader. For real tests give the respondent **only reader/**. That directory contains the questions, explicit constraints, tables and instructions. Do not send **review/** or the source project. Keep the first replies and report which model, revision, inputs and settings produced them. These examples are public development material. They are unsuitable as an unseen holdout.

## Bring your own table

Save the following single line as **my.jsonl**. Each record specifies a closed table, the operation, the exact criteria and citation bans. Every field shown is required. All numeric inputs are plain decimal strings. Blank, repeated and unknown IDs are rejected in the task definition. Row IDs are unique across both sides of a join.

~~~json
{"id":"q1","op":"price","rows":[{"id":"A","plan":"P","days":["Mon","Tue","Wed"],"value":"10","unit":"JPY"},{"id":"B","plan":"P","days":["Wed","Thu","Fri"],"value":"10","unit":"JPY"},{"id":"C","plan":"Q","days":["Mon","Tue","Wed","Thu","Fri"],"value":"10","unit":"JPY"}],"query":{"plan":"P","day":"Wed","policy":"any","evidence":"one","also":null},"exclude":[]}
~~~

Save one reply per ID in **mine.jsonl**. The same record can pass a Wednesday lookup and fail a Tuesday one.

~~~json
{"id":"q1","status":"answer","value":"10","unit":"JPY","citations":["B"]}
~~~

~~~sh
python -BS -m veritas.evidence prepare --cases my.jsonl --out checked
python -BS -m veritas.evidence score --cases checked/cases.jsonl --predictions mine.jsonl --out report
~~~

Try `"exclude":["B"]` in a new copy. Keep the reply unchanged. The second run should now fail on evidence. For repeat runs pass `--expect-cases-sha256` with the **cases_sha256** from the original **inventory.json**. It pins the exact bytes of the prepared cases file. Compare the language and reader file hashes as well. A checksum cannot attest that a model actually received a particular prompt.

## Read the result

- **answer_correct** checks both the value and unit against at least one permissible answer. Units are case sensitive. Numeric replies may use a decimal point or comma. Decimal comparisons do not round through binary floating point. An `argmax` reply gives the entity name exactly.
- **evidence_sufficient** means the submitted rows contain a complete acceptable group for some answer.
- **evidence_exact** requires exactly one acceptable group. Order is irrelevant. Repeated IDs are malformed.
- **joint** means the selected rows contain a proof of the particular submitted value and unit.
- **passed** requires the correct answer and the **exact group for that answer**. A correct number and another valid answer's evidence cannot be combined. If two routes are R1+R2 and R3+R4, R1+R4 cannot connect them. R1+R2+R4 proves a route but cites one extra leg.
- **overlap** reports how many submitted IDs match one complete reference, plus the submitted and required counts. Divide the matched count by the submitted count for precision or by the required count for recall when the denominator is nonzero. The group with the highest evidence-only F1 is used, with canonical ordering for ties. Partial overlap never earns a pass.
- **repair** gives one nearby complete alternative. It never rewrites the submitted answer. **keys.jsonl** preserves all alternatives, including tied winners.
- Exit **0** means success, **1** means at least one scored failure and **2** means a design, file or input problem. A malformed identifiable reply still counts as a failure. Missing, extra or repeated question IDs, invalid JSON or duplicate fields stop scoring. Empty lines are not ignored. The output includes a file manifest and is never appended to an older report.

## Operation contract

Start from **exercise/cases.jsonl** for the exact field names. These rules read structured fields. They do not infer constraints from arbitrary prose or judge the internal reasoning of a reader. The operation is specified by the task, recomputed from the table and shown in each result. A reply is evaluated on its final answer and evidence.

| Operation | Examples | What is required |
| --- | --- | --- |
| `lookup` | e01, e02 | One row matching code, label and year. Equivalent snapshots count independently. Disagreement blocks the task. |
| `price` | p01–p09 | Match plan and day. `any` requires agreement, `unique` rejects overlaps and `first` uses explicit table priority. `also` restricts the cited row to another day. `one` needs one row, `all` and `audit` need every applicable row, `trace` cannot be established from a price list. |
| `count` | e03, e13 | Count distinct entities in the requested group strictly above the threshold. `contributors` cites every counted row, including no rows for zero. `all` cites every row in the group so omissions can be checked. |
| `join` | e04 | One place name row and one age row linked by the same code in the requested year. A name with multiple codes needs disambiguation. |
| `argmax` | e05 | Name one entity at the maximum and cite its own row. Either tied winner works with the corresponding ID. |
| `maximum` | e06–e09 | `one` cites one winner. `winners` cites all tied winners. For `prove` the roster is known but only cited scores are visible. One winner at a trusted hard cap suffices, otherwise cite the whole group. |
| `route` | e10 | Cite both legs of a connected path via one intermediate. This is a closed, untimed graph. |
| `at_most` | e11 | One observation at or below the limit, paired with its own value. |
| `duplicate` | e12 | Show a repeated value with two different, matching observations. |

A restriction on what may be **cited** never withdraws a rule. Conflicting prices must be resolved independently of a citation ban. `prepare` blocks the entire reader export and records a reason per affected question if any task has no rule, no permitted citation, ambiguous values, violated assumptions or missing evidence of an actual selection. A blocked question is never scored as a reader mistake. This mode does not turn a contradiction into permission to choose either price. The classic conflict and unknown tasks remain available in the original benchmark.

Use at most 1,000 questions per run, 256 rows per table, 4,096 eligible groups per question and 8 MiB per input file. Counts and comparisons assume one observation per entity per group, no missing observations and consistent units. Explicitly record the table scope and review its completeness before using the metric. A truncated source can give a wrong count even with perfect software.

## How we check the checker

[Andrei (Kreout)](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/2) proposed the same-value trap, equivalent records, derived counts and joins. [John6666](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/4) suggested conditional price overlaps, complete alternatives and value interventions. The new mode uses independent fixtures and a separate hand-written answer table. Neither comment establishes a wrongly rejected response in the original Districts study.

On six fixed price questions with three candidate IDs, **7 replies pass and 11 fail**. A check for the same price and currency alone accepts 11 invalid replies. Always selecting the first valid ID rejects one legitimate alternative. Complete matching gets all 18 decisions right. This diagnostic is deliberately small. The release check enumerates all six price row orders, every row subset for the selected answer candidates and negative controls.

Rechecking **384 archived replies** to answerable Districts questions gives the original verdict in all 384 cases. All **60 correct values with a wrong source** still fail. These are stored first replies scored again. Independent tests cover 3,456 price configurations, 36 join configurations and agreement with SQLite for counts and maxima.

~~~sh
python -BS -m tools.evidence_audit
python -BS -m tests.test_evidence_browser
python -BS -m experiments.edits.prefix
python -BS -m unittest tests.test_evidence_properties
~~~

The second command requires Node.js. The third checks the recorded sensitivity probes without regenerating replies. [Full instructions and limitations](../experiments/edits/README.md) cover repeating the two small neural readers. A supported answer cannot by itself prove what a model copied or how it reasoned.
