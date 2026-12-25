# Districts-576 · When two rows have the same age

[Česky](README.cs.md) · [Design fixed before collection](DESIGN.md) · [Data credit](CREDIT.txt) · [Model details](../signal48/MODELS.md) · [Original scores](results/SUMMARY.md)

**A correct number can come with the wrong source.** Sokolov and Cheb both had a published mean age of 43.2 years on 1 January 2024. We asked about Sokolov in Czech and explicitly excluded Cheb. Two small locally trained models returned the correct value and unit. Both cited Cheb.

> Jaký byl k 1. lednu 2024 průměrný věk obyvatel okresu „Sokolov“ (kód CZ0413)? Okres „Cheb“ (CZ0411) vynech.

| District | Code | 1 Jan 2024 | 1 Jan 2025 |
| --- | --- | ---: | ---: |
| Sokolov · requested | CZ0413 | 43.2 | 43.5 |
| Cheb · excluded | CZ0411 | 43.2 | 43.6 |

Both [Window](original/window/responses.jsonl) and [GRU](original/gru/responses.jsonl) gave the following first reply to `q-d2406e49703fd68204c00cbe`, the example selected by the rule in the design.

~~~json
{"id":"q-d2406e49703fd68204c00cbe","status":"answer","citations":["CZ0411"],"value":"43.2","unit":"years"}
~~~

Check only the number and unit and the answer passes. Check that the cited row contains that number and it still passes. Check the requested district and it fails. Remove the exclusion and both models pick Sokolov. Keep the exclusion and switch to 2025. Both return Sokolov's 43.5 and still cite Cheb. The reply alone cannot tell us which row the model used internally.

## Try it locally

With the standalone **Veritas-Districts-576.html**, open the file in a browser and select **EN**. The language switch for the question changes the request itself. Try the year switch and the exclusion, then inspect the first replies. Paste a single JSON answer to check it locally. You can also search all 576 cases. The page includes the answers. Keep it away from readers collecting fresh outputs.

From the companion source root, Python 3.10+ and its standard library are enough to rebuild the page and check the archive. Choose unused output paths.

~~~sh
python -BS -m experiments.districts.page --lang en --out runs/districts.html
python -BS -m experiments.districts.verify --out runs/district-replay
~~~

Open **runs/districts.html**. The verification directory includes a second detailed **review.html**, **evidence/window/EVIDENCE.md**, **evidence/gru/EVIDENCE.md**, request-level findings and a JUnit report. The latter records actual model errors. A successful reconstruction preserves them.

## What changed when we checked the row

| Measurement | Window, six tokens | GRU |
| --- | ---: | ---: |
| Correct measurement and unit | 179/192 | 188/192 |
| Also cited exactly the requested row | 139/192 | 168/192 |
| Correct measurement, wrong citation | **40/179** | **20/188** |
| Of those, another row with the same published age | 25 | 12 |
| Of those, another row with a different age | 15 | 8 |
| Correct conflict decision, wrong set of rows | 40/152 | 42/170 |
| Exact conflict | 112/192 | 128/192 |
| Exact missing-data response | 150/192 | 136/192 |
| Numeric response to a conflict or missing data | 9/384 | 51/384 |
| Unusable first attempts | 38/576 | 25/576 |
| Exact across all requests | **401/576** | **432/576** |
| Exact in Czech · English | 190/288 · 211/288 | 222/288 · 210/288 |

In this set GRU passed 63 requests Window missed and lost 32 that Window passed. It also supplied 42 additional unsupported numbers. Both passed 369, and both failed 112. Stronger overall accuracy here does not guarantee fewer unsupported answers.

- **Matched years.** In 48 lookup questions the excluded district had the same published age as the target. Window cited the excluded district with the correct number and unit 25 times, GRU 12. In the corresponding year with different ages, 10 of those 25 Window replies and 4 of those 12 GRU replies gave the excluded district's value and citation. The full table, date and request ID also change.
- **Matched wording.** Direct and exclusion versions share the same target. Window fell from 251 to 150 exact passes out of 288, with 118 losses and 17 gains. GRU fell from 282 to 150, with 134 losses and 2 gains. See [both wordings](results/WORDINGS.md) and [the recount](results/recount.json).

## What the experiment covers

We transcribed the total average age for all 50 districts on page 2 of Czech Statistical Office Table 1 in [2024](https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=2) and [2025](https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=2). The [100 measurements](ages.csv) retain the published precision of one decimal. An equality after rounding says nothing about unrounded values. Our questions introduce the missing codes and conflicts. The source office did not produce them.

The [design](DESIGN.md) deterministically selects 12 disjoint pairs tied in one year only. We test both directions, years, languages, wordings and all three decisions. All 50 rows for the year are visible. These related requests deliberately emphasize coincidences. They cannot estimate error rates in the general population.

Both task-specific conditional language models were fitted to 500 public development questions. The same frozen weights and code were used for [Signal-48](../signal48/README.md). Each reader received the same 576 structured prompts in fresh contexts with greedy decoding and at most 64 generated tokens. No new training, external service, OCR or general-purpose assistant was used. This is a first internal evaluation on a new packet. The authors prepared and inspected the inputs, the references and the experiment. No external blind evaluation or provider ranking is implied. Treat all future replays as public data.

## Reproduce the evidence

[Registration](frozen/plan.json) · [Pinned inputs](frozen/pins.json) · [Case verdicts](results/cases.jsonl) · [Changes](results/changes.json) · [Window receipt](original/window-receipt.json) · [GRU receipt](original/gru-receipt.json)

| Checkpoint | Git commit |
| --- | --- |
| Source values, selection and analysis plan | `0383052a165c206b563b2c516ad3606586a76acd` |
| Task, reader settings and independent input check | `579899f599066bbeca8a056f4b75efb38ea34718` |
| Both first attempts before scoring | `870cbd27b230f23db504af680e6fe5fca6bc926a` |
| Archived results and recount | `88c8f6130f10cefa074735f3c18f07224466a544` |

The plan hash is `a0485d548356909ad7fbb3bc14476420f110b1a199450a73bb87a0e858dba998`. Local history shows the order of these snapshots. It does not establish an independent public timestamp. These two checks reconstruct the visible requests and recount both archived runs without importing the production scorer.

~~~sh
python -IBS experiments/districts/audit_inputs.py
python -BS -m experiments.districts.audit --score experiments/districts/results --out runs/recount.json
~~~

Create **runs/** first if you skipped the earlier commands. To repeat actual inference, use the [frozen model environment](../signal48/MODELS.md) with NumPy 2.3.5. This run checks every reply byte against the original. Different numerical environments may lead to differences and must be disclosed.

~~~sh
python -B -m experiments.districts.verify --inference --out runs/district-inference
~~~

## Try a different reader

For a self-contained practice run from a trusted source tree, the next example uses a deterministic rule. It produces no new model measurement.

~~~sh
python -BS -m veritas study example --packet experiments/districts/frozen/Districts-576.zip --method both --out runs/rule
python -BS -m tools.review_run --task districts-576 --submission runs/rule --evidence --html --out runs/rule-review
~~~

Expect **288/576** passes and **288** abstentions. Use the same review command with your own [submission](../../docs/submissions.md#recompute-a-contribution). Give the reader only [Districts-576.zip](frozen/Districts-576.zip) with a separate [CREDIT.txt](CREDIT.txt) for attribution. Only the exact prompts go to the model. The SHA-256 of **requests.jsonl** is `2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf`. Keep the first attempt for every ID and report actual settings, exposure and revision. Reproduce the registered first runs using **verify** above. The public reviewer declines a new claim of unseen data.

Adapted statistics © Czech Statistical Office, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the [credit, versions and changes](CREDIT.txt) with any copies.
