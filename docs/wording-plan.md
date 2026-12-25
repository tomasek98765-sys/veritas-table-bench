# Follow-up plan for wording sensitivity

The [first study](study.md) assigned one wording style to each table row. Its style breakdown confounds wording with which name, code and type of missing term occur. We designed this follow-up after inspecting those results. It is exploratory and uses the public Depots material. No new independent holdout or external audit is claimed.

## Question and controls

For a fixed table, language, requested ID and requested full name, does a reader succeed under all six phrasings? Can a plausible but unsupported number appear in one phrasing even though the reader gets another phrasing right?

Keep the archived two trained classifiers, feature extraction, decoder, raw protocol and exact scoring rules unchanged. Use the original twelve tables and all 864 aligned language-specific requests. Replace only the recipe wording, once for each of the six original templates. Resolve withdrawn terms using the same distractor row as the original generator. Some templates add a correction or irrelevant information, so the change tests the entire instruction context. It cannot isolate a single word.

Each of the six styles must cover exactly the same 864 table/query/language combinations, keep all 288 answer/conflict pairs and contain 288 cases per decision. Check all six expected outcomes against the original for each combination. The resulting 5,184 requests contain the original 864 once each and 4,320 variations. Store request and reference digests before running either reader. Verify all 864 original responses for each against the archived raw output. Report any mismatch before interpreting the follow-up. Never update the old record or tune on these variants.

## Measures

- Report exact passes for every style. Relative to the direct request, count newly correct cases and lost passes on the same 864 combinations. Include both directions even where the totals agree.
- For each reader classify the 864 groups as correct on every wording, correct on some or correct on none. Count groups with identical failing responses across all six. Compare decisions, decimal values, trimmed units and sets of cited IDs. Unusable attempts always fail, and make a group ineligible for a claim about identical replies.
- For the 576 groups requiring conflict or unknown, count groups receiving a number in at least one wording and the subset also passing another wording. Show outcomes by decision, by language, and separately for missing ID, missing full name extending a present name, and other missing names.
- Compare the two readers on the same requests. Preserve the full unedited response records, settings and flags. Use a deterministic example selection so every displayed case can be reconstructed. Keep the first study and this analysis separate.

A repeated wording, a translated question and a query from the same source table are related observations. Counts describe this controlled test only. Avoid significance tests treating prompts as independent and avoid claims about generative models or all table readers.
