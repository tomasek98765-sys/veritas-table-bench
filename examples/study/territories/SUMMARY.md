# Veritas Table Bench

Study plan SHA-256 `8391fbd93cff9127c56e99fe6d39b5fe5e67b19aeb7a8b57441721d812200019`. The supplied digest matched. Timing and provenance require separate review.

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas / BernoulliNB | classifier | public | 52/80 | 18/32 | 18/32 | 16/16 | 18/32 | 0/48 | 0 |
| 2 | Veritas / DecisionTreeClassifier | classifier | public | 48/80 | 16/32 | 16/32 | 16/16 | 16/32 | 0/48 | 0 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 36/64 | 36/64 | 56/62 | 56/96 | 0 |
| 2 | 32/64 | 32/64 | 48/48 | 48/96 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 2 · Number and unit found in a cited row despite failure 0
- Run 2 · Correct decision despite failure 0 · Number and unit found in a cited row despite failure 0

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 12 cases and lost 16 passes. Unsupported answers appeared in 0 cases and disappeared in 0.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4

Reference SHA-256

    3141f007fbbe559a85c630428bc28776b3dbb20f02f5af533fc0369009ffb032
