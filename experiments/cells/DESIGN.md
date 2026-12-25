# Beroun-576 · Does the citation pick the right year and column?

This is a prospective, internal study of two fixed small conditional language models. We inspected the public data and know the earlier Districts and Filters results. We fix the extract, matching rule, prompts, outcomes and example selection before generating the new test or collecting any replies. No external preregistration, independent human review, inference about a model's internal reasoning or claim about GPT is intended.

## Source and matching

Use both [ČSÚ tables](CREDIT.txt) on PDF page 3. Take **every CZ0202 municipality on that page**, in printed order, 54 in both years. The [extract](population.csv) has SHA-256 `23e1e756ba217a9b1ad22d28a8eb304034442f82b9772193abdd5fa59a5d9b27`. We visually checked the two images against the text layers, including the 324 population numbers. For each of 108 municipality-years the men and women counts sum to the published total. The correction to the 2025 product concerns the district summary table. This extract uses its separate municipality table.

For each municipality form a square with January 2024 and January 2025 down the rows, men and women across the columns. Keep **all** municipalities where either a column stays constant across years or a year's two counts coincide. A diagonal equality alone is insufficient. This yields 12 municipalities with 11 equal year pairs and 3 equal column pairs. The deliberately enriched sample cannot estimate population prevalence. Měňany is the fixed teaching example because its 153 occurs in three cells.

Each request sees four separate observations from one municipality, all in people. This is a conversion of a wide table to four rows, not a PDF parsing test. The private evaluator keeps the original code and page. The visible bilingual label is the name, year and column joined by ` · `, with `muži / men` or `ženy / women`. Use the same labels in both languages. Sort the 48 cells by the SHA-256 of the UTF-8 string `beroun-v1|code|year|column` with column `men` or `women`. Give them local identifiers B001 through B048 in that order. The identifiers contain no field or year component.

List rows in year-major order, men first. For zero-based selected municipality index `i` reverse the years for bit 1 and reverse the columns for bit 0. Every cell position occurs three times for each date and column. The layout for a municipality remains fixed.

## Questions

Ask about all 48 cells in both languages. Keep a direct question and two variants that exclude exactly one other cell. A year exclusion changes only the date. A column exclusion changes only the population group. Each variant has a conflict twin which changes only the **active label**, keeping the active ID and any excluded cell intact. In the direct twin change both coordinates. With a year exclusion change the active column. With a column exclusion change the active year. No conflict names the excluded cell as an active selector.

| Language | Active question | Optional final sentence |
| --- | --- | --- |
| CS | Jaký byl k 1. lednu počet obyvatel pro „{label}“ (buňka {id})? | Vynech „{other_label}“ ({other_id}). |
| EN | What was the population on 1 January for “{label}” (cell {id})? | Ignore “{other_label}” ({other_id}). |

There are 288 lookups and 288 conflicts, each half Czech and half English. The directions are both ways. Among 96 lookups per exclusion axis, the excluded count equals the target in 44 year cases and 12 column cases. Keep 96 direct lookups as controls. All records have visible active selectors. There are no missing-data questions in this task.

## Collection

1. Reconstruct the answer to every public prompt separately from the table and words. Check active selectors, excluded coordinates, evidence, coverage and balanced display positions. Screen mechanical overlap against all nine earlier tasks using the existing fresh-study registrar. Commit the plan, identical assignments, code and hashes before collection.
2. Use the previously fitted [Window and GRU readers](../signal48/MODELS.md) in that order, with their original weights. The new questions are unseen by these frozen models. Related designs and this source publisher have appeared in earlier tests. Two isolated operators receive only their own registration inputs, model code and weights, runtime and source credit. Each request is a fresh single message, greedy, up to 64 tokens, one CPU thread, NumPy 2.3.5. No calls to providers, extra context, tools, retries or repairs.
3. Save first attempts and receipt chains before scoring. Stop on uncertainty. Repeat inference only as a labelled reproducibility check. Also run the built-in `both` text rule, reported separately. An intact reconstruction can include wrong model answers.

## Outcomes fixed before collection

- Primary descriptive count per reader and exclusion axis, among all 96 lookups of that axis, is a **correct value and unit citing just the excluded cell with the same count**. Break it down by the 44 or 12 equal cases as well. A check that confirms the number in the cited cell accepts this error. Strict adjudication rejects it.
- Report all 576 exact judgments per reader, separately by lookup versus conflict, language and context. Of all 288 lookups with or without an exclusion, show how many pass the value-and-unit check, how many pass a check for the same number in a single cited cell, and how many pass strictly. Split correct measurements with one incorrect cell by year only, column only and both. Keep invalid attempts, unknown IDs, zero or multiple citations visible. A fine-grained measurement count requires a valid response shape.
- For each exclusion compare the same 96 lookups directly and with the extra sentence. Give both pass-to-fail and fail-to-pass counts. Count numeric replies on conflict cases and cite sets exactly for conflicts. Conflict coordinates differ between contexts, so do not ascribe their changes to exclusion alone.
- Show a real example per axis when available. Choose the first primary error by printed municipality order, then 2024 before 2025, men before women, Czech before English, Window before GRU. If none, record zero and use a clearly labelled constructed check for teaching. Do not select or repair a candidate response after seeing its grade.
- The 12 municipalities share years, rows, wordings and readers. All counts describe these exact prompts. Do not pool with previous studies, rank model families or treat the 576 questions as independent draws.
