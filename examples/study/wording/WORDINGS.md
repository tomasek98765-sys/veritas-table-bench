# Consistency across wordings

864 repeated queries. 0 questions have no other wording.
A group keeps the suite, document, language, case-sensitive ID and normalized full label fixed.
The author must check that the question wording still has the same meaning.

| Run | All pass | Some pass | None pass | Different replies | Same error | With invalid attempts | Any unsupported number | Also passed another wording |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 6 | 858 | 0 | 858/864 | 0 | 0 | 72/576 | 72 |
| 2 | 0 | 864 | 0 | 864/864 | 0 | 0 | 142/576 | 142 |

The first three columns partition all repeated queries. Different replies and identical failures require every attempt to be usable. Unsupported numbers are counted once per conflict or missing-data group. The last column counts the subset that also passed at least once. A zero denominator indicates no eligible group.

Use the run numbers in study.json. Match request IDs in wordings.json to cases.jsonl.
All original attempts remain in the per-question scores.
