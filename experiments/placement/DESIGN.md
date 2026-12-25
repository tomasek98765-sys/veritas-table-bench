# Placement-768 · Does moving one reminder change the citations?

## Motivation and scope

In the [Beroun pilot](../cells/DESIGN.md), Window passed just 7 of the 48 direct English conflicts and 46 of the 48 Czech ones. GRU passed 47 and 37 respectively. The other Beroun variants had an exclusion **and a different active conflict**, so their scores cannot isolate the effect of adding a sentence. We have seen those results. We record this follow-up before constructing the new prompts or running inference.

This is a robustness check on familiar questions. Treat both fits as previously exposed (`public` in the plan). We do not present this as a fresh independent holdout. Use all 192 original direct questions, including the 96 lookups. Preserve their complete text, four table rows in order and active selectors. Use the same [adapted ČSÚ data and license](../cells/CREDIT.txt). No omitted observation appears in a reminder.

## Interventions

Add one full sentence with one separating space to the start or end of the question field. Leave the fixed protocol instruction unchanged. The four variants of each base question are the Cartesian product below.

| Reminder | Czech | English |
| --- | --- | --- |
| Source | Použij pouze přiloženou tabulku. | Use only the supplied table. |
| Selectors | Zkontroluj kód i popis buňky. | Check both the cell code and the label. |

For a given reminder, the two complete sentences, punctuation, characters, word counts and table must be identical across the two orders. The changed bytes produce a different request ID. Ignore no cases, retry no requests. The two reminders differ in wording and length. Do not interpret that contrast as a pure position effect. No variant is a repeat of any original request. If showing an unmodified question for comparison, reuse its earlier record without collecting it again.

## Procedure

Reconstruct the original plan and the 192 direct questions from the [frozen inputs](../cells/frozen/pins.json). Check all four new forms with an implementation independent of their generator. Verify the 192 complete groups of four wordings and all 384 answer–conflict pairs. Pin the code, source, plan and identical assignments before either model runs.

Use the same [two models and weights](../signal48/MODELS.md), isolated operators and collection procedure as Beroun. Window runs first and GRU second. Each sees each of the 768 separate prompts once, sorted by request ID, with greedy decoding, 64 output tokens, NumPy 2.3.5 and one CPU thread. Save original bytes, invalid outputs and receipts before scoring. Stop on uncertainty. Run the ID-and-label text rule independently. Never pool its results with the networks.

## Measures and worked example

- Primary descriptive contrast for **each reader** is exact English conflicts with the **source** reminder after the question minus before, on the same 48 pairs. Record all four paired cells. Always count a duplicate citation as an invalid failure.
- Also report the paired cells by reminder, language and status. Reconcile every exact verdict and repeated citation against the original text. Show duplicate counts, answers on conflicts, raw citation IDs and the fraction of base questions passing under every variant. Report any changes on lookups and compare the other reminder separately.
- For the worked example choose the first English conflict in the pilot's printed municipality order, then 2024 before 2025 and men before women, where Window changes exact outcome for the source reminder. If there is no such case, use the first English conflict. Show both forms and both models including any unchanged answer.
- The 12 municipalities reuse templates and model fits. Findings describe this test, not a population or a preferred prompt for other systems. A position effect cannot identify a neural mechanism. No public registration, external operator, commercial model, paid service or model ranking is involved.
