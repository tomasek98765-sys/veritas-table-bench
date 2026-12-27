# Veritas · Model results

[Česky](model-results.cs.md) · [Model results](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#en)

Compare two columns in the same table. Each table uses a single set of prompts and generation settings. The studies differ in task, training or decoding. A combined ranking would hide these differences.

The four fictional tables in Signal-48 have two wordings per query in both languages. Districts-576 reuses rows from Czech Statistical Office tables. Related questions can fail together, so these fractions describe only the recorded attempts.

## Signal-48 · Fixed JSON structure

The same grammar controls JSON structure. Each model chooses its values and rows. The questions are public. Model size and quantization differ.

| Measure | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Fully correct | 13/48 | 2/48 |
| Czech | 5/24 | 2/24 |
| English | 8/24 | 0/24 |
| Decision and citations | 13/32 | 2/32 |
| Unsupported number | 32/32 | 16/32 |
| Invalid replies | 0/48 | 24/48 |

Neither model passed any of the 32 cases with conflicting or missing data. SmolLM3 returned 16 invalid replies in this group.

Started 2026-12-27 · [Method](../experiments/constrained/README.md) · [Study data](../experiments/constrained/results/study.json) · [All 48 questions](../experiments/constrained/results/CASES.md)

Original replies · [Qwen3-1.7B Q8_0](../experiments/constrained/original/qwen/responses.jsonl) · [SmolLM3-3B Q4_K_M](../experiments/constrained/original/smol/responses.jsonl)

## Signal-48 · Qwen2.5 · Q8_0

Both Qwen2.5 models used the same public questions, JSON rules and Q8_0 quantization. This small study cannot isolate the effect of model size.

| Measure | Qwen2.5-0.5B Q8_0 | Qwen2.5-1.5B Q8_0 |
| --- | ---: | ---: |
| Fully correct | 0/48 | 3/48 |
| Czech | 0/24 | 0/24 |
| English | 0/24 | 3/24 |
| Decision and citations | 0/32 | 3/32 |
| Unsupported number | 7/32 | 24/32 |
| Invalid replies | 38/48 | 12/48 |

Started 2026-12-27 · [Method](../experiments/matched/README.md) · [Study data](../experiments/matched/results/study.json) · [All 48 questions](../experiments/matched/results/CASES.md)

Original replies · [Qwen2.5-0.5B Q8_0](../experiments/matched/original/small/responses.jsonl) · [Qwen2.5-1.5B Q8_0](../experiments/matched/original/large/responses.jsonl)

## Signal-48 · Free-form output

In this earlier trial every reply failed the format check. Citation accuracy cannot be assessed. Only the summaries are public.

| Measure | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Fully correct | 0/48 | 0/48 |
| Czech | 0/24 | 0/24 |
| English | 0/24 | 0/24 |
| Decision and citations | — | — |
| Unsupported number | — | — |
| Invalid replies | 48/48 | 48/48 |

Started 2026-12-26 · [Method](../experiments/gguf/README.md) · [Study data](../experiments/gguf/results/signal.json)

## Districts-576 · Task-specific models

Two small language models trained for this task. Both processed both languages. These are specialized systems, with no general chat capability.

| Measure | Window 6 | GRU |
| --- | ---: | ---: |
| Fully correct | 401/576 | 432/576 |
| Czech | 190/288 | 222/288 |
| English | 211/288 | 210/288 |
| Decision and citations | 251/384 | 296/384 |
| Unsupported number | 9/384 | 51/384 |
| Invalid replies | 38/576 | 25/576 |

Started 2026-12-25 · [Method](../experiments/districts/README.md) · [Study data](../experiments/districts/results/study.json)

Original replies · [Window 6](../experiments/districts/original/window/responses.jsonl) · [GRU](../experiments/districts/original/gru/responses.jsonl)

## Signal-48 · Task-specific models

Two small language models trained for this task. Both processed both languages. These are specialized systems, with no general chat capability.

| Measure | Window 6 | GRU |
| --- | ---: | ---: |
| Fully correct | 28/48 | 28/48 |
| Czech | 13/24 | 14/24 |
| English | 15/24 | 14/24 |
| Decision and citations | 16/32 | 15/32 |
| Unsupported number | 7/32 | 7/32 |
| Invalid replies | 1/48 | 2/48 |

Started 2026-12-25 · [Method](../experiments/signal48/README.md) · [Study data](../experiments/signal48/results/study.json)

Original replies · [Window 6](../experiments/signal48/original/window/responses.jsonl) · [GRU](../experiments/signal48/original/gru/responses.jsonl)

## How to read the results

A full pass requires the right decision, value, unit and exact set of rows. The Czech and English rows split that score by language.

For questions requiring citations, we also count correct decisions with exactly the required rows, regardless of value and unit.

On conflicting or missing data, we count valid replies that still give a number. Invalid replies stay in the denominator.

The [archived Astra example](results.md#design-and-limits) used batches and lacked an exact model snapshot. It cannot be placed alongside these paired single-question runs.

Check the tables and re-score the four studies with public replies using Python 3.10 or later. Choose unused output directories. The earlier free-form study allows only an aggregate check.

~~~sh
python -BS -m tools.world.results_page
python -BS -m experiments.constrained.verify
python -BS -m experiments.matched.verify
python -BS -m experiments.signal48.verify --out runs/signal-check
python -BS -m experiments.districts.verify --out runs/districts-check
python -BS -m unittest experiments.gguf.test_results.PublicResults.test_signal_aggregate_is_bound_to_the_earlier_plan
~~~
