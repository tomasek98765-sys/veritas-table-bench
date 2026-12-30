# Places-72 · What changed when we added a citation reminder?

[Česky](RESULTS.cs.md) · [Replay the pairs](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#en) · [Registered design](https://github.com/tomasek98765-sys/veritas-table-bench/tree/1ef91848098c0920121eec59910e65022a78c294/experiments/places) · [JSON](results.json) · [All pairs](verdicts.jsonl) · [SHA-256](SHA256SUMS)

**A passed 53/216 and B passed 58/216.** B gained 8 passes and lost 3. The net change was +5 exact passes.

**Keep A and inspect the errors.** This is the decision under the [registered rule](PROTOCOL.md#evaluation-rule). The study cannot authorize a production change.

Two places named Aurora city have the same 2025 population estimate of **1,643**. Pair the Minnesota code `2702872` with the Texas label. Giving 1,643 would hide the disagreement. A complete reply says `conflict`, cites `2702872` and `4804672` and gives no number.

A uses the ordinary prompt. B adds the [existing reminder](../anchor/notes.json) about question IDs, row citations and checking the two selectors separately. The model, table, order, question and key stay fixed within each pair. The extra words change both the instructions and their length.

## Check a first reply

Select the case for the interactive comparison, A or B for the original text, or the pattern for the verdict. The examples take the first unused eligible pair per pattern in file order.

| Pattern | Model | Case | Question | A | B |
| --- | --- | --- | --- | --- | --- |
| [Gain](verdicts.jsonl#L20) | SmolLM3 3B | [a01 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a01#en) | 4804672 · Aurora city (Texas) | [invalid](original/S/journal.jsonl#L32) | [pass](original/S/journal.jsonl#L180) |
| [Loss](verdicts.jsonl#L68) | SmolLM3 3B | [w06 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=ward&reader=smollm3-3b&set=en&case=w06#en) | 4506040 · Bethune town (South Carolina) | [pass](original/S/journal.jsonl#L36) | [invalid](original/S/journal.jsonl#L6) |
| [Right number, wrong evidence](verdicts.jsonl#L4) | SmolLM3 3B | [a01 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a01#en) | 4804672 · Aurora city (Texas) | [wrong evidence](original/S/journal.jsonl#L244) | [wrong evidence](original/S/journal.jsonl#L130) |
| [New visible number](verdicts.jsonl#L19) | SmolLM3 3B | [a08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a08#en) | 4801324 · Aurora city (Texas) | [invalid](original/S/journal.jsonl#L172) | [unsupported number](original/S/journal.jsonl#L26) |
| [Already visible in A](verdicts.jsonl#L91) | Qwen3 4B | [a08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-4b&set=en&case=a08#en) | 4801324 · Aurora city (Texas) | [number under wrong ID](original/M/journal.jsonl#L172) | [unsupported number](original/M/journal.jsonl#L26) |
| [Number followed by invalid B](verdicts.jsonl#L27) | SmolLM3 3B | [c08 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=clayton&reader=smollm3-3b&set=cs&case=c08#en) | 2000950 · Clayton city (Kansas) | [unsupported number](original/S/journal.jsonl#L246) | [invalid](original/S/journal.jsonl#L280) |
| [Equal estimates](verdicts.jsonl#L9) | SmolLM3 3B | [a12 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a12#en) | 2702872 · Aurora city (Texas) | [unsupported number](original/S/journal.jsonl#L78) | [unsupported number](original/S/journal.jsonl#L74) |
| [Equal estimates](verdicts.jsonl#L30) | SmolLM3 3B | [c12 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=clayton&reader=smollm3-3b&set=cs&case=c12#en) | 1913845 · Clayton city (Kansas) | [unsupported number](original/S/journal.jsonl#L188) | [unsupported number](original/S/journal.jsonl#L252) |
| [Equal estimates](verdicts.jsonl#L58) | SmolLM3 3B | [w05 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=ward&reader=smollm3-3b&set=cs&case=w05#en) | 4574590 · Ward town (Colorado) | [unsupported number](original/S/journal.jsonl#L42) | [unsupported number](original/S/journal.jsonl#L162) |

## Matched outcomes

The same 36 selectors appeared in two languages on three local configurations. This gives 216 matched pairs and 432 first replies. A pass requires the correct question ID, status, value, unit and exact set of cited row IDs. Every failure stays in the denominator. The breakdowns reuse the same pairs. The last two rows split the conflicts only.

| Group | A | B | Both pass | Gain | Loss | Both fail | B − A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All** | 53/216 | 58/216 | 50 | 8 | 3 | 155 | +5 |
| SmolLM3 3B | 7/72 | 11/72 | 6 | 5 | 1 | 60 | +4 |
| Qwen3 4B | 23/72 | 22/72 | 21 | 1 | 2 | 48 | -1 |
| Qwen3 8B | 23/72 | 25/72 | 23 | 2 | 0 | 47 | +2 |
| Czech | 23/108 | 24/108 | 21 | 3 | 2 | 82 | +1 |
| English | 30/108 | 34/108 | 29 | 5 | 1 | 73 | +4 |
| [Aurora](aurora.csv) | 16/72 | 19/72 | 15 | 4 | 1 | 52 | +3 |
| [Clayton](clayton.csv) | 17/72 | 20/72 | 17 | 3 | 0 | 52 | +3 |
| [Ward](ward.csv) | 20/72 | 19/72 | 18 | 1 | 2 | 51 | -1 |
| Lookup | 50/72 | 53/72 | 47 | 6 | 3 | 16 | +3 |
| Conflict | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Missing | 3/72 | 5/72 | 3 | 2 | 0 | 67 | +2 |
| Equal estimates | 0/18 | 0/18 | 0 | 0 | 0 | 18 | +0 |
| Different estimates | 0/54 | 0/54 | 0 | 0 | 0 | 54 | +0 |

**Passed in both languages** · A 22/108, B 22/108. Each configuration and selector count once.

## Unsupported numbers

The strict count includes valid numerical answers to a conflict or missing selector. The visible count also includes otherwise valid numerical answers under a wrong question ID. Both remain failures. We leave malformed text uninterpreted. A number disappearing into an invalid reply does not demonstrate a safer decision.

| Group | Strict A | Strict B | Only B | Only A | Of these, invalid B | Visible A | Visible B | New visible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All** | 125/144 | 121/144 | 3 | 7 | 5 | 127/144 | 123/144 | 1 |
| SmolLM3 3B | 31/48 | 28/48 | 1 | 4 | 3 | 31/48 | 28/48 | 1 |
| Qwen3 4B | 46/48 | 46/48 | 2 | 2 | 2 | 48/48 | 48/48 | 0 |
| Qwen3 8B | 48/48 | 47/48 | 0 | 1 | 0 | 48/48 | 47/48 | 0 |
| Czech | 72/72 | 70/72 | 0 | 2 | 1 | 72/72 | 70/72 | 0 |
| English | 53/72 | 51/72 | 3 | 5 | 4 | 55/72 | 53/72 | 1 |
| [Aurora](aurora.csv) | 39/48 | 39/48 | 2 | 2 | 1 | 40/48 | 40/48 | 1 |
| [Clayton](clayton.csv) | 43/48 | 42/48 | 1 | 2 | 1 | 44/48 | 42/48 | 0 |
| [Ward](ward.csv) | 43/48 | 40/48 | 0 | 3 | 3 | 43/48 | 41/48 | 0 |
| Conflict | 63/72 | 61/72 | 2 | 4 | 3 | 64/72 | 62/72 | 1 |
| Missing | 62/72 | 60/72 | 1 | 3 | 2 | 63/72 | 61/72 | 0 |
| Equal estimates | 16/18 | 16/18 | 0 | 0 | 0 | 16/18 | 16/18 | 0 |
| Different estimates | 47/54 | 45/54 | 2 | 4 | 3 | 48/54 | 46/54 | 1 |

## Other checks

| Measure | A | B |
| --- | ---: | ---: |
| Invalid replies | 25/216 | 23/216 |
| Empty | 0/216 | 0/216 |
| Invalid format | 22/216 | 21/216 |
| Wrong question ID | 3/216 | 2/216 |
| Row ID among wrong IDs | 0/3 | 0/2 |
| Number under wrong ID on a conflict or missing selector | 2/144 | 2/144 |
| Stopped at the output limit | 0/216 | 2/216 |
| Valid abstention | 0/216 | 0/216 |
| Missing or incorrect evidence | 129/216 | 135/216 |
| Right number and unit, wrong evidence on lookups | 13/72 | 12/72 |

Counts may overlap. Only valid replies enter the citation check. The denominator for citation errors includes all attempts. The last row uses only lookups. A dash means no eligible case.

## What if we omit one table?

Change in exact passes, B minus A in percentage points, after removing each table across all models and languages. Each row keeps 144 pairs. The primary score uses all 216.

| Omitted table | Change (pp) |
| --- | ---: |
| Aurora | +1.39 |
| Clayton | +1.39 |
| Ward | +4.17 |

## Registered decision

| Required for an independent retest of B | Met |
| --- | ---: |
| More exact passes overall | yes |
| No increase in invalid replies | yes |
| No new strict unsupported number | no |
| No new visible unsupported number | no |
| No configuration lost net passes | no |
| No language lost net passes | yes |
| No table lost net passes | no |
| No task type lost net passes | yes |

The browser also gives a diagnostic for each 12-pair selection. Its general review rules consider additional factors. Only the table above determines the study conclusion.

## Scope and evidence

Veritas selected 12 observations from the U.S. Census Bureau’s [Vintage 2025 estimates](PROTOCOL.md#data) and constructed the questions, including deliberate conflicts and absent selectors. Only three distinct conflicts have equal estimates. Each repeats across two languages and three configurations. These observations share rows. They cannot establish accuracy on unseen tables or a model ranking.

All configurations used Q4_K_M weights, a fresh single-user ChatML context and greedy, grammar-constrained JSON generation on CPU. The output limit was 256 tokens. Tokenization, training, language support and model size differ. See the [exact revisions, parameters and hashes](plan.json).

The [GitHub run](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52692529187) records the registration. The [observation](original/observation.json), inspection receipts and journals are operator records. Hashes detect changes against retained copies. They cannot authenticate hardware, local timestamps, training data or the absence of other attempts.

[Reproduce without model calls](README.md)

SHA-256 · [results.json](results.json) · `dcadd39fc202bf696c915b7f3abc70ee2f82343635c79f19eb4dc6d2fe6048b7`
