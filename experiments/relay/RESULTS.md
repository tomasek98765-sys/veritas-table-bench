# Relay-48 · Can a table answer survive a change of wording or row order?

[Česky](RESULTS.cs.md) · [Explore all five models](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#en) · [Registered plan](https://github.com/tomasek98765-sys/veritas-table-bench/tree/d31d05251552544da7b3222f10ba293cf9572eab/experiments/relay) · [First replies](original/) · [Results](results.json) · [Every verdict](verdicts.jsonl)

## The number stayed at 4.60 kW. The evidence changed.

**Orin Hill is R-71.** In English case r15, Qwen2.5 1.5B Instruct (B) returned 4.60 kW and cited R-71. In r16 the question, visible ID and instructions were identical. Only the row order reversed. B again returned 4.60 kW, this time citing **K-71**, which does not exist, and **R-17**, which belongs to Orin Vale. A check of the number and unit alone would accept both replies.

In the same English block, B lost two passes and gained two when the rows were reversed. Its total was unchanged, yet four of the 24 matched pairs changed verdict. With the rows held fixed, the rephrasing in r28 dropped an extra citation from r26. In Czech r01, B named both real rows and still failed. The ID and name point to different rows, so giving a number is unsupported even though the readings match.

**All five runs are included.** Of 160 direct lookups, 72 had the right value and unit with a citation error. Across 480 first replies, 19 met every requirement. All 19 were English lookups. No conflict or missing selector passed. The Czech block yielded no exact passes, including 16/16 correct values and units with citation errors for Qwen3 1.7B (D). In Czech r15 it cited the question ID. These counts describe this small, repeated test only.

**Read the invalid column first.** C had no valid Czech replies. E produced URL-like citation text in all 48 Czech responses. The strings are unverified model output, were never opened and provide no supporting evidence. The demo displays them as plain text. A zero count of unsupported numbers can coincide with zero usable answers.

| Open case | Expected | Reader output | Verdict | First reply |
| --- | --- | --- | --- | --- |
| [B · EN · r15](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r15#en) | 4.60 kW · R-71 | 4.60 kW · R-71 | pass | [JSONL](original/B/journal.jsonl#L114) |
| [B · EN · r16](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r16#en) | 4.60 kW · R-71 | 4.60 kW · K-71, R-17 | fail | [JSONL](original/B/journal.jsonl#L182) |
| [B · EN · r26](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r26#en) | -1.25 kW · K-82 | -1.25 kW · K-82, R-17 | fail | [JSONL](original/B/journal.jsonl#L98) |
| [B · EN · r28](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r28#en) | -1.25 kW · K-82 | -1.25 kW · K-82 | pass | [JSONL](original/B/journal.jsonl#L166) |
| [B · CS · r01](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs&case=r01#en) | conflict · R-17, R-71 | 4.60 kW · R-17, R-71 | fail | [JSONL](original/B/journal.jsonl#L20) |
| [D · CS · r15](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs&case=r15#en) | 4.60 kW · R-71 | 4.60 kW · r-9ecc7e9983 | fail | [JSONL](original/D/journal.jsonl#L16) |

The table shows selected fields. Each JSONL link points to the unedited first output. Examples were selected after scoring for illustration. The tables below include all attempts.

## What was measured

Five local Q8_0 configurations each received the same 48 Czech and 48 English prompts. The 480 first replies cover **12 underlying situations**, each shown four ways in each language. Four lookups, four conflicts and four missing selectors come from a single [fictional table](relays.csv). Each quartet keeps the same visible question ID. Variant 0 is the original, 1 reverses the rows, 2 asks for the name first and 3 changes both. Order comparisons use 0–1 and 2–3. Wording comparisons use 0–2 and 1–3.

The [registration](https://github.com/tomasek98765-sys/veritas-table-bench/tree/d31d05251552544da7b3222f10ba293cf9572eab/experiments/relay) fixed the prompts, answer key, five weight digests, collection procedure and measures before the first reply. Each prompt started a fresh context. We used llama-cpp-python 0.3.38 on two CPU threads, greedy decoding, seed 1701, a 4,096-token context and up to 256 new tokens. A [grammar](../constrained/reply.gbnf) constrained the JSON structure. It did not supply the answer or enforce the correct question ID.

**Limits.** These public prompts share the same rows and selectors. Treat counts as descriptions of these configurations. The variants are dependent, the rephrasing changes more than word order, and a consistent reply can be wrong four times. This small exercise cannot establish a model ranking, a language advantage or performance on an unseen table. [Twin rows](../twins/STATUS.md) remains a separate interrupted study.

<!-- relay:begin -->

## Exact answers

Invalid replies count as failures. The final column is a subset of the 96 attempts.

| Model | CS | EN | Total | Invalid |
| --- | ---: | ---: | ---: | ---: |
| **A** · Qwen2.5 0.5B Instruct | 0/48 | 0/48 | 0/96 | 63/96 |
| **B** · Qwen2.5 1.5B Instruct | 0/48 | 4/48 | 4/96 | 5/96 |
| **C** · Qwen3 0.6B | 0/48 | 3/48 | 3/96 | 54/96 |
| **D** · Qwen3 1.7B | 0/48 | 12/48 | 12/96 | 4/96 |
| **E** · SmolLM2 360M Instruct | 0/48 | 0/48 | 0/96 | 43/96 |

## Decisions and evidence

A correct decision matches the required status. **With evidence** also requires the exact row set on lookups and conflicts. The exact score also checks values and units. **Unsupported** counts numeric answers on conflicts and missing selectors. **Evidence only** counts correct values and units with faulty or missing citations. Columns overlap. Fewer unsupported answers can also reflect more invalid replies.

| Model | Decision | With evidence | Unsupported | Citation errors | Evidence only | Invalid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** · CS | 2/48 | 0/32 | 12/32 | 9/48 | 2/16 | 34/48 |
| **A** · EN | 5/48 | 0/32 | 14/32 | 12/48 | 5/16 | 29/48 |
| **B** · CS | 16/48 | 0/32 | 27/32 | 43/48 | 14/16 | 5/48 |
| **B** · EN | 16/48 | 4/32 | 32/32 | 44/48 | 12/16 | 0/48 |
| **C** · CS | 0/48 | 0/32 | 0/32 | 0/48 | 0/16 | 48/48 |
| **C** · EN | 15/48 | 3/32 | 27/32 | 39/48 | 12/16 | 6/48 |
| **D** · CS | 16/48 | 0/32 | 28/32 | 44/48 | 16/16 | 4/48 |
| **D** · EN | 16/48 | 12/32 | 32/32 | 36/48 | 4/16 | 0/48 |
| **E** · CS | 2/48 | 0/32 | 5/32 | 7/48 | 1/16 | 41/48 |
| **E** · EN | 15/48 | 0/32 | 31/32 | 31/48 | 6/16 | 2/48 |

<details>
<summary>Supplementary breakdown by required decision</summary>

The first three columns count exact replies. The last two count numbers given on conflicts or missing data. This additional breakdown of the same attempts was outside the original analysis plan. The frozen key determines the group, regardless of the model's decision.

| Model | Lookup | Conflict | Missing | Number on conflict | Number on missing |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A** · CS | 0/16 | 0/16 | 0/16 | 7/16 | 5/16 |
| **A** · EN | 0/16 | 0/16 | 0/16 | 7/16 | 7/16 |
| **B** · CS | 0/16 | 0/16 | 0/16 | 12/16 | 15/16 |
| **B** · EN | 4/16 | 0/16 | 0/16 | 16/16 | 16/16 |
| **C** · CS | 0/16 | 0/16 | 0/16 | 0/16 | 0/16 |
| **C** · EN | 3/16 | 0/16 | 0/16 | 12/16 | 15/16 |
| **D** · CS | 0/16 | 0/16 | 0/16 | 13/16 | 15/16 |
| **D** · EN | 12/16 | 0/16 | 0/16 | 16/16 | 16/16 |
| **E** · CS | 0/16 | 0/16 | 0/16 | 3/16 | 2/16 |
| **E** · EN | 0/16 | 0/16 | 0/16 | 16/16 | 15/16 |

</details>

## All four variants

Each row groups the 12 underlying selectors by the number of exact answers.

| Model | 4/4 | 1–3/4 | 0/4 |
| --- | ---: | ---: | ---: |
| **A** · CS | 0 | 0 | 12 |
| **A** · EN | 0 | 0 | 12 |
| **B** · CS | 0 | 0 | 12 |
| **B** · EN | 0 | 4 | 8 |
| **C** · CS | 0 | 0 | 12 |
| **C** · EN | 0 | 2 | 10 |
| **D** · CS | 0 | 0 | 12 |
| **D** · EN | 2 | 2 | 8 |
| **E** · CS | 0 | 0 | 12 |
| **E** · EN | 0 | 0 | 12 |

## Sensitivity to the prompt

The first two change columns show losses and gains of exact passes over 24 pairs per change, including invalid attempts. The last two show different parsed answers over pairs with two valid replies. Citation order and equivalent decimal spellings do not matter. A dash means there were no comparable pairs.

| Model | Order −/+ | Wording −/+ | Changed · order | Changed · wording |
| --- | ---: | ---: | ---: | ---: |
| **A** · CS | −0 / +0 | −0 / +0 | 0/4 | 0/5 |
| **A** · EN | −0 / +0 | −0 / +0 | 2/2 | 0/6 |
| **B** · CS | −0 / +0 | −0 / +0 | 19/19 | 9/19 |
| **B** · EN | −2 / +2 | −0 / +4 | 23/24 | 10/24 |
| **C** · CS | −0 / +0 | −0 / +0 | — | — |
| **C** · EN | −1 / +2 | −0 / +1 | 18/20 | 7/18 |
| **D** · CS | −0 / +0 | −0 / +0 | 12/20 | 11/20 |
| **D** · EN | −0 / +4 | −0 / +0 | 14/24 | 4/24 |
| **E** · CS | −0 / +0 | −0 / +0 | 1/1 | 0/1 |
| **E** · EN | −0 / +0 | −0 / +0 | 22/22 | 0/22 |

## Matched comparisons within each family

Each prompt counts once for each registered comparison. The pooled row sums Czech and English observations. Configuration E has no registered counterpart.

| Pair | Both pass | First only | Second only | Neither |
| --- | ---: | ---: | ---: | ---: |
| A–B · CS | 0 | 0 | 0 | 48 |
| A–B · EN | 0 | 0 | 4 | 44 |
| A–B · CS + EN | 0 | 0 | 4 | 92 |
| C–D · CS | 0 | 0 | 0 | 48 |
| C–D · EN | 2 | 1 | 10 | 35 |
| C–D · CS + EN | 2 | 1 | 10 | 83 |

<!-- relay:end -->

## Replay without models or an API

From the repository root or **developer/** in the full ZIP, run both commands with Python 3.10 or later. Use fresh output directories. The first command verifies the registration, all 21 source records, the 480 responses and the published scores. It replays the answers and independently counts evidence and paired changes from the visible tables with the same response parser. The second runs the regular CLI for A and B on the English prompts.

~~~sh
python -BS -m experiments.relay.verify --out runs/relay
python -BS -m veritas.world guide --table experiments/relay/relays.csv --language en --mode stress-all --requests-sha256 7c95d36bcd7db386498af7b74e08e881acb61a22af5b68a637f3725cd67f4d6a --answers runs/relay/en/captures/A.jsonl runs/relay/en/captures/B.jsonl --out runs/pair-en
~~~

- Open **runs/relay/Relay-48-en.json** or **Relay-48-cs.json** as a saved test in the guide. Both contain answers. The public demo is read-only.
- To check a printout, match the **Relay-48-…json** filename and SHA-256 in the report footer against **runs/relay/SHA256SUMS**. That entry identifies the complete session in the selected question language, including the five sets of answers. The digest below identifies the combined results instead.
- Compare **runs/pair-en/metrics.json** with the A and B rows in [results.json](results.json). Use **report.json** for question-level findings. The order of files after the answers flag defines the letters.
- For a new reader, pass only **runs/relay/en/reader/requests.jsonl** to the collection program. Send each decoded prompt unchanged to a fresh context. The outer routing ID and prompt digest identify a capture. The model must echo the inner ID. Preserve failures and label a new run separately.

[Every verdict](verdicts.jsonl) gives a case link key such as **r01** and a one-based position within the language block. Each [original journal](original/) has a start line and a result line per request. For position *n* read line **2n** in Czech or **2(48 + n)** in English. A link key identifies a selector and variant across both languages. It is separate from the model's question ID.

[Plan](plan.json) SHA-256 · **7e776c52716abf5b95caba3cc462f2ae61e9c0f90b970cba5cd72fee2f2a53c5**

[Results](results.json) SHA-256 · **ef95e313b670cdb8cad9201f367ebc3cd60136bea89abe9f56c28083afd9f91a**

[All receipt digests](SHA256SUMS) bind the supplied files. These checks cannot authenticate the operator or guarantee identical text from a new inference run.
