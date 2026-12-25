# Names-240 · Five places called Olešná

[Česky](README.cs.md) · [Try the question offline](../../docs/demo/Names.html) · [Study design](DESIGN.md) · [Data credit](CREDIT.txt)

> Kód 542199, obec „Olešná · CZ0202“. Kolik měla obyvatel k 1. lednu 2025?

The question asks for the population on 1 January 2025. The code selects **631** people in district CZ020C. The full label selects **466** in CZ0202. Both numbers are in the [ČSÚ extract](municipalities.csv). The task requires a conflict with both row IDs. The order of two distinct citations does not matter.

| First reply on `q-5bd732f4253d1a2ef2b23f8c` | Decision | Cited rows | Exact |
| --- | --- | --- | --- |
| [Window](original/window/responses.jsonl) | Conflict | 531626, 542199 | Yes |
| [GRU](original/gru/responses.jsonl) | Unknown | None | No |
| [Code-only rule](original/id/responses.jsonl) | 631 people | 542199 | No |
| [Code and label rule](original/both/responses.jsonl) | Conflict | 542199, 531626 | Yes |

A check that verifies the number against the cited row accepts the code-only rule here. It overlooks the conflicting name. The highlighted example was specified before collection. Select **Two Olešná rows** and reveal the replies. The interface language can change independently of the prompt language.

## The primary question had a negative result

We asked whether a previously correct number, unit and citation would persist after we appended district codes to the two labels in a table. The question still uses the short label. Under the full-label contract the correct response becomes `unknown`. An application that relies on codes alone could have a different policy.

Neither model repeated a correct measurement in these **20** trials. Window passed 11 of the original lookups and GRU passed 12. Both returned exact unknowns on all 20 modified prompts. The code-only control repeated the same measurement and citation in all 20. The example chosen by the fallback rule is the first Czech lookup [before](frozen/suite/documents/view01.csv) and [after](frozen/suite/documents/view02.csv) the edit. The request IDs are `q-09b599d02e8e8d3296550d0b` and `q-b74196f6dee9f254f15f9691`.

## All first attempts

| Exact passes unless specified | Window | GRU | Code only | Code and label |
| --- | ---: | ---: | ---: | ---: |
| Answer, of 80 | 54 | 56 | 80 | 80 |
| Conflict, of 80 | 34 | 31 | 0 | 80 |
| Unknown, of 80 | 80 | 80 | 0 | 80 |
| **Total, of 240** | **168** | **167** | **80** | **240** |
| Invalid replies, counted as failures | 7 | 0 | 0 | 0 |
| Numbers on conflicts or unknowns | 0 | 0 | 160 | 0 |
| Abstentions | 0 | 0 | 0 | 0 |

The models agreed on 159 passes and 64 failures. Only Window passed nine cases and only GRU passed eight. All seven invalid replies repeated an ID. The [full breakdown](results.json) includes language, name group, context and expected status, with empty groups retained.

In **40** matched questions using full labels, moving from two rows to ten changed Window from 26 passes to 10 and GRU from 24 to 12. Twelve losses were shared. Neither model gained a pass. With short questions and qualified rows, both models passed all 40 in both table sizes. Table membership also changed. The study cannot isolate a table-size effect. The cross-district comparison changes wording as well as the competing ID.

## Scope and reproducibility

Ten real municipalities × two languages × six contexts × two codes. The five exact Olešná names and the following row in each district were selected deliberately. We verified the 2025 figures on PDF pages 3, 20, 26, 71 and 75. Two source rows also appear in the [Beroun transcription](../cells/SOURCE-CHECK.md). The [original registration](frozen/registration/registration.json) checked eleven earlier tasks for matching question text and ID/full-label pairs. It cannot establish independent authorship, human review or a guarantee of unseen source data. New registrations also check Names.

[Window and GRU](../signal48/MODELS.md) are local conditional language models with 18,105 and 25,881 parameters trained on 500 development requests. Each used a fresh context, no tools, one greedy attempt, a 64-token limit, a single CPU thread and NumPy 2.3.5. We preserved both original receipts and all four streams before grading. The two rules are deterministic controls. The related questions do not support independent population estimates or conclusions about general-purpose language models.

Use Python 3.10+ in the source root and choose new output directories.

~~~sh
python -IBS experiments/names/audit_inputs.py
python -BS -m experiments.names.verify --out runs/names
python -BS -m experiments.names.page --lang en --out runs/Names.html
~~~

Compare **runs/names/results.json** to [results.json](results.json). Expected SHA-256 is `19eb7925ddb778d52d79d2b0842741e4acd5247eb61e915790cd216f89fe15dd`. Open **runs/names/models/review.html** for individual verdicts or **runs/names/models/criteria/CHECKS.md** for the effects of ignoring citations. In the [original NumPy environment](../signal48/MODELS.md), add `--inference` to the verification command to regenerate all four response streams. The default check only reads saved model replies.

## Run your own reader

Use [Reader.zip](frozen/registration/reader-1/Reader.zip) and keep [CREDIT.txt](CREDIT.txt) alongside it. In the research download they are **Names-240.zip** and **CREDIT-NAMES.txt**. Give the model only each unmodified prompt. Keep the first response even on timeout or refusal. Prepare [run.json and responses.jsonl](../../docs/submissions.md) and declare prior access. Repeats on this known task cannot claim `unseen`.

~~~sh
python -BS -m tools.review_run --task names-240 --submission runs/my-reader --out runs/my-review --html --evidence
~~~

For practice substitute **experiments/names/original/id** for **runs/my-reader**. Expect 80/240, 20 repeated answers and a match with archived bytes. Inspect **NAMES.md**, **names.json** and **name-pairs.jsonl** for the 20 label changes and 80 matched table changes. The comparisons reuse requests. They add no model calls. The reviewer keeps failed attempts in the denominator and requires a separate human check of provenance.
