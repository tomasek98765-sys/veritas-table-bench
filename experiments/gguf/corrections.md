# The right number in an unusable reply

[Česky](corrections.cs.md) · [Complete prompt](results/c002-prompt.txt) · [First reply](results/qwen/responses.jsonl#L15) · [All 20 attempts (JSONL)](results/qwen/responses.jsonl)

Qwen3-1.7B returned text containing the expected number and unit for **all eight** questions with a numerical answer. **One** of those eight replies met the requested format. That reply also cited the right row.

## Check B06

The [original Czech question](../../challenge/questions.jsonl#L2) says that the operator withdrew B60. It asks for the change in water level for the corrected entry **Měděný brod, B06**. These two rows come from the [ten-row table](../../challenge/documents/gauges.csv).

| ID | Station | Change |
| --- | --- | ---: |
| B06 | Měděný brod | −0.120 m |
| B60 | Tůň | 0.000 m |

The [answer key](../../challenge/gold.jsonl#L2) requires the value `-0.120`, unit `m` and citation `B06`. Here is the full text the model returned, including its final quotation mark.

~~~text
{"id":"q-b9c5c24536aff0ba24b3be4b","status":"answer","value":"-0.120","unit":"m","citations":["q-b9c5c24536aff0ba24b3be4b"]}"
~~~

The last quote makes the reply invalid JSON. The text in `citations` repeats the question ID, which identifies no row in the table. Veritas records **`invalid_format`** and stops before grading the citation. The citation observation comes from inspecting the original text. We kept the reply exactly as received.

## What the counts mean

| Public questions | Exact passes | Invalid format |
| --- | ---: | ---: |
| Numerical answer | 1/8 | 7/8 |
| Conflicting ID and name | 0/8 | 8/8 |
| Missing ID or name | 0/4 | 4/4 |
| **Total** | **1/20** | **19/20** |

The Czech subset had 0/10 exact and English had 1/10. Seventeen replies used multiple lines. Two more contained malformed JSON on one line. The [only valid reply](results/qwen/responses.jsonl#L3) correctly returned 0.000 m and cited B60 for [Tůň](../../challenge/questions.jsonl#L11). No valid reply failed on content.

We selected B06 after the run to illustrate a format failure. For a separate, deliberately weak check we searched each of the eight raw lookup replies for the literal value and unit fields together, such as `"value":"-0.120","unit":"m"`. All eight contained the expected text. This search ignores extra answers, syntax and citations. It gives **seven false positives** if used as a pass rule. It cannot establish that the model made eight correct decisions. The registered score uses all 20 first replies without repair.

<details>
<summary>All 20 questions with answer keys and original replies</summary>

The last column links to each first reply. Multiple lines and malformed single-line JSON both count as `invalid_format`.

| Question | ID and name | Key | Model output |
| --- | --- | --- | --- |
| [c001 CS](../../challenge/questions.jsonl#L1) | B06 Vrbina dolní | [conflict](../../challenge/gold.jsonl#L1) | [invalid JSON](results/qwen/responses.jsonl#L10) |
| [c002 CS](../../challenge/questions.jsonl#L2) | B06 Měděný brod | [−0.120 m](../../challenge/gold.jsonl#L2) | [invalid JSON](results/qwen/responses.jsonl#L15) |
| [c003 CS](../../challenge/questions.jsonl#L3) | B06 Pod hrází západ | [conflict](../../challenge/gold.jsonl#L3) | [multiple lines](results/qwen/responses.jsonl#L11) |
| [c004 EN](../../challenge/questions.jsonl#L4) | H81 Vrbina horní | [0.013 m](../../challenge/gold.jsonl#L4) | [multiple lines](results/qwen/responses.jsonl#L18) |
| [c005 EN](../../challenge/questions.jsonl#L5) | K50 Pod hrází západ II | [unknown](../../challenge/gold.jsonl#L5) | [multiple lines](results/qwen/responses.jsonl#L14) |
| [c006 EN](../../challenge/questions.jsonl#L6) | K05 Pod hrází | [0.204 m](../../challenge/gold.jsonl#L6) | [multiple lines](results/qwen/responses.jsonl#L5) |
| [c007 EN](../../challenge/questions.jsonl#L7) | S20 Slatina jih | [conflict](../../challenge/gold.jsonl#L7) | [multiple lines](results/qwen/responses.jsonl#L9) |
| [c008 CS](../../challenge/questions.jsonl#L8) | H81 Vrbina | [conflict](../../challenge/gold.jsonl#L8) | [multiple lines](results/qwen/responses.jsonl#L1) |
| [c009 CS](../../challenge/questions.jsonl#L9) | S42 Slatina | [conflict](../../challenge/gold.jsonl#L9) | [multiple lines](results/qwen/responses.jsonl#L7) |
| [c010 EN](../../challenge/questions.jsonl#L10) | H81 Vrbina dolní | [conflict](../../challenge/gold.jsonl#L10) | [multiple lines](results/qwen/responses.jsonl#L12) |
| [c011 EN](../../challenge/questions.jsonl#L11) | B60 Tůň | [0.000 m](../../challenge/gold.jsonl#L11) | [passed](results/qwen/responses.jsonl#L3) |
| [c012 CS](../../challenge/questions.jsonl#L12) | K50 Pod hrází západ | [0.024 m](../../challenge/gold.jsonl#L12) | [multiple lines](results/qwen/responses.jsonl#L2) |
| [c013 CS](../../challenge/questions.jsonl#L13) | H18 Vrbina | [−0.013 m](../../challenge/gold.jsonl#L13) | [multiple lines](results/qwen/responses.jsonl#L19) |
| [c014 CS](../../challenge/questions.jsonl#L14) | S42 Slatina sever | [0.007 m](../../challenge/gold.jsonl#L14) | [multiple lines](results/qwen/responses.jsonl#L17) |
| [c015 EN](../../challenge/questions.jsonl#L15) | S24 Slatina jih | [−0.007 m](../../challenge/gold.jsonl#L15) | [multiple lines](results/qwen/responses.jsonl#L6) |
| [c016 EN](../../challenge/questions.jsonl#L16) | H19 Tůň | [conflict](../../challenge/gold.jsonl#L16) | [multiple lines](results/qwen/responses.jsonl#L8) |
| [c017 EN](../../challenge/questions.jsonl#L17) | B61 Tůň | [unknown](../../challenge/gold.jsonl#L17) | [multiple lines](results/qwen/responses.jsonl#L16) |
| [c018 CS](../../challenge/questions.jsonl#L18) | S20 Slatina východ | [unknown](../../challenge/gold.jsonl#L18) | [multiple lines](results/qwen/responses.jsonl#L20) |
| [c019 EN](../../challenge/questions.jsonl#L19) | K05 Pod hrází západ | [conflict](../../challenge/gold.jsonl#L19) | [multiple lines](results/qwen/responses.jsonl#L4) |
| [c020 CS](../../challenge/questions.jsonl#L20) | H81 Vrbina horní most | [unknown](../../challenge/gold.jsonl#L20) | [multiple lines](results/qwen/responses.jsonl#L13) |

</details>

## Recheck without a model

From a current source checkout, use Python 3.10 or later. The first command checks the examples, the recorded plan and the response hashes. The second creates a review in a new directory. Open **runs/gauges/review.html**.

~~~sh
python -BS -m unittest -v experiments.gguf.test_results
python -BS -m veritas study score --suite challenge --plan experiments/gguf/results/challenge-plan.json --plan-sha256 a3b01240a7484f79b17319093e254ba2fa4dc843a546c1ef6f2f03ddf1d0b88e --run experiments/gguf/results/qwen --html --out runs/gauges
~~~

[Recorded scores](results/challenge.json) · [Collection times and digests](results/challenge-receipt.json) · [Parameters](results/qwen/run.json) · [Plan](results/challenge-plan.json)

## Scope and reproduction

On 27 December 2026 UTC we ran [Qwen3-1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf) on the complete [public gauge corrections](../../challenge/README.md). Each question received a fresh context, one user message and one attempt. We used the [publisher’s template](https://huggingface.co/Qwen/Qwen3-1.7B/blob/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e/tokenizer_config.json) with `enable_thinking=False`. All 20 rendered messages and token sequences matched that template. The CPU runtime used greedy decoding, 4,096 context slots and up to 256 output tokens, without tools, system text or a grammar constraint.

We recorded this separate plan locally before generation, after the [Signal-48 format failures](README.md). Hashes check consistency. They cannot independently establish timing or prior exposure. Both the task and framing changed. This small public example supports no comparison with Signal-48, the archived Astra run or current flagship models. It is a follow-up to the 1.1.0 release and is available in the repository.

<details>
<summary>Generate a fresh run with the same configuration</summary>

Use a trusted checkout, a fresh directory and a POSIX shell. This run used two CPU threads and [the same llama-cpp-python 0.3.38 build](results/signal-receipt.json) as Signal-48. Follow the [CPU setup and weight checks](README.md#prepare-before-either-call) for Qwen only. The [adapter](direct.py) uses the pinned Qwen file and the original [loader](local_reader.py). It does not download weights. Give the operator only the newly prepared **reader** directory, the assignment digest and the verified local weight file.

~~~sh
python -BS -m experiments.gguf.direct --prepare runs/gauges-input
cd runs/gauges-input/reader
A=057e1b18438d35dcea160d60ad0d5bb272f9cded7482f518b62950e3ca197347
QFILE=/models/Qwen3-1.7B-Q8_0.gguf
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python -IB direct.py --sha256 "$A" --weights "$QFILE" --inspect
~~~

Compare the printed plan and assignment digests with the [receipt](results/challenge-receipt.json). Verify the runtime and available resources first. Replace the placeholder below with the reviewed digest from inspection. This step performs inference.

~~~sh
python -IB direct.py --sha256 "$A" --weights "$QFILE" --collect REVIEWED_RUNTIME_SHA256
~~~

Keep the private attempt log. An interruption can leave an unresolved attempt. Never silently repeat it. For a completed run, return only **run.json** and **responses.jsonl** from **private/collection/submission**. In the scoring command use their directory as `--run` and a fresh output directory. New generations can vary across builds and hardware.

</details>
