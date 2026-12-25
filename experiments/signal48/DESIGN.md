# Signal-48 prospective design

25 December 2026, before model fitting and the test draw. This record is local to the project. There is no external preregistration.

## What a first answer can show

Can a small conditional neural language model generate the whole response to a table question, including all row citations? How does adding a sentence that explicitly excludes a different row affect the same request? Does a correct decision hide an incorrect citation?

We have no authorized pair of hosted language models, installed pretrained weights or local inference service in this environment. The ordinary route to a public model manifest also failed to connect. No prompts went to any service. Use two small, fully inspectable **task-specific** generators trained from random initialization. Results apply to the two saved fits. General-purpose LLMs and GPT remain unmeasured. Keep these results separate from earlier rules and classifiers.

## Decisions before fitting

- Use only the 500 public development questions from `--suite all`. Task SHA-256 `ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5`. Reference SHA-256 `1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102`. Train with prompts and the corresponding serialized answer strings. Leave annotated selectors and pairs out of both models.
- Use the same input representation, targets, data order, optimizer, update count, decoding parameters and scoring protocol. Reader 1 is a neural finite-context language model. Reader 2 uses a gated recurrent unit (GRU). Fit each separately. Their parameter counts can differ. Report them. Compare these fits descriptively without attributing an effect to architecture alone.
- The model may parse the public JSON input and encode lexical features such as overlap, position and nearby words for **all** rows. It may learn to copy literal tokens from the prompt. It must predict every output token, including punctuation, keys, status, list length, request ID, numbers, units and citations. No fixed response template, answer lookup, grammar enforcement, repair or choice between samples. Use greedy decoding, a fresh state, one prompt and at most 64 generated tokens. Preserve malformed replies.
- Use development data alone for debugging. Freeze training recipe, code, exact weights, generation settings, generator and checks in Git **before drawing**. Record a single new 128-bit seed from system randomness. Retain this seed without searching for favorable results.

## New test

Generate four fictional measurement tables with ten rows each and fresh names, row IDs and readings. For each table use one answerable pair of selectors, one conflict with a single changed selector, and one request with an absent selector. Balance absent code and absent label across tables. Each appears in Czech and English, both directly and with a clearly excluded distractor row. Within each language the extra sentence must be the only difference for that comparison. Keep both the true row and the conflicting row distinct from the distractor. Shuffle rows once per table. Include a repeated number and unit on different rows.

Expect 48 first attempts per reader, 16 per decision type, 24 per language, 24 direct/exclusion comparisons and 16 answer/conflict pairs. Verify references, translations by selector, coverage, lexical changes, and the public overlap screens. Preserve any failed validation and explain changes. Freeze packet, references, system declarations, plan digest and per-reader assignments before the first test inference. Keep assignments independent of the solution files. Collect in separate clean processes. Save both originals before grading. Clearly label any later replay.

## Analysis fixed before collection

1. Primary measure is the number of exact passes divided by **all 48**. Report invalid, absent and abstained attempts, correct decisions, exact answers, conflicts and unknowns. Show both language and wording breakdowns.
2. Count exact citation sets for the 32 cases requiring evidence and wrong sets given the correct decision. Count numeric answers on the 32 conflicts and unknowns. Determine how often a wrong answer carries a number and unit actually supported by a cited row. Show concrete recorded examples if present.
3. Report shared passes, passes unique to each reader and shared failures. For each reader count lost and gained passes between direct and excluded versions. Report how often the excluded ID is cited and how often both members of an answer/conflict pair pass.
4. Audit these counts directly against the first response files. Publish the information needed to reproduce the draw, raw output comparison and grade locally. Keep error cases and zero counts.

The four tables are the main independent design units. The translations, paraphrases and neighboring decisions are related. Do not infer statistical significance or broader model rankings. These cases are withheld from both fits. The same project designs and scores this diagnostic. After disclosure it is a public replay task. An independent evaluator must supply fresh private cases for an external comparison.
