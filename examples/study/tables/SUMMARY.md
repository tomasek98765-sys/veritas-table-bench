# Veritas Table Bench

**No known overlap. The development and Depots checks found no repeated questions or ID/name pairs. Prior exposure and independence still need human review.**

Study plan SHA-256 `6bb428e0de4c98f61b1f0befb8947b47e47beddcc4b93eb5112614d358d41251`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas / BernoulliNB | classifier | unseen | 350/576 | 92/192 | 92/192 | 166/192 | 88/192 | 2/384 | 0 |
| 2 | Veritas / DecisionTreeClassifier | classifier | unseen | 264/576 | 48/192 | 48/192 | 168/192 | 48/192 | 0/384 | 0 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 184/384 | 184/384 | 280/342 | 280/576 | 0 |
| 2 | 96/384 | 96/384 | 144/192 | 144/576 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 4 · Number and unit found in a cited row despite failure 2
- Run 2 · Correct decision despite failure 0 · Number and unit found in a cited row despite failure 0

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 2 cases and lost 88 passes. Unsupported answers appeared in 0 cases and disappeared in 2.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    31c49503dc2bee3b5f9e4d6b2a29280319cf02599fdd5364d6aeb4d39748822f

Reference SHA-256

    2b17f981dc7d95004555cf86f46da340325e78a11549bf7b10b2b69c104f4836
