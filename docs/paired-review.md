# Which answers got worse?

[Česky](paired-review.cs.md) · [Check a key](key-review.md) · [Use your own table](value-probe.md)

Open **explore/Pairs.html** in the full ZIP or generate a new report below. Select a count in the matrix to see the request IDs. Rows give the first system’s result, columns the second. “Both” means one correct answer in each language, including the cited rows. The pages run offline without JavaScript.

## Recheck 288 pairs

Run the commands from the repository root or the ZIP’s **developer** folder with Python 3.10 or later. Each output directory must be new.

~~~sh
python -BS -m tools.compare_pairs --districts-example --out runs/district-pairs
~~~

Open **runs/district-pairs/Pairs.html**. This recomputes 1,152 original attempts in [Districts-576](../experiments/districts/README.md) using the saved input and model manifests. The questions use average ages from the Czech Statistical Office. The two small local language models answered the same questions once each. The new comparison is retrospective.

| Strict measure | Window 6 | GRU |
| --- | ---: | ---: |
| Correct individual answers out of 576 | 401 | 432 |
| Correct in both languages out of 288 | 142 | 178 |
| Unsupported numbers out of 576 | 9 | 51 |

GRU fixed 63 answers and lost 32. It passed both languages on 45 previously incomplete pairs and lost that result on nine others. Two pairs switched from English only to Czech only. Those two changes cancel out in the total.

Choose **Both → CS only**. In the first pair, search for `q-e244dc6b6159b9d4ea0d4082` inside each of **experiments/districts/original/window/responses.jsonl** and **experiments/districts/original/gru/responses.jsonl**. The requested data was missing. The first reader declined to give a number and passed. The second gave 43.2 years for row CZ0425 in English, an unsupported answer. Both passed in Czech.

## Compare your own runs

The following example works with two scripted rules on 30 bilingual order corrections. It uses no model service.

~~~sh
python -BS -m tools.replay --with-orders --out runs/shop
python -BS -m veritas study prepare --suite runs/shop/orders/suite --zip --out runs/orders.zip
python -BS -m veritas study example --packet runs/orders.zip --method id --out runs/by-id
python -BS -m veritas study example --packet runs/orders.zip --method both --out runs/by-both
python -BS -m tools.compare_pairs --suite runs/shop/orders/suite --packet runs/orders.zip --baseline runs/by-id --candidate runs/by-both --out runs/order-pairs
~~~

The second rule improves from 26/60 to 38/60 with 18 fixes and six regressions. Add `--fail-on-regression` to the last command and use a new output directory. You will get the full report and exit code 1. Add `--fail-on-new-unsupported` to catch new numerical claims on conflicts or missing data, including cases already wrong for another reason. Both switches can be combined. Success returns 0. An input error returns 2.

For a new public comparison, replace both submission directories with your own **run.json** and **responses.jsonl** folders for the same packet. Keep the trusted suite and packet outside submitted directories. Use `--task districts-576` instead of `--suite` and `--packet` for new public runs on the named task. The archive switch accepts only the pinned originals. Use a separate [registered study](fresh-study.md) for a new withheld task.

## Check a single contribution

~~~sh
python -BS -m tools.review_run --suite runs/shop/orders/suite --packet runs/orders.zip --submission runs/by-id --require-full-pairing --evidence --out runs/one
~~~

The original review remains available. **LANGUAGE-PAIRS.md** and **language-pairs.json** record paired outcomes. Use `--language-pairs` in place of `--require-full-pairing` to disclose partial coverage in a single review. The paired comparison always requires full coverage. For example, public-500 has just two unambiguous pairs and 496 unmatched requests under this rule.

## What the comparison can establish

- Match by suite, document, selector ID and normalized label, plus registered variant fields where available. Require a unique Czech and English question with the same reference. A custom suite must make each pair unique. Manually check the translations.
- Both submissions must use the same packet, reader kind, interface and declared exposure. Revisions and settings must be known. Generation parameters must match. Review provenance independently. Identical replies are flagged and do not establish independent collection.
- Invalid attempts fail the strict check. Only pairs with two valid outputs count toward content agreement. Same errors include matching citations. Several events can apply to one request. A filter counts a pair just once.
- **paired.json** records input hashes, paired outcomes and changes by request. The result omits response text. It can still reveal answer categories and the structure of a test. Keep it with the evaluator.
- Repeated tables and shared wording limit generalization. These counts do not prove a language effect or predict a different model’s behavior.
