# Veritas Table Bench

Study plan SHA-256 `a6a5bd40e639721fc00f23ea8cad1a7f4c12a90c6b1eb5b88c9fd602e7bf8739`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Qwen / qwen2.5-0.5b-instruct-q8_0.gguf | generative | public | 0/48 | 0/16 | 0/16 | 0/16 | 0/16 | 7/32 | 38 |
| 2 | Qwen / qwen2.5-1.5b-instruct-q8_0.gguf | generative | public | 3/48 | 3/16 | 0/16 | 0/16 | 0/16 | 24/32 | 12 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 0/32 | 0/32 | 0/0 | 0/48 | 0 |
| 2 | 3/32 | 3/32 | 11/70 | 11/48 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 3 · Number and unit found in a cited row despite failure 0
- Run 2 · Correct decision despite failure 9 · Number and unit found in a cited row despite failure 33

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 3 cases and lost 0 passes. Unsupported answers appeared in 20 cases and disappeared in 3.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f

Reference SHA-256

    f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe
