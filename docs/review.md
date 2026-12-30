# Did the prompt change help?

[Česky](review.cs.md) · [A/B trials](prompt-trials.md) · [CI checks](ci.md) · [Recorded evidence](../experiments/anchor/RESULTS.md)

Open the local `Veritas-Languages.html`, choose **Test AI** and open the recorded **Anchor-72 II** comparison. Expand **Results by group**. The app works offline. The figures come from the stored first replies released with 1.6.

| Same questions | Prompt A | Prompt B | Newly correct | Lost | Net |
| --- | ---: | ---: | ---: | ---: | ---: |
| Czech | 1/180 | 9/180 | 8 | 0 | +8 |
| English | 13/180 | 11/180 | 0 | 2 | −2 |
| Overall | 14/360 | 20/360 | 8 | 2 | +6 |

B added a reminder about the question ID and citations. Its six extra passes all came from lookups after accounting for losses. Neither instruction passed any of the 120 conflict or 120 missing-data attempts. Inspect the losses and new unsupported numbers before adopting the change.

## Follow one number

Open the English ferry table, Qwen2.5 0.5B Instruct, question **f08** in the [recorded example](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#en). Both replies supply `0 km` without supporting evidence. A has a wrong question ID. Only B enters the strict unsupported count. Both fail the question.

Of the **65** numbers newly counted as unsupported in B, **33** were already visible under a wrong ID in A. The other **32** followed unreadable replies. A separate comparison that includes otherwise valid wrong-ID replies finds **32** newly visible unsupported numbers. An unreadable reply gives no basis for inferring what the model meant. Ten strict unsupported numbers disappear into invalid replies. All ten need inspection.

## Reproduce the review without inference

Use Python 3.10+ in the source checkout. In the full ZIP the source folder is `developer`. Start with unused output folders.

~~~sh
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m veritas.world review runs/anchor/A/ferries/en/test.json --out runs/one
python -BS -m veritas.world review runs/anchor/A/ferries/en/test.json runs/anchor/A/ferries/cs/test.json --out runs/two
~~~

For all 30 files, run this from the same directory. It also works in shells that do not expand wildcards.

~~~sh
python -BS -c "from pathlib import Path; from veritas.world.cli import main; raise SystemExit(main(['review', *sorted(map(str, Path('runs/anchor').glob('*/*/*/test.json'))), '--out', 'runs/whole']))"
~~~

The folder contains `review.json`, `review.md`, `review.cs.md` and `SHA256SUMS`. Review a single completed guided test to compare up to five readers by task. Only a genuine two-instruction trial gets a prompt recommendation. A failed gate returns exit 1. A successful review returns exit 0 even if the recommendation is to investigate. Missing or incompatible inputs return exit 2 and no partial report.

## Use your own tables

- Pick a second column explicitly if labels repeat. With fields `code,place,state,count,unit`, choose `place` as the label and `state` as the qualifier. The full label becomes `Aurora city (Minnesota)`. The qualifier appears in the prompt. Confirm both selectors in the preview. Remaining duplicates are rejected.
- Use the **same reader name** for each configuration across all tables and languages. Keep a separate private record of the precise model revision, parameters, wrapper and collection settings. A matching name alone cannot authenticate them. Use a fresh context and keep each first attempt, including failures.
- In **Compare several A/B tests**, select all completed private test JSON files at once. The limit is 12 MiB per file and 64 MiB total in the browser. The CLI accepts the paths separately. Use the same mode and the same two instructions everywhere. The built-in translated reminder is recognized across languages. Other instructions must match literally.
- Supply each reader × table × language combination once. Each table needs identical ordered rows across its cells. Separate tables cannot reuse the same ID and label pair. A focused retest remains available on its own and cannot be pooled. An internally complete subset can still omit an entire reader or table. Check it against your plan.
- Reader and table labels R1, T1 and so on follow first appearance in the selected input order. The grid exports only counts and group identifiers as JSON or script-free HTML. Even aggregates can reveal information about small groups. Review the export before sharing. Keep original tests separately for audit.

Try the [four-row CSV](../examples/review/places.csv) from the [U.S. Census Bureau 2025 population estimates](../experiments/places/PROTOCOL.md). The two cities named Aurora each have an estimate of 1,643 residents. The state and row ID determine which citation is correct. The command creates both sets of prompts and a private blank test. It sends nothing.

~~~sh
python -BS -m veritas.world trial --table examples/review/places.csv --columns code place count unit --qualifier state --language en --mode all --reader local-01 --out runs/prepared
~~~

## Interpret the result

- **Accuracy by task** counts strict passes over all attempts in that task. An invalid reply and an explicit abstention both fail and are shown separately. Select an underlined count to inspect failures for that reader. A dash means no eligible case.
- **Consistency** requires every recorded view and translation of a selector to pass. Four presentations and two languages can produce eight attempts for one selector. Count it once per table. The primary paired total still counts every attempt, so larger tables have more weight.
- **Small sample** appears below 20 distinct selectors. At equal weights, one question then accounts for more than five percentage points. The 95% Wilson interval uses the number of consistent selectors and assumes independence. Shared rows, deliberate selection and translated questions can violate that assumption. It gives a scale for uncertainty and has no role in the decision rule. No interval here estimates the paired effect.
- **Sensitivity** reports the range of the change in exact percentage points when omitting one entire table at a time across readers and languages. For one table it removes one lookup plus its conflict control, or one missing selector, with all repetitions. A single block has no range. No attempt is dropped from the actual score.
- **Recommendation** prioritizes new strict or visible unsupported numbers, new evidence errors on a correct value, worse validity and hidden declines. A tie still needs inspection of individual changes. A gain limited to recovered invalid replies, a targeted retest, remaining invalid or visible risky replies, a small sample, losses or fragile gains calls for more testing. The strongest recommendation is an independent retest. Use the [explicit policy checks](ci.md) for your own requirements.

All percentages encoded with the `_bp` suffix use hundredths of a percentage point. Round halfway away from zero.

## Compare real place names

Open **Places-72** and choose **Show a conflict with equal values**. In the Aurora table both rows say 1,643. For case **a12** the Minnesota code and the Texas label disagree. Both citations are required and no number is justified. Try the same case with a different model or language. The [216-pair report](../experiments/places/RESULTS.md) uses the [registered study rule](../experiments/places/PROTOCOL.md) for the entire sample. This is separate from the diagnostic for the 12 pairs currently selected.
