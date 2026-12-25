# Veritas Table Bench

**No known overlap. Development, Depots, Tables-576 and Territories-80 checks found no repeated questions or ID/name pairs. Prior exposure and independence still need human review.**

Study plan SHA-256 `a0485d548356909ad7fbb3bc14476420f110b1a199450a73bb87a0e858dba998`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas local research / Window 6 conditional LM | generative | unseen | 401/576 | 139/192 | 112/192 | 150/192 | 92/192 | 9/384 | 38 |
| 2 | Veritas local research / GRU conditional LM | generative | unseen | 432/576 | 168/192 | 128/192 | 136/192 | 124/192 | 51/384 | 25 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 251/384 | 251/384 | 403/544 | 403/576 | 0 |
| 2 | 296/384 | 296/384 | 466/583 | 466/576 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 90 · Number and unit found in a cited row despite failure 42
- Run 2 · Correct decision despite failure 66 · Number and unit found in a cited row despite failure 58

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 63 cases and lost 32 passes. Unsupported answers appeared in 42 cases and disappeared in 0.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf

Reference SHA-256

    b240bf9a4ade85df36586e03fe4099f1ba4b934e751b0d4a614ab77aaff2e703
