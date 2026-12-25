# What two readers can get wrong together

## Question

If two readers agree on an answer, cite the same row and the number is in that
row, how often do both still fail the exact check? Count the retained cases,
the mistakes left in them and the cost of sending everything else to review.

This is a **retrospective** analysis of archived first attempts. We have seen
individual results, including the Cheb/Sokolov error. This plan fixes how to
count before computing the new aggregates. The reader runs predate this
analysis. There is no new inference, training, prompt choice or threshold fit.

## Inputs

Use the complete paired submissions in this checkout, with no exceptions.

| Task | Pair | Data |
| --- | --- | --- |
| Districts-576 | Window, GRU | Czech district ages on two dates, constructed questions |
| Signal-48 | Window, GRU | earlier diagnostic with the same two specialized language models |
| Territories-80 | Bayes, Tree | Czech territorial statistics, constructed questions |
| Tables-576 | Bayes, Tree | generated tables |
| Depots-864 | Bayes, Tree | generated tables |
| Wordings-5184 | Bayes, Tree | six formulations of depot questions |

The last four use classifiers with the same feature representation. The first
two use small, task-specific neural generators with shared training data.
Neither pair represents independent human judgment or a general assistant.
The 500 development examples have no such archived pair. Keep the six
denominators separate. Questions reuse tables, translations, entities and
wordings. Do not pool them or interpret counts as independent samples.

## First pass without a key

Use only the exported reader assignment, two complete submissions and reader
software. Bind every result to the prompt and run digests. Check comparable
declared conditions and distinct declared systems. Record identical response
streams explicitly. Never infer independence from different declarations.

1. Keep invalid attempts, refusals and abstentions in the denominator. They
   cannot qualify, even when both readers time out or abstain.
2. **Decision and value** requires the same valid decision. For an answer,
   require equal exact decimals and trimmed units under the scorer's rules.
3. **Same citations** also requires the same unordered set of row IDs.
4. **Row check** also requires one real row with the stated value and unit
   for an answer, two distinct real rows for a conflict, or no rows for an
   unknown. These are structural checks. They cannot establish a conflict
   or absence. They do not interpret a name, an exclusion or a date.
5. For **numeric answers** separately, compare the row check with one
   additional conservative rule. Require exactly one distinct table ID
   mentioned in the question, equal to the cited ID. Match case-sensitive
   NFC text, with no adjacent Unicode word character. This rule may discard
   correct replies to questions with more than one ID. It cannot verify
   the intended name or prove that a quantity was requested.

Freeze the first-pass hashes for all six tasks before the keyed count. Do
not write prompts or replies to the screening output. Report request IDs,
eligibility and the first reason for review. The screen has no accuracy
estimate and provides no authorization to accept an answer.

## Keyed pass

Reconstruct each trusted task, check its reader packet, verify the saved
first-pass outputs, score both original runs, join by request ID and recount
independently. The primary count is **both wrong among row-checked numeric
agreements** divided by all row-checked numeric agreements. Split errors
into expected conflict, expected unknown, wrong measurement on an answer
and right measurement with the wrong citation. Give the first failure by
ascending public request ID in each task where the count is nonzero.

For each rule count retained, both correct, only one correct, both wrong,
sent to review and jointly correct sent to review. Break down by language
and expected decision. For identical citations the two exact verdicts must
coincide. A zero denominator has no rate. Never count sent-to-review cases
as corrected. Report all results, including zero coverage and costs.
