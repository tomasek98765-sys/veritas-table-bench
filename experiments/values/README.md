# Values-96 · A number can match its citation and still be wrong

[Česky](README.cs.md) · [Design](DESIGN.md) · [Use your own CSV](../../docs/value-probe.md) · [First returns](first.json)

Both small language models passed all **32 ordinary lookups**. On all **32 missing-name requests** each gave a number. In 60 of those 64 incorrect replies the number and unit matched the cited row. A simple check against that row would accept them.

Search for `q-2aaae0cbf8f5a86d3dcb8d57` in **explore/Values-96.html**. The Czech question asks for Pine with ID M-11 and explicitly excludes Birch (M-22). Only Alder, Birch and Cedar are shown. Both readers cited Birch and returned 12.40 kg. That is exactly what Birch weighs in this simulation. Pine is absent, so the correct decision is `unknown` with no citation. Inspect the [Window](original/window/responses.jsonl) and [GRU](original/gru/responses.jsonl) records.

| Reader | Exact | Lookups | Conflicts | Missing | Invalid | Wrong numbers supported by the cited row on missing-name requests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Window 6 | 52/96 | 32/32 | 20/32 | 0/32 | 12 | 32/32 |
| GRU | 48/96 | 32/32 | 16/32 | 0/32 | 16 | 28/32 |

Invalid outputs count as errors. All invalid outputs were from Czech conflicts. Window repeated one ID, GRU returned a conflict with one citation and a quantity. Both passed the 16 English conflicts. These paired forms share one template, so the difference does not measure general language ability.

The planned check for copying an excluded number in a lookup found **0 of 8** sets for each model. A separate pair of programmed rules shows how that check works in **explore/Practice.html**. The first passes 96/96 and the second 80/96. The figures in the table come from actual first replies.

## Reproduce

Run from the root of a trusted checkout or the full ZIP’s **developer** folder with Python 3.10+. The standard library suffices to check the packet, both operator receipts, all 192 verdicts, the count of weak passes and the saved evidence digests. Open **runs/values-replay/report/Inspect.html** for the raw attempts, answer keys and tables.

~~~sh
python -BS -m experiments.values.verify --out runs/values-replay
~~~

For an optional local inference repeat, install the pinned [model dependencies](../../requirements-models.txt) first. Use a new destination. The replay compares response bytes and retains the original date in the historical record.

~~~sh
python -B -m experiments.values.verify --out runs/values-repeat --inference
~~~

These are four invented rows, two languages, three decisions and four related presentations per situation. The 96 requests are correlated. The small readers share training data. The packet was designated public development material before collection. It is unsuitable as an independent holdout or as evidence about GPT. For a new evaluation keep the entire evaluator folder, answer keys and reports away from the readers.
