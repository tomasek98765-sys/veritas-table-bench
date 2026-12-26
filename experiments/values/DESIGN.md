# Values-96 · Development exercise

This is a fictional example for testing a tool. Prior experiments on excluded
values motivated the design. Both readers have public exposure for this run.
No independent holdout, statistical or general model comparison is claimed.
The source is [four invented rows](../../examples/value-exercise.csv).
It is intentionally shared with the two rule-based software fixtures.

Use the saved Window 6 and GRU readers, in that order. Their source and weight
digests are listed in [the model specification](../signal48/spec.py). Both use
greedy decoding, float64, one CPU thread and NumPy 2.3.5. The same 96 single
prompts are supplied to each in separate operator directories without keys.
Preserve the first attempt for every ID. Save receipts and both submissions
before grading. No retry or substitution if a reply is malformed.

The primary result is exact passes out of 96, including every attempt.
Break it down into 32 ordinary lookups, 32 conflicts and 32 requests with a
missing name. Each set contains four targets with two languages and four
presentations. In every quartet, two presentations have the same number
on the target and excluded rows and two have different numbers. Request
and document identifiers vary even in repeats. The answer key stays fixed.

Record the number of lookups with two passes followed by two failures.
Count the stricter pattern only if all four outputs cite the target and
give the excluded value with its unit. Check for disagreement inside each
repeat, unavailable replies, unsupported numbers, and success under weak
citation checks separately. Publish failures too. A change cannot establish
a model's reasoning or a causal effect of the changed cell in isolation.

- Plan SHA-256 `3ce7ee48d3fa6c56ce641623e9087cb2d7128554131be2d1c5c08d39f7a60129`
- Reader ZIP SHA-256 `888cd79194dea60c73323ccca568068fe2b05860687d891e26e2dfcc7f0e60c2`
- Request data SHA-256 `627411a593c88d92dbd26ba636c6ee9a20caffc9c879e8fd9c58398b8c880bac`

The local Git sequence documents ordering within the project. Its hashes
do not establish an independent timestamp, human review or lack of exposure.
