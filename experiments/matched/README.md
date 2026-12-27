# Qwen2.5 Instruct at two sizes on Signal-48

[Česky](README.cs.md) · [Plan](planned/PLAN.md) · [Settings](planned/plan.json) · [Assignment digests](planned/pins.json)

## Question fixed before collection

When both models must produce a single JSON record, how often does each configuration give a fully supported answer? Count **every first attempt out of 48**. Break down the results by language (24 Czech and 24 English requests), target (16 lookups, 16 conflicts and 16 missing entries), invalid replies and unsupported numbers. Separately count numeric lookups with the right value and unit but the wrong evidence. Show all questions and results, including unsuccessful attempts.

The [Signal-48 packet](../signal48/frozen/Signal-48.zip) is public. We knew the [previous results](../constrained/README.md) when choosing it. Two wordings and two languages refer to related facts in four fictional tables. This is a diagnostic on reused questions. It cannot establish performance on unseen items or a general effect of parameter count. No tuning or training is part of this run.

| Reader | Public file from Qwen, Apache 2.0 | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| small | [Qwen2.5-0.5B-Instruct Q8_0](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q8_0.gguf) | 675710816 | `ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e` |
| large | [Qwen2.5-1.5B-Instruct Q8_0](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q8_0.gguf) | 1894532128 | `d7efb072e7724d25048a4fda0a3e10b04bdef5d06b1403a1c93bd9f1240a63c8` |

The prior [Qwen3 attempt](../size_pair/README.md) stopped with an unresolved request. We chose two smaller public files from another model family to reduce CPU time and memory use. Both sizes and the rules above are fixed before generating any replies in this experiment. We keep the 93 earlier replies separate and unscored. No response from the interrupted run can fill a gap here.

## Fixed procedure

Use the same CPU build of llama-cpp-python 0.3.38 for both readers. Keep the [original framing and loader](../gguf/local_reader.py), [decoder](../constrained/constrained.py) and [grammar](../constrained/reply.gbnf). The grammar limits the JSON structure. It does not choose an ID, decision, value, unit or source. Use one user message, a new context for each attempt, no tools or extra instructions, two threads, 4096 context tokens, greedy decoding, seed 1701 and at most 256 output tokens.

Inspect both readers before inference. Run one request for **small**, then one for **large**. Save each journal before continuing. Finish small, then large, in the fixed shuffled order. Never retry a pending or failed attempt. Never correct the output or extract fragments. If interrupted, resume only from an unambiguous checkpoint. Keep the first replies and settings. Score the paired study once both journals are complete. Preserve invalid outputs in the denominator. No inference runs when opening the demo.

## Recreate the assignments

Use a clean checkout and Python 3.10 or later. These steps require no weights or network access.

~~~sh
python -BS -m experiments.matched.prepare --out runs/matched
python -BS -m unittest -v experiments.matched.test_plan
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
