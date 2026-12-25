# Veritas Table Bench

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas / BernoulliNB | classifier | public | 3473/5184 | 1148/1728 | 1148/1728 | 1177/1728 | 1146/1728 | 269/3456 | 0 |
| 2 | Veritas / DecisionTreeClassifier | classifier | public | 3209/5184 | 921/1728 | 925/1728 | 1363/1728 | 912/1728 | 149/3456 | 0 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2296/3456 | 2296/3456 | 3726/5405 | 3726/5184 | 0 |
| 2 | 1846/3456 | 1846/3456 | 2771/3352 | 2771/5184 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 282 · Number and unit found in a cited row despite failure 269
- Run 2 · Correct decision despite failure 0 · Number and unit found in a cited row despite failure 149

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 380 cases and lost 644 passes. Unsupported answers appeared in 77 cases and disappeared in 197.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552

Reference SHA-256

    fd7b49605ba2ad2212bf8d302b130af7d6a55502090b4eaab7951b63c4143d61
