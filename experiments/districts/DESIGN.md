# When a correct age hides the wrong district

## Question and scope

Can a reader give the right age and point to a different district with the same published age? How many failures disappear if a checker accepts the requested answer without requiring its exact row? We specify the analysis before collecting any Districts replies. We know the earlier Signal-48 results and have seen these public age values. This is an internal diagnostic, with no external preregistration or claim of a blind public leaderboard.

## Fixed sample

Use every district on [page 2 of each population table](CREDIT.txt), in printed order. Keep **Average age → Total**, to the published tenth of a year. Both years have 50 districts. The 100 observed ages are in [ages.csv](ages.csv), SHA-256 `5a2461d6ec2947764c6284a5152c9aeca0ea72298e7583e4711086fb077af1da`. We inspected both rendered pages and compared all 100 displayed ages against the text layer. The earlier Territories study used page 1. All 50 rows remain visible for every question concerning that year.

1. Enumerate unordered pairs in code order. Keep those with the same **published** value in exactly one year. This gives 25 ties only in 2024 and 23 only in 2025. Actual unrounded ages are unknown.
2. Starting with 2024 and alternating years, take the first eligible pair whose two members have never been selected. Keep full rounds only. This yields six pairs per tie year, 12 pairs and 24 distinct anchor districts. The choice is deterministic and deliberately favours early codes. It does not sample the population at random.
3. Use both directions of each pair. With A as target and B as the competing district, ask about A alone or add exactly one instruction excluding B. For each tie year, alternate which direction sees the extra sentence first. Keep its position the same across years and translations.
4. For each target code, create a matching request, a conflict by replacing only its name with the next district name in printed order (skip B, wrap around), and a missing-code query by prefixing the code with X. The excluded district never answers these questions. The invented codes and deliberately mispaired labels belong only to our questions.
5. Cross 24 directions × 2 years × 2 languages × 2 wordings × 3 expected decisions. All 576 prompts count. Every question contains its date. Neither request ID nor the visible table includes the key, pair number or expected state.

## Model conditions and order of operations

Reuse both [frozen neural models](../signal48/MODELS.md) and their source, weights and decoding settings unchanged. Each was fitted on 500 development requests. No additional fitting, retrieval, network calls or feedback. The task-specific models see structured rows and text. This does not test PDF recognition or a general assistant.

1. Check for repeated questions and ID/name combinations against development, earlier public studies and Signal-48. Inspect the two new tables, the assignment digests and the full set of visible prompts against an independent reconstruction. Commit the plan, input hashes, scripts and assignments before inference.
2. In two separate clean operator directories, use one reader and one assignment at a time. Preserve its exact first response to every identical request, including unusable attempts. Stop on interrupted or ambiguous collection. Never replace a first attempt. Commit both logs and receipts before scoring either.
3. Run the existing 0.3.0 scorer, then separately reconstruct results from visible prompts and original replies. Require per-request agreement. Subsequent inference is a reproduction check only.

## Outcomes fixed before collection

For each reader count all exact passes, per decision and language. Include bad schema, missing and malformed replies in the denominator. Preserve invalid attempts as a separate outcome. Count unsupported numeric answers to conflicts and unknowns among those 384 cases. Include citation precision and recall and the number of cases in which only one reader passes.

**Primary diagnostic** uses all 192 questions requesting a measurement. A weak pass requires a usable answer, the exact numeric value and the unit. Compare it with the same check plus the exact citation set. Among weak passes rejected by the latter, distinguish a single incorrect row with the same published age from a row with a different value, missing citations and other citation sets. Report all counts and denominators, including zeros. An invalid reply passes neither check.

**Paired analysis** compares the same target, language and wording across years. Of the 48 answer requests with the exclusion in the tied year, how often does a reader cite B alone, return its published age with unit and thereby pass the weak check? For each such case, inspect its counterpart with different ages. Report how often the reader still copies B there. Also report both directions of change in exact verdicts between direct and exclusion wordings, and the total of exact failures for conflicts with the correct decision.

Record one worked example by picking the first masked B error in pair order, direction, Czech then English, Window then GRU. If none exists, show the first tried pair with its real outcomes. Keep natural coincidences with other districts separate from the excluded-row effect. Changes between years involve the whole table, date and request ID. This is a matched description, with no causal attribution, significance tests or inference to other systems. Related requests share inputs. Do not pool the two readers into one score.
