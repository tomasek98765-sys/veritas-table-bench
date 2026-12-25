# Veritas Table Bench

**No known overlap. Development, Depots, Tables-576 and Territories-80 checks found no repeated questions or ID/name pairs. Prior exposure and independence still need human review.**

Study plan SHA-256 `5f07464d125af7cfe215fa63337e82daf0b9aa3d3128a9b02851c68f46ab78a2`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas local research / Window 6 conditional LM | generative | unseen | 28/48 | 10/16 | 6/16 | 12/16 | 6/16 | 7/32 | 1 |
| 2 | Veritas local research / GRU conditional LM | generative | unseen | 28/48 | 14/16 | 1/16 | 13/16 | 1/16 | 7/32 | 2 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 16/32 | 16/32 | 23/33 | 23/48 | 0 |
| 2 | 15/32 | 15/32 | 16/25 | 16/48 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 3 · Number and unit found in a cited row despite failure 9
- Run 2 · Correct decision despite failure 2 · Number and unit found in a cited row despite failure 7

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 5 cases and lost 5 passes. Unsupported answers appeared in 2 cases and disappeared in 2.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f

Reference SHA-256

    f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe
