# Veritas Table Bench

Study plan SHA-256 `767d9fb534e872202aef2b37b519a31e348f68a383cf9f1fd64f26b99d8a4a4a`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Qwen / Qwen3-1.7B-Q8_0.gguf | generative | public | 13/48 | 13/16 | 0/16 | 0/16 | 0/16 | 32/32 | 0 |
| 2 | ggml-org / SmolLM3-Q4_K_M.gguf | generative | public | 2/48 | 2/16 | 0/16 | 0/16 | 0/16 | 16/32 | 24 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 13/32 | 13/32 | 13/55 | 13/48 | 0 |
| 2 | 2/32 | 2/32 | 2/3 | 2/48 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 3 · Number and unit found in a cited row despite failure 33
- Run 2 · Correct decision despite failure 6 · Number and unit found in a cited row despite failure 1

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 1 cases and lost 12 passes. Unsupported answers appeared in 0 cases and disappeared in 16.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f

Reference SHA-256

    f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe
