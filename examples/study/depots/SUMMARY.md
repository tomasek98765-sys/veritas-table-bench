# Veritas Table Bench

One text question per request. Each result includes every case in the packet.
Reader identity, settings and exposure are declarations. See study.json for the full record.

| Run | Reader | Kind | Exposure | Exact | Answers | Conflicts | Unknowns | Whole pairs | Unsupported | Invalid |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Veritas / BernoulliNB | classifier | unseen | 574/864 | 190/288 | 192/288 | 192/288 | 190/288 | 48/576 | 0 |
| 2 | Veritas / DecisionTreeClassifier | classifier | unseen | 524/864 | 154/288 | 156/288 | 214/288 | 152/288 | 50/576 | 0 |

Unsupported counts numeric answers to conflicts or missing data. Invalid includes malformed replies and recorded requests without usable output. Explicit abstentions are separate. A zero denominator means the metric does not apply.

## Row evidence

| Run | Exact set | Correct decision + exact set | Citation precision | Citation recall | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 382/576 | 382/576 | 622/910 | 622/864 | 0 |
| 2 | 310/576 | 310/576 | 466/564 | 466/864 | 0 |

Precision and recall count a cited row only when it is required and the decision is correct. Exact scoring also checks the value and unit.

## Failures missed by weaker checks

- Run 1 · Correct decision despite failure 48 · Number and unit found in a cited row despite failure 48
- Run 2 · Correct decision despite failure 0 · Number and unit found in a cited row despite failure 50

The two failure counts can overlap.

## Compared with run 1

- Run 2 fixed 67 cases and lost 117 passes. Unsupported answers appeared in 26 cases and disappeared in 24.

Questions share rows and wording. These are descriptive counts on this packet.

Request SHA-256

    4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586

Reference SHA-256

    58b9ae7628c84e44496dbe189587aa134f50e35d57b078b8bba66eb1cc90eabb
