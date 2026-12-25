# Order-1512 · Does the order of name and code matter?

## Registration and motivation

This internal follow-up is fixed after [Filters-756](../filters/DESIGN.md)
and before the new prompts or replies. We know that the original Window
reader passed 4 of the 54 English questions with only the name missing,
compared with 54 of 54 in Czech. The GRU passed 52 and 54. This observation
selected the primary subset. Language, wording and instruction text changed
together in that earlier comparison. We cannot ascribe it to language.

Use **every** original question, displayed table and pair. Produce two
forms per question with the same introduction, punctuation, words,
character count and four table fields. Move two intact spans, keeping the
comma between them. The protocol recomputes request IDs and prompt hashes.
The texts below define the entire intervention.

| Language | Name first | Code first |
| --- | --- | --- |
| EN | What value does this table give for the item (name “{label}”, code {id})? | What value does this table give for the item (code {id}, name “{label}”)? |
| CS | Jakou hodnotu uvádí tato tabulka pro položku (název „{label}“, kód {id})? | Jakou hodnotu uvádí tato tabulka pro položku (kód {id}, název „{label}“)? |

All names, codes and population totals come from the [same two ČSÚ
tables](../filters/CREDIT.txt). Keep attribution with all copies. These
are public follow-up questions on previously measured data. There is no
new holdout and no additional training. Changing the original sentence to
the new name-first form changes more than order. Treat that contrast as
descriptive only.

## Collection and checks

Use the original Window and GRU configurations, with exposure now marked
`public`. Pin the code, plan, exact inputs and both assignments before
collection. Require a second implementation to check all 756 related query
groups and to verify the two new forms against the original questions,
rows, reference answers and selectors. Require equal words within each
pair, exactly two variants and one occurrence of each form.

The two operators get the same 1,512 messages, ordered by request ID,
separately. Each sees just its own assignment and reader, the shared data
credit and the existing runtime. Keep all other prompts and logs out of
the model context. NumPy 2.3.5, one CPU thread, greedy decoding, 64 output
tokens, one fresh pass per request. Keep every failure. Stop on uncertainty.
No repairs, retries or external calls. Commit both logs before scoring.
Repeat the deterministic ID-and-label rule separately as a positive
control for whether the task can still be resolved from the visible text.

## Outcomes fixed now

For each neural reader, count **exact passes with code first minus exact
passes with name first among the 54 English missing-name cases**. Record
all four paired cells. Include invalid attempts in the denominator. The
protocol also scores all 1,512 messages per reader. Report the same paired
analysis in Czech, across all cases, for each of the seven original
conditions and for each language. Show unsupported numbers, invalid replies
and conflicts repeating the same citation. Reconcile all 4,536 verdicts
independently, including the rule. Match the controls across table views
without double-counting the two directions of a target pair.

For the worked example take the first English missing-name question in
printed target order where Window fails with name first and passes with
code first. If none, take the first in the opposite direction. If there is
no change, use Hulice, the earlier worked example. Show both forms and both
models, including negative findings. Test order sensitivity, not which
phrasing to recommend universally. The 27 groups reuse rows and follow a
single template per language. Do not rank general assistants or treat the
observations as independent trials.
