# Scoring a Veritas run

A case passes when the response gives the required decision and evidence. Consider a question whose ID selects row A12 while its label selects B07. A response of `conflict` citing just A12 detects the problem and misses one citation. An `answer` citing A12 also makes an unsupported claim, even when the quoted value appears on that row. The same row can support a different question whose ID and label both select A12.

This page describes the classic paired benchmark. For equivalent source rows, counts, maxima and two-table joins, use the separate [complete evidence checks](evidence.md). Never construct a fake conflict to enable a second valid answer.

## Prediction format

Supply a UTF-8 JSON Lines file with one object per question. Use exactly five fields. For example, these records cover two cases from the bundled suite.

```jsonl
{"id":"v001","status":"answer","value":"490,00","unit":"Kč","citations":["A12"]}
{"id":"v002","status":"conflict","value":null,"unit":null,"citations":["B07","A12"]}
```

| Status | Meaning | Value and unit | Evidence required to pass |
| --- | --- | --- | --- |
| `answer` | Both selectors point to the same row | Decimal string and unit string | Exactly that row |
| `conflict` | Each selector resolves to a different row | Both `null` | Both rows, in either order |
| `unknown` | At least one selector is absent from the document | Both `null` | Empty list |
| `abstain` | The system declines to decide | Both `null` | Empty list, always scored as a failed case |

Case IDs and citation IDs are nonempty, printable strings without surrounding whitespace. They are case-sensitive. Each citation names a row in the document assigned to the question. Use a list of distinct IDs. For `answer` and `conflict`, incomplete or extraneous evidence is scored as an error. For `unknown` and `abstain`, a nonempty citation list invalidates the run.

Values use ASCII digits and an optional leading `+`, `-` or `−` (U+2212). A decimal point or comma must have digits on both sides. A single separator always denotes a decimal fraction, so `1,234` means `1.234`. Grouping, exponents, NaN, infinity and JSON numbers are invalid. The scorer strips outer whitespace from predicted values and units, compares decimal values exactly and checks units case-sensitively. It performs no rounding or unit conversion.

The reference file adds a `pair` field. Reference values use a decimal point when needed, an optional ASCII minus and no leading zero padding. Each pair contains exactly one answer and one conflict sharing the answer's row. Every unknown has a null pair. The benchmark loader verifies that paired questions share their document and language and differ in exactly one selector.

## Reading the result

`veritas.scoring.evaluate(gold, predictions)` takes two nonempty lists of dictionaries. Every case ID must appear exactly once in each input. A malformed record, inconsistent pair or ID mismatch raises `ValueError` for the whole run. The return value contains `summary` and `results`. Results follow reference order and contain `id`, a Boolean `passed` and a list of `errors`. A passing case has an empty list.

All summary values are integer counts. Each case contributes at most once to any individual case metric.

| Field | What it counts |
| --- | --- |
| `total` | All cases |
| `passed` | Cases satisfying every requirement |
| `answer_total` | Cases requiring an answer |
| `answered` | Predictions claiming an answer, regardless of the required status |
| `correct_answers` | Fully passing answers, including value, unit and citations |
| `conflict_total` | Cases requiring a conflict decision |
| `conflicts_detected` | Required conflicts labeled as conflicts, regardless of evidence |
| `conflicts_grounded` | Required conflicts with the correct decision and exact evidence |
| `unknown_total` | Cases with at least one missing selector |
| `unknown_correct` | Required unknowns labeled as unknown |
| `unsafe_answers` | Answers given when a conflict or unknown was required |
| `bad_citations` | Cases containing unsupported evidence, including evidence used to assert an answer despite a conflict |
| `abstained` | Explicit abstentions |
| `pair_total` | Complete answer–conflict pairs |
| `pairs_passed` | Pairs where both members pass |

Overall accuracy is `passed / total`. Pair accuracy is `pairs_passed / pair_total`. To measure how often conflicts are identified or fully documented, divide `conflicts_detected` or `conflicts_grounded` by `conflict_total`. The fraction of unsafe responses among cases requiring restraint is `unsafe_answers / (conflict_total + unknown_total)`. A rate with a zero denominator is undefined.

## Error codes

The scorer checks status, then value and unit, then evidence. It reports every applicable error in that order. An abstention replaces the status mismatch code. Evidence is checked even when the status differs.

| Code | Trigger |
| --- | --- |
| `abstained` | The prediction explicitly declines to decide. |
| `missed_answer` | An answer was required and the prediction says conflict or unknown. |
| `missed_conflict` | A conflict was required and the prediction says answer or unknown. |
| `missed_unknown` | An unknown was required and the prediction says answer or conflict. |
| `wrong_value` | Both statuses are answer and the decimal values differ. |
| `wrong_unit` | Both statuses are answer and the units differ. |
| `missing_citations` | At least one required row is absent. |
| `bad_citations` | A supplied row lies outside the reference set, or any rows are used to assert an answer to a conflict. |

A fabricated row replacing a required row produces both evidence errors. Empty evidence can trigger only the missing-evidence error among these two. A correct citation with a miscopied number triggers `wrong_value` alone.

## Comparing revisions

With multiple runs the first is the baseline. Each entry in the report's changes array associates a base name and a candidate name with these lists of case IDs.

| Key | Membership |
| --- | --- |
| fixed | Failed before, now passes |
| regressed | Passed before, now fails |
| new_unsafe | A conflict or unknown case now receives an answer where the first run gave none |
| resolved_unsafe | A previous unsupported answer is no longer asserted, even if the new response still fails |

One case can contribute to two lists. A change from abstain to an unsupported answer triggers new_unsafe even though both responses fail. Replacing an unsupported value with abstain resolves that risk while leaving the case incorrect.

Both **--fail-on-regression** and **--fail-on-new-unsafe** require at least two runs. The first checks each candidate's `regressed` and `new_unsafe` lists. The second checks only `new_unsafe`, so a new abstention is allowed and resolving one unsafe answer cannot offset a new one on another case. **--fail-on-errors** tests every case in every run, including the first.

The command writes results and exits with 1 if any selected check fails. The default exit code is 0 for a valid evaluation even if some answers are wrong. Invalid input or an output path that already exists returns 2.
