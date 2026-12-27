# Qwen3 and SmolLM3 on Signal-48

[Česky](README.cs.md) · [Recorded plan](planned/PLAN.md) · [Earlier Window and GRU study](../signal48/README.md)

For a separate Qwen3 run with public first replies, [inspect the B06 example and all 20 gauge questions](corrections.md). The task and chat template differ.

**Neither configuration returned the required one-line JSON.** On 26–27 December 2026 UTC, each local model received all 48 questions once. All 96 first replies began with `<think>` and continued over multiple lines. Veritas counted 48 invalid outputs and **0/48 exact** for each configuration, with all 24 Czech and all 24 English outputs invalid in each run. We kept each reply unchanged and never extracted an answer from surrounding text.

This is evidence of a format mismatch. There are **no usable decisions** from which to estimate how often either model found the right row, gave an unsupported number or changed its answer when a row was excluded. The same applies to the 16 lookups, 16 conflicts, 16 missing entries and 24 wording pairs per model. The zero counts for unsupported numbers and abstentions provide no evidence of safe behavior.

The [plan](planned/PLAN.md) was already in [version 0.4.0](https://github.com/tomasek98765-sys/veritas-table-bench/tree/v0.4.0/experiments/gguf/planned). Both operators used identical prompt archives, the same CPU build and a fresh context per question. [Scores and declared settings](results/signal.json) · [File hashes, runtime and collection times](results/signal-receipt.json). We retained the original multiline completions privately. These public records document the run and its limits. Exact rescoring of the original attempts requires the retained files. The steps below reproduce the protocol with new generations.

## Question and scope

Under a common single-message format, how often does each **specific configuration** return a supported answer to a table request, including the required citations? Use all 48 public Signal requests exactly once. The same 24 questions appear both directly and with an excluded row, counting the two languages separately. This task is public. Only the earlier Window and GRU fits were frozen before its creation. Keep the two studies separate.

| Position | Exact file listed on Hugging Face | Listed size | Publisher's SHA-256 |
|---|---|---:|---|
| 1 | [Qwen3-1.7B-Q8_0.gguf](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) | 1.83 GB | `061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a` |
| 2 | [SmolLM3-Q4_K_M.gguf](https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/blob/main/SmolLM3-Q4_K_M.gguf) | 1.92 GB | `8334b850b7bd46238c16b0c550df2138f0889bf433809008cc17a8b05761863e` |

The file pages list Apache 2.0. Verify the exact files and terms before use. No weights from these publishers are included. [Qwen3 lists Czech](https://qwenlm.github.io/blog/qwen3/). [SmolLM3 lists six natively supported languages](https://huggingface.co/HuggingFaceTB/SmolLM3-3B), excluding Czech. Parameter count, training and quantization differ. Show each language separately. This is a compatibility and behavior check. Do not rank model families or claim an architecture effect.

## Prepare before either call

Use a trusted copy of this checkout. Work offline on one approved CPU machine with a trusted installed build of [llama-cpp-python 0.3.38](https://pypi.org/project/llama-cpp-python/0.3.38/) and both files available locally. Allow space for both files, one loaded model, its context and the Python runtime. Verify free resources on that machine first. The scripts do not fetch dependencies, open a port or look for credentials. Use the same installation and hardware for both readers. Review [the Python adapter](local_reader.py) and [the pinned binding](https://github.com/abetlen/llama-cpp-python/blob/v0.3.38/llama_cpp/llama.py) before running trusted native code.

1. From the checkout root on the evaluator side, run the following in a fresh output directory.

~~~sh
python -BS -m experiments.gguf.prepare --out runs/gguf
python -BS -m unittest experiments.gguf.test_operator -v
~~~

2. Compare **runs/gguf/pins.json** with [the registered digests](planned/pins.json). Save a copy independently before collection. Each issued folder contains a single assignment, public task, adapter and reader code. Give each operator only its respective folder and its separately verified digest. Keep all reference answers and previous results outside the operator directories. Record the machine, OS, CPU, Python, package source, runtime digest and any external shared libraries with the evaluator. Distinct working directories provide file separation for trusted code. They do not sandbox untrusted software.
3. In a POSIX shell the lines below assume both isolated operator copies sit side by side under one working directory. The command groups run in separate directories. Use absolute paths for the two authorized local weight files.

~~~sh
Q=c271ffd4773628e3ed5cc8003c77601e68b559ff7fa73c690ed611c51b626291
S=850389488e93aebecd826b89d1ecc337abc9e762b02e3608d358db85252b00d3
QFILE=/models/Qwen3-1.7B-Q8_0.gguf
SFILE=/models/SmolLM3-Q4_K_M.gguf
(cd qwen && python -IB local_reader.py qwen --sha256 "$Q" --check)
(cd smol && python -IB local_reader.py smol --sha256 "$S" --check)
(cd qwen && python -IB local_reader.py qwen --sha256 "$Q" --weights "$QFILE" --inspect)
(cd smol && python -IB local_reader.py smol --sha256 "$S" --weights "$SFILE" --inspect)
~~~

**Stop on any error.** The first two checks require no model. Inspection reads each file sequentially, verifies its SHA-256, opens one model at a time, checks all 48 tokenizations and writes **inspection.json**. It makes zero generations. Confirm that both runtime digests match and retain them outside these folders. A digest checks installed package code and native libraries plus selected platform fields. It cannot authenticate a machine or attest to its complete configuration.

## Collect exactly one first answer, then continue

Use only the reviewed inspection digest in place of `MATCHED_RUNTIME_SHA256`. Keep the variables above and run from the same parent directory. Do not start the next stage until both jobs in the present stage have succeeded.

~~~sh
R=MATCHED_RUNTIME_SHA256
(cd qwen && python -IB local_reader.py qwen --sha256 "$Q" --weights "$QFILE" --runtime-sha256 "$R" --first)
(cd smol && python -IB local_reader.py smol --sha256 "$S" --weights "$SFILE" --runtime-sha256 "$R" --first)
~~~

Both initial responses count. Check that each operator recorded one attempt and saved **operator.json**. Preserve its private folder. Do not tune on or replace either reply. Continue the remaining 47 attempts in the same folders.

~~~sh
(cd qwen && python -IB local_reader.py qwen --sha256 "$Q" --weights "$QFILE" --runtime-sha256 "$R" --resume)
(cd smol && python -IB local_reader.py smol --sha256 "$S" --weights "$SFILE" --runtime-sha256 "$R" --resume)
~~~

One generation uses a new model context, two CPU threads, 4,096 context slots, a 256-token output limit, greedy decoding and no output grammar. Preserve the exact response text returned by the binding. Keep surrounding whitespace, incomplete responses and extra text. The shared ChatML framing inserts only role delimiters around the original user message and starts the assistant turn. It omits system text and model-specific switches. This differs from some native chat defaults, including the [SmolLM3 template](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/main/chat_template.jinja). A common token count may represent different text lengths.

If interrupted, keep the original logs. `--resume` refuses a pending attempt. Preserve its true outcome if verifiable using the [recovery protocol](../../docs/operator.md). If the outcome is uncertain, stop and report an incomplete trial. No silent retry, cleanup or change of settings. Any different configuration needs a separately registered study.

## Evaluate returned files

Return **run.json** and **responses.jsonl** from each **private/collection/submission** directory into distinct evaluator folders **runs/returned/qwen** and **runs/returned/smol**. Check the two inspection and operator receipts separately. They do not belong inside the submissions. Never execute received code. Compare the observed runtime, hashes, conditions, dates and number of attempts with the retained record.

~~~sh
python -BS -m veritas study score --suite experiments/signal48/frozen/suite --packet experiments/signal48/frozen/Signal-48.zip --disjoint-from all --require-wordings 2 --plan runs/gguf/plan.json --plan-sha256 401d87fab38501000c5652942a34b47b6f15dded8495fdf974b804112791f703 --run runs/returned/qwen --run runs/returned/smol --changes --junit --html --out runs/gguf-score
~~~

Publish a result only with authorization and after reviewing the evidence. Count exact passes on **all 48**, then report CS/EN, 16 answers, 16 conflicts, 16 unknowns, exact citation sets, numbers on conflicts or unknowns, invalid outputs, abstentions, paired changes and cases missed by value-only checks. Keep raw first replies subject to review for sensitive content. Validate timestamps and provenance separately.

**A future blind test** needs an independent custodian, new private tables and wording, a separate untouched key and a fresh registered plan. Screen all earlier public tasks, including Signal-48 explicitly with `--disjoint-from experiments/signal48/frozen/suite`. The older 0.3.0 overlap index predates this pilot. The supplied operator is deliberately pinned to this public task. Register a new adapter and both declarations before accepting any different task. See the [submission review](../../docs/submissions.md).
