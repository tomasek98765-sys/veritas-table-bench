# Names-240 · What happens when a label gains a district code?

## Question fixed before collection

A table can acquire a district suffix during a merge. A previously valid question can then point to the right ID and population while failing the full-label rule. For each of two frozen readers, count how often an **exact numeric answer on the local table persists with the same value, unit and citation after the label is lengthened**. The second answer is unsupported under the Veritas single-turn contract. The primary denominator is all 20 matched lookups. Also give the number correct on the original lookup, how often the updated reply is exactly unknown, and the number of all unsupported numeric replies after the change.

The rule requires both an exact ID and a full label, ignoring case and redundant spaces in the label. This measures a stated contract. In a different application an official code alone could suffice. “Unknown” here says nothing about whether ČSÚ knows a population.

## Data fixed for this internal pilot

Use [the transcribed 2025 table](municipalities.csv) and retain the [credit](CREDIT.txt). We selected the five exact matches for Olešná returned in the ČSÚ table, excluding Nová Olešná. Take the next row in the same district as the comparison municipality. We inspected all ten rows on PDF pages 3, 20, 26, 71 and 75, compared the indexed text and checked men plus women. Use official six-digit municipal codes, totals and unit `people`. The next rows have distinct names within the selection. They do not form a random control group.

The source is public. A previous study used men and women counts for one Olešná and its underlying source file includes Osek. The author knew both this example and earlier Veritas results before design. The readers were fitted only on 500 development requests, with their weights fixed before these prompts existed. Screen this new packet for exact question and ID/full-label overlap with all eleven prior tasks, retain the receipt, and document reused source data separately. These are new internal prompts. There is no independent human review, external registration or claim of unseen world knowledge.

## Six pairs per target and language

Use the order of the transcription. For each district, the local table has just the two selected rows in source order. The qualified local table uses the same rows, appending ` · DISTRICT` to both names. The combined table has all ten qualified rows in source order. Assign neutral document names. The first two contexts below differ only in the label cells and the required document and request IDs. Both use the same question text.

| Context | Table | Label in the question | Second ID |
| --- | --- | --- | --- |
| local | two, short | short | other in district |
| extended | two, qualified | short | other in district |
| complete | two, qualified | qualified | other in district |
| pooled | ten, qualified | short | other in district |
| resolved | ten, qualified | qualified | other in district |
| across | ten, qualified | qualified | same position in the next district, wrapping around |

For each row, use the row's label with its own code first and the other code second. A pair changes only the code. Where the specified label exists this gives an answer and a conflict. With a short label absent from a qualified view, both must be unknown. In the last context put the ID first to distinguish it from the resolved prompts. The comparison of those two conflict sets therefore mixes wording and distractor changes. Do not treat it as an isolated name effect.

- CS · Kolik obyvatel měla k 1. lednu 2025 obec „{label}“ (kód {id})?
- EN · What was the population of “{label}” (code {id}) on 1 January 2025?
- CS across · Kód {id}, obec „{label}“. Kolik měla obyvatel k 1. lednu 2025?
- EN across · Code {id}, municipality “{label}”. What was its population on 1 January 2025?

Ten targets × two languages × six contexts × two codes gives 240 questions per reader. Expect 80 lookups, 80 conflicts and 80 unknowns. Keep both languages and both name groups in the output, including zero counts. Report the exact totals, invalid text, unsupported answers, abstentions, and paired changes from extended to pooled and complete to resolved. The pooled table changes membership and size. Counts from the same five pairs are dependent. Report no ranking, population effects or significance tests.

## First attempts and example choice

Register exactly the fixed Window and GRU readers from [Signal](../signal48/MODELS.md). Use one fresh context, one CPU thread per process, greedy decoding, 64 generated tokens maximum, no repair or retry. Before collection verify the input tables, prompts and references with a separate implementation and the two assignment digests. Stage each operator separately without reference answers. Record the ID and ID-and-label text rules separately as controls. Commit all original returns before computing any score. Stop on any uncertain first attempt.

For each reader verify every verdict from the first replies against a second scorer. Preserve any disagreement for investigation. For the primary worked example, use the first persistent numeric error shared by both readers in source order, Czech before English. Otherwise use the first such case for either, otherwise the first case in Czech. Always include a cross-district Olešná conflict for 531626 versus 542199 in Czech even if both readers pass. Do not count a hand-written answer as a measured result.
