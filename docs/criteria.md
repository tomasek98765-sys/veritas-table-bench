# What changes if we ignore citations?

[Česky](criteria.cs.md) · [Study design](../experiments/districts/DESIGN.md) · [Model details](../experiments/signal48/MODELS.md) · [Czech Statistical Office data](../experiments/districts/CREDIT.txt)

On the same 576 district questions, **GRU passed 31 more cases than Window**. A check that skipped the citation field entirely would instead accept three more Window replies. All 1,152 original attempts are unchanged. Only the exact check determines the benchmark score.

![GRU leads by 31 exact passes and by 13 when only the citation format is checked. Window leads by 3 if citations are ignored.](demo/criteria.svg)

## A conflict with one side missing

The Czech question in `q-0de8916c7e4342abf36542ef` asks for Děčín in 2025 using code CZ0413. The conflict is deliberate. That code belongs to Sokolov. Both models noticed the conflict. [Window](../experiments/districts/original/window/responses.jsonl) cited Děčín twice. [GRU](../experiments/districts/original/gru/responses.jsonl) identified both places.

| What the request names | Code | Mean age in years on 1 January 2025 |
| --- | --- | ---: |
| District name · Děčín | CZ0421 | 43.7 |
| District code · Sokolov | CZ0413 | 43.5 |

The first response from Window was

~~~json
{"id":"q-0de8916c7e4342abf36542ef","status":"conflict","citations":["CZ0421","CZ0421"],"value":null,"unit":null}
~~~

The correct decision alone gives no evidence that the reader found the other district. Check the original verdict in a trusted checkout or the **developer** folder of the research ZIP with Python 3.10+.

~~~sh
python -BS -m veritas study explain --suite experiments/districts/frozen/suite --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/window --run experiments/districts/original/gru --request q-0de8916c7e4342abf36542ef --language en
~~~

## How 31 became 3 in the other direction

Both models saw the same table and question for each case. The three checks retain the same denominator. A correct answer requires a correct decision, an exact decimal measurement and the prescribed unit when a number is appropriate, or null measurement fields otherwise.

| Rule | Window | GRU | Both pass | Only Window | Only GRU | Neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact source rows and valid format | 401 | 432 | 369 | 32 | 63 | 112 |
| Valid format, ignore which rows were cited | 481 | 494 | 453 | 28 | 41 | 54 |
| Ignore the citation field entirely | 507 | 504 | 483 | 24 | 21 | 48 |

- Skipping the row comparison adds 80 Window passes and 62 GRU passes. Among numeric lookups, 40 and 20 correct measurements had wrong citations. The remaining 40 and 42 discrepancies were conflicts with wrong evidence.
- Skipping the citation field also accepts 26 Window and 10 GRU replies that repeated the same row for a conflict. The difference of 16 moves a 13-case GRU lead to a three-case Window lead.
- Invalid IDs, wrong decisions, malformed JSON, missing replies and other non-citation errors still fail. The diagnostic never edits a reply or replaces a verdict.

## Does this happen across tasks?

This is a retrospective check selected after inspecting the archived errors. We ran it on every original two-reader study in the collection. Window and GRU are two small locally trained language models. Bayes and Tree are classifiers. This comparison provides no evidence about GPT. The studies reuse data and prompts. Read each row separately.

| Task | Readers A · B | Cases | Exact A · B | Valid format A · B | Ignore citations A · B |
| --- | --- | ---: | ---: | ---: | ---: |
| Districts-576 | Window · GRU | 576 | 401 · 432 | 481 · 494 | 507 · 504 |
| Signal-48 | Window · GRU | 48 | 28 · 28 | 31 · 30 | 32 · 30 |
| Filters-756 | Window · GRU | 756 | 701 · 754 | 701 · 754 | 706 · 754 |
| Order-1512 | Window · GRU | 1512 | 1439 · 1504 | 1439 · 1504 | 1481 · 1510 |
| Territories-80 | Bayes · Tree | 80 | 52 · 48 | 54 · 48 | 54 · 48 |
| Tables-576 | Bayes · Tree | 576 | 350 · 264 | 354 · 264 | 354 · 264 |
| Depots-864 | Bayes · Tree | 864 | 574 · 524 | 622 · 524 | 622 · 524 |
| Wordings-5184 | Bayes · Tree | 5184 | 3473 · 3209 | 3755 · 3209 | 3755 · 3209 |

Only Districts reverses a strict lead. Signal starts tied. Removing each matched district pair as targets in turn leaves 528 questions per check. The exact GRU lead ranges from 20 to 36. Ignoring citations gives Window a lead of one to six. The underlying rows remain visible. These overlapping recalculations are sensitivity checks, not independent samples.

**Wording matters.** On the 288 direct questions, GRU leads under all three checks. On the 288 questions that explicitly exclude a row, both pass 150 exactly. Ignoring citations gives Window 234 and GRU 218. The pooled result depends on the mixture of prompts. A three-case difference cannot establish general superiority.

## Reproduce the comparison offline

Use a new folder. The first command checks eight original reader pairs, regenerates the data behind both charts and independently reconstructs all Districts decisions from the pinned prompts and replies. The second runs the public comparison on two saved Order submissions.

~~~sh
python -BS -m experiments.criteria --out runs/criteria
python -BS -m tools.compare_checks --task order-1512 --first experiments/order/original/window --second experiments/order/original/gru --out runs/order-checks
~~~

Open **runs/criteria/SUMMARY.md** and **Districts-576/CHECKS.md** inside that folder. Each **pairs.jsonl** records the first criterion met for each reader, using opaque IDs. **checks.json** pins both manifests, reply streams and paired records. **Districts-576/subsets.json** gives all twelve target exclusions and the wording, year and equal-age breakdowns. Expected SHA-256 of **runs/criteria/SHA256SUMS** is `42f17d2011d54e7d353861ef2b522a116511896b7349321415c5a13798efa646`.

For new public contributions, [check provenance and settings](submissions.md#recompute-a-contribution) and pass both folders in the declared order. If either submitted run claims a public packet was unseen, this path stops. The historical replay retains the original acquisition records. For a [new registered study](fresh-study.md) with two readers, add `--compare-checks` to **tools.fresh_study score**. Open **criteria/CHECKS.md** in the score folder. Keep the original plan, metadata, source credits and strict report with any analysis.
