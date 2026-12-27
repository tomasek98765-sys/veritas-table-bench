# Signal-48 with a fixed JSON grammar

[Česky](README.cs.md) · [Inspect all 48 questions and both first replies](results/CASES.md)

## Recorded results · 2026-12-27

**Both models returned the correct pressure of 99.32 kPa. Neither cited the requested meter.** In [Czech question s09](../signal48/frozen/suite/questions.jsonl#L9), the request names SVP-861 and explicitly excludes SVP-672. [Both rows](../signal48/frozen/suite/documents/signal-pressure.csv) show the same pressure. [Qwen3 cited the excluded meter](original/qwen/responses.jsonl#L25). [SmolLM3 gave no citations](original/smol/responses.jsonl#L25). A value-and-unit check would accept both replies. The [reference](../signal48/frozen/suite/gold.jsonl#L9) requires SVP-861.

We selected this illustration after scoring. The table includes all first attempts, including the failures.

| Measure | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Fully correct | 13/48 | 2/48 |
| Czech | 5/24 | 2/24 |
| English | 8/24 | 0/24 |
| Correct decision and exact citations | 13/32 | 2/32 |
| Unsupported number | 32/32 | 16/32 |
| Invalid replies | 0/48 | 24/48 |

Qwen3 returned the correct value and unit on all 16 lookups. Its row set failed on three of them. Neither configuration passed any of the 16 conflicts or 16 missing entries. SmolLM3 returned `"status":"answer"` with `"value":null` in 24 replies, including 16 of those 32 cases. The lower unsupported-number count therefore gives no evidence of a better ability to withhold an answer.

Each full pass requires the correct decision, exact citations and, where applicable, the value and unit. We count invalid attempts as failures. For the 32 cases requiring citations, we also check the decision and cited rows without scoring the number. For the 32 conflicts or missing entries we count valid responses that still give a number. The two subsets overlap on conflicts. Invalid formatting can conceal an unsupported number.

[Qwen3 replies](original/qwen/responses.jsonl) · [SmolLM3 replies](original/smol/responses.jsonl) · [Collection record](original/collection.json) · [Full results](results/study.json)

## Check the results offline

Run these commands from the repository root with Python 3.10 or later. No weights or third-party packages are needed.

~~~sh
python -BS -m experiments.constrained.verify
python -BS -m unittest -v experiments.constrained.test_plan experiments.constrained.test_results
~~~

The [plan commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/820df32f8afb2902f3fb4cd0bef237e74eec95b8) predates the first logged generation. The verifier checks the frozen packet, assignment digests, response journals and counts. A separate recount checks the exact answers after parsing and follows each link back to its original reply. The time log comes from the same operator. Hashes establish file identity and consistency, without independently proving the origin or timing of a reply. The `0.3.0` identifier in the files denotes the frozen study format.

## Original protocol

[Study plan](planned/PLAN.md) · [Reader settings](planned/plan.json) · [Assignment digests](planned/pins.json) · [Grammar](reply.gbnf) · [Earlier unconstrained run](../gguf/README.md)

## Question and limits

Both models in the earlier trial produced multiline text on all 48 requests. If the decoder limits the output shape, how often does each configuration return the correct decision, value, unit and exact set of source rows?

This follow-up reuses the [public Signal-48 packet](../signal48/frozen/Signal-48.zip) with all 24 Czech and 24 English requests. We know the previous results. The four fictional tables, two wordings per query and two languages make the observations dependent. The data are public, so prior exposure cannot be ruled out. The same project prepared the questions and evaluated the answers.

We compare two specific CPU configurations, Qwen3-1.7B Q8_0 and SmolLM3-3B Q4_K_M. Their sizes, training, quantization and language coverage differ. Use this small diagnostic to examine individual failures. It cannot rank model families or estimate performance in an unrelated application.

## Fixed before collection

- Preserve the exact request bytes, ChatML framing, CPU loader, seed 1701, greedy sampling, 4096-token context and 256-token output budget of the earlier protocol. Both operators run the same pinned build of llama-cpp-python 0.3.38 with two threads and a fresh model context per question.
- Apply the same static GBNF to both decoders. It fixes field names, order, a single-line JSON structure, the four allowed status labels and basic types. The model generates the request ID, status, value, unit and citations. The grammar contains no question IDs, table cells or answer key. A reply can still fail schema checks or run out of tokens.
- Count every first attempt. No retries, edits, extraction of fragments, automatic correction or selection of the best reply. Keep the two operators separate and complete both runs before comparing scores. If interrupted with an unresolved attempt, stop and retain the evidence.
- The primary measure is exact passes out of 48 for each configuration, with invalid outputs included in the denominator. Report invalid outputs, exact passes by language, correct decisions with exact citations where required and unsupported numbers on conflicts or missing entries. Keep the earlier unconstrained run separate.
- Keep the original reply files and recorded settings with the report. The SHA-256 digests let others check file identity. They cannot establish authorship, independence or timing on their own.

## Reproduce the setup

From a clean source checkout, run these steps with Python 3.10 or later. They need no models or network access.

~~~sh
python -BS -m experiments.constrained.prepare --out runs/paired
python -BS -m unittest -v experiments.constrained.test_plan
~~~

Compare the generated files with [the pinned plan](planned/). Give each operator only its own folder and the corresponding assignment digest, checked separately. Both operators receive the same request archive. Neither operator needs the reference answers. Use trusted code in separate working directories. A directory by itself cannot sandbox an untrusted program.

For a new local generation, use the [specified public model files](../gguf/README.md#question-and-scope) and the pinned CPU runtime. The collector does not install dependencies or download weights. From each issued folder set `MODEL` to `qwen` or `smol`, `WEIGHTS` to the corresponding absolute local path, and `PIN` to that operator's published assignment digest.

~~~sh
python -IB constrained.py "$MODEL" --sha256 "$PIN" --check
python -IB constrained.py "$MODEL" --sha256 "$PIN" --weights "$WEIGHTS" --inspect
~~~

Verify both inspections before generating anything. Set `RUNTIME` to the matching runtime SHA-256 printed on both sides. Run the first command once per operator. Once each side has saved one attempt, use the second command to complete the remaining requests. Preserve every log.

~~~sh
python -IB constrained.py "$MODEL" --sha256 "$PIN" --weights "$WEIGHTS" --runtime-sha256 "$RUNTIME" --first
python -IB constrained.py "$MODEL" --sha256 "$PIN" --weights "$WEIGHTS" --runtime-sha256 "$RUNTIME" --resume
~~~

The two files in each completed `private/collection/submission/` are the original responses and their manifest. Review them before sharing. Leave private operator directories outside the repository. Different CPU builds can lead to different tokens even with the same decoding settings.
