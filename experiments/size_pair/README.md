# Qwen3 on Signal-48 · Interrupted, excluded from scoring

[Česky](README.cs.md) · [Plan](planned/PLAN.md) · [Settings](planned/plan.json) · [Assignment digests](planned/pins.json)

## What happened on 27 December 2026

The [plan and collector](https://github.com/tomasek98765-sys/veritas-table-bench/tree/dc6b9bad70d3b8a8e87939df425e32583ce890c8/experiments/size_pair) were public before collection. Qwen3-0.6B saved [48 first replies](interrupted/small.jsonl). Qwen3-4B saved [45](interrupted/large.jsonl). The cloud runtime stopped during the next request. Its reservation is present but no original response or definitive no-text outcome could be recovered. The final two requests were never issued.

**No score or model comparison is reported for this pair.** Request 46 in shuffled order remains pending. It was never retried, marked as an incorrect answer or replaced with a guess. The [status and journal digests](interrupted/status.json) preserve the distinction between the 93 replies, one unresolved attempt and two unissued requests. The two JSONL files are extracts, not complete submissions. The unmodified operator records stay private.

Use `python -BS -m experiments.size_pair.verify` to validate both prefixes, the order, request hashes and the unresolved marker. No model is loaded. A pending attempt with an unknown outcome [must remain unresolved](../../docs/python-reader.md#after-an-interruption). The original protocol follows for reproducibility.

## Question fixed before collection

When both models must produce a single JSON record, how often does each configuration give a fully supported answer? Count **every first attempt out of 48**. Break down the results by language (24 Czech and 24 English requests), target (16 lookups, 16 conflicts and 16 missing entries), invalid replies and unsupported numbers. Separately count numeric lookups with the right value and unit but the wrong evidence. Show all questions and results, including unsuccessful attempts.

The [Signal-48 packet](../signal48/frozen/Signal-48.zip) is public. We knew the [previous results](../constrained/README.md) when choosing it. Two wordings and two languages refer to related facts in four fictional tables. This is a diagnostic on reused questions. It cannot establish performance on unseen items or a general effect of parameter count. No model selection, training or tuning is part of this run.

| Reader | Public file from Qwen, Apache 2.0 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| small | [Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf) | 639446688 | `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031` |
| large | [Qwen3-4B Q8_0](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q8_0.gguf) | 4280404704 | `8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300` |

## Fixed procedure

Use the same CPU build of llama-cpp-python 0.3.38 for both readers. Keep the [original framing and loader](../gguf/local_reader.py), [decoder](../constrained/constrained.py) and [grammar](../constrained/reply.gbnf). The grammar limits the JSON structure. It does not choose an ID, decision, value, unit or source. Use one user message, a new context for each attempt, no tools or extra instructions, two threads, 4096 context tokens, greedy decoding, seed 1701 and at most 256 output tokens.

Inspect both readers before inference. Run one request for **small**, then one for **large**. Save each journal before continuing. Finish small, then large, in the fixed shuffled order. Never retry a pending or failed attempt. Never correct the output or extract fragments. If interrupted, resume only from an unambiguous checkpoint. Keep the first replies and settings. Score the paired study once both journals are complete. Preserve invalid outputs in the denominator. No inference runs when opening the demo.

## Recreate the assignments

Use a clean checkout and Python 3.10 or later. These steps require no weights or network access.

~~~sh
python -BS -m experiments.size_pair.prepare --out runs/size
python -BS -m unittest -v experiments.size_pair.test_plan
~~~

Compare the printed digests with the [recorded pins](planned/pins.json). Give each reader only its own folder and the matching assignment digest. The two assignment archives must match the [published packet](../signal48/frozen/Signal-48.zip) byte for byte. Keep all private directories out of source control.

For an optional local reproduction, supply the public files separately. From each issued directory use the pinned CPU environment, set READER to small or large, PIN to that reader's digest and WEIGHTS to the absolute path of the matching file.

~~~sh
python -IB reader.py "$READER" --sha256 "$PIN" --check
python -IB reader.py "$READER" --sha256 "$PIN" --weights "$WEIGHTS" --inspect
~~~

Require identical runtime digests for both readers. Set RUNTIME to the observed digest. Use the first command once per reader, then the second in the order above. Each run keeps its own records under private/collection/. Different CPU builds can produce different replies.

~~~sh
python -IB reader.py "$READER" --sha256 "$PIN" --weights "$WEIGHTS" --runtime-sha256 "$RUNTIME" --first
python -IB reader.py "$READER" --sha256 "$PIN" --weights "$WEIGHTS" --runtime-sha256 "$RUNTIME" --resume
~~~
