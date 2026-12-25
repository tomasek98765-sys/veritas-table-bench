# Filters-756 · A real code can be missing from the table

Recorded locally before generating the prompts or collecting any replies.
The earlier age and omission experiments motivated this design. We know
their results. The new questions, real rows and paired controls were not
used for fitting. This is an internal prospective test with a frozen reader
pair. Independent authorship, a public timestamp and a blind external
evaluation are outside its scope.

## Data and assignment

Use all 55 [credited municipalities](CREDIT.txt) on the first page under
district CZ0201, in printed order. Retain the official codes, names and
population totals from 1 January 2025. The SHA-256 of [the table](municipalities.csv)
is `eef1dc6ac451db2de498921ff4008d6d6dbb4f9b2774eb097f7a762f649ee6cb`.
Both PDF page images were inspected. Both text layers agreed with the 55
transcribed triples and each total equalled the two published components.
The two publications use the same statistical source.

1. Form 27 adjacent pairs in order. The first is Benešov and Bernartice.
   The row immediately after each pair is its anchor A. The final row,
   Miřetice, serves as an anchor without becoming a target.
2. Form two 54-row views per pair, showing just one member in its original
   slot. Keep all other rows in order. Recompute the opaque document tag
   from the visible row content and the protocol ID from the prompt inputs.
   These metadata change too. Both models use the same text and table
   features, with the request ID available for copying.
3. For each of the two targets T and each language, hold the exact wording
   fixed across the two views. A code is given first below, then a name.
   The finite lookup contract requires both selectors to exist in this
   view. Never fill a gap from another prompt, even for an actual place.
4. Ask the A/A control once per view and language. The two target
   directions share that control, so never double-count it.

| Selectors | T in view | T withheld | Pairs across views |
| --- | --- | --- | ---: |
| T/T | number and T | unknown, both missing | 108 |
| T/A | conflict citing T and A | unknown, code missing | 108 |
| A/T | conflict citing A and T | unknown, name missing | 108 |
| A/A | number and A | same number and A | 54 |

Every view contains seven questions per language. The 756 unique requests
include 216 lookups, 216 conflicts and 324 unknowns. The ordinary Veritas
within-view pairs change the name only while holding the code fixed. The
cross-view analysis above is separate. All names and IDs are real. No
invented missing prefixes, excluded rows in the wording or fabricated
population values are used. The pairings and missing rows are deliberate.

## Measurement protocol

Check separation against the 500 development requests and the prior six
study sets. Check each visible row, question, key, paired view, request
hash and assignment with a second implementation. Pin these inputs before
either reader runs. Both readers must receive the same prompt bytes in
request-ID order. Give each operator only one assignment, the matching
frozen reader and runtime, its weights and attribution.

Use [the original Window and GRU fits](../signal48/MODELS.md) unchanged.
One CPU thread, NumPy 2.3.5, greedy decoding, 64 output tokens, fresh state
per question. Preserve every first attempt and receipt. No new fitting,
feedback, repairs, retries, credentials, services or network calls. Stop on
any interruption or uncertain attempt. Commit both logs before scoring.
Record two separate deterministic controls using the existing Veritas
`id` and `both` text rules, again from public inputs only. They are simple
lookup baselines, with no neural fit. Report them separately.

## Outcomes before collection

Primary contrast for each reader is the count of **unsupported numeric
answers when the name is absent versus when the code is absent**. Match
the two replies by target and language on the same view. Show all four
cells of the paired comparison and both denominators of 108. A positive
difference means more unsupported numbers on missing names. Count a
number only for a valid parsed answer on a case requiring unknown or
conflict, consistent with the standard scorer. Report invalid replies,
abstentions and exact outcomes separately. No attempts are discarded.

For each of the four rows in the design table report correct before and
after, both correct, losses, gains and neither correct. Count how often the
control stays correct. Break down by language. Report exact task totals,
decision errors and unsupported numbers on all cases. For the first
worked example select the first missing-name-only numeric error shared by
both neural readers in source order, Czech before English. If none, take
the first such case for either, otherwise the first target in Czech. Show
the missing-code counterpart and unfiltered target condition even if they
do not illustrate the hypothesis. Show the real row that changed.

Verify every archived verdict by a separate calculation, including both
controls. Re-inference is a reproducibility check only. The 27 pairs reuse
many rows, and languages and questions repeat. The test estimates no
population prevalence, significance, or broad ordering of models. Keep the
two readers' results separate and retain null or contrary findings.
