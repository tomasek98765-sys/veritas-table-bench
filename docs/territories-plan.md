# Territories-80 pilot plan

Written before collecting any answers on this pilot. The [source notes](../examples/study/territories/README.md) document both public tables, a published correction, licensing and the exact cell selection.

## Question

Would accepting a matching number conceal the use of a different territorial level? Would treating any printed row as adequate evidence hide a conflict or a missing selector?

Use four closed extracts. Each has the same eight row codes and names. One variable changes at a time across the two reference dates (1 January 2024 and 2025) and two measures (population and average age). The reader sees one complete eight-row extract and a question in Czech or English. Test interpretation of projected text, not PDF layout, OCR or arithmetic.

## Design

- Four code/name pairs change one selector from a valid lookup to a conflict. Two cross levels where the printed values coincide, two distinguish districts whose values differ. Include a direct instruction, a corrected request, a cancelled target and an excluded reference.
- Add two requests with one missing selector. Klatovy is absent from the extract but present on the same page of each source. Test both an absent code and an absent name.
- Repeat the ten intents across four extracts and both languages. This gives 80 requests, 40 translation pairs, 32 answer/conflict pairs and 16 missing-data requests. The same intent appears eight times. Keep all attempts. Do not add a new attempt after seeing an answer.
- Check each total against men plus women. Separately compare each age to the published age column. Rebuild the public projection independently of the scoring implementation. Check question text and code/name overlap against the 500 development cases, Depots and Tables-576 before collection.
- Freeze the packet, answer key and two reader declarations in an ordered study plan. Preserve its SHA-256 digest before collection. Collect in separate processes with the packet and each reader's own weights, no references and no other reader's outputs. Save the collected raw attempts before scoring. If something fails, retain the issue and label any subsequent rerun.

## Systems and outcomes

Use the previously fitted [BernoulliNB and decision tree](study-plan.md#freeze-before-sampling), with their shared text decoder, in this order. Use the **public** exposure declaration, the single-turn protocol and no retraining. The authors of the task have seen earlier results and the public sources. This pilot is not a validation holdout. It contains no large language model measurements. New reader studies require their own plan.

The primary measure is **exact passes out of 80**. Report both systems and counts by language, date and measure. Keep separate counts for the following outcomes.

| Check | Denominator |
| --- | ---: |
| Both decisions and exact evidence in a minimal pair | 32 pairs |
| Both translations correct | 40 pairs |
| Conflicts despite equal values, both citations required | 16 requests |
| Numeric answers on conflicts or missing selectors | 48 requests |
| Correct number and unit on answerable questions, but wrong citations | 32 requests |
| Exact decision and evidence on every date and measure | 20 language-specific intents |

Use the same decimal normalization as the evaluator. Show the first failed case for each reader in request ID order and the first instance in each of the last two error categories if present. Count malformed replies as failures. The published cells, names, questions and their translations are related. Give descriptive counts only. No score establishes national representativeness, training exposure, independent authorship or generalization to unrelated tables.
