# Twin rows · study design

[Collection status and limits](STATUS.md) · [Stav sběru](STATUS.md#stav-sběru)

Can a model distinguish two sensor IDs when a spreadsheet could turn both into the same number? The [invented readings](suite/documents/sensors.csv) deliberately give `071` and `71` the same value and unit. Only one row belongs to Lunet A. This test is about evidence, including when a number would look plausible.

## Frozen before inference

[Machine-readable plan](planned/plan.json) · [Settings](planned/PLAN.md) · [Reader pins](planned/pins.json) · [Questions](suite/questions.jsonl) · [Reference key](suite/gold.jsonl)

- Six sensors form three equal-value pairs. String IDs differ by a leading zero. The measurements cover a negative number, zero and a positive number with three different units.
- Each sensor anchors a lookup, a conflicting name from its twin and a missing selector. Missing IDs include one extra zero. Missing names resemble a valid one. Use the same 18 selectors in Czech and English.
- Use the listed order and a second order that swaps each adjacent pair. The text, IDs of the sensors, readings, units and required evidence stay fixed. The opaque **request** ID and digest change with the row order by design. This comparison therefore cannot isolate a causal effect of position alone.
- The 72 prompts form **36 paired comparisons** of order, with only 18 underlying selectors. The second order is a mechanical rearrangement, not another 36 independent problems. All counts are descriptive.
- These synthetic rows and questions were created for this experiment. Screen the normalized questions and row or query identities against the built-in development suites and Signal-48. The new material becomes public at registration. Prior training exposure is unknown. This is a public probe with openly inspectable answers, unsuitable for claims of a hidden holdout.

## Collection order

All four local configurations use the same CPU wrapper, Q8_0 format, ChatML roles and JSON grammar. The grammar fixes the container and allowed statuses. It does not choose an ID, decision, value, unit or citation. No system prompt, tools, excerpts from a key or correction turn are supplied. Different tokenizers, model families, training and language support limit comparisons. This is a constrained-output exercise, not a measure of a chat service's default settings.

1. [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf) · `compact`
2. [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) · `standard`
3. [SmolLM2 135M Instruct](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/blob/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q8_0.gguf) · `tiny` · third-party conversion
4. [SmolLM2 360M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/blob/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f/smollm2-360m-instruct-q8_0.gguf) · `smol`

Pin the exact file bytes listed in the plan. Inspect each tokenizer and grammar before collection. Publish and verify the plan before any completion. Issue the first request to each reader in the order above. Preserve the journals and verify their counts without scoring. Then finish one reader at a time in the same order. Open a new context for every request. Readers run separately with identical prompt archives and no reference files in their folders. This separation is a workflow safeguard, not a security boundary or an independent witness.

Use one attempt per request. Include malformed replies and known missing outputs as failures. Preserve any interrupted attempt with unknown outcome as pending, without a retry or a guessed failure. Exclude an incomplete run from scoring and identify it. Keep this study separate from the [interrupted Signal-48 run](../size_pair/README.md).

## Outcomes

The primary result is exact passes out of **72** per complete reader. For an answer the number, unit and cited ID must all match. A conflict requires exactly both row IDs. An unknown requires empty citations. Use the frozen scoring and parser rules for all requests, including malformed ones. The study engine uses the first reader as the baseline.

Report each decision out of 24, each language out of 36 and invalid attempts out of 72. Within each family compare the two recorded configurations on the same items. Count order pairs that pass both, only the listed order, only the swapped order or neither. Also count correct numbers and units with wrong or missing citations on the 24 lookups, and numeric answers on the 48 conflicts or missing selectors. Separately count failures that a weak check for a matching value and unit in any cited row would miss. These diagnostics can overlap. Do not select the best order, discard the first request or infer a general model ranking.

## Rebuild

From a clean source checkout, use an empty output path.

~~~sh
python -BS -m experiments.twins.prepare --out runs/twins
python -BS -m unittest -v experiments.twins.test_plan
~~~

Compare the generated pins with the committed ones before use. The operator folders have one assignment each. The model weights are separate. In a reader folder with `llama-cpp-python==0.3.38` on CPU, use the matching key, verified local GGUF and independent assignment digest. First run `python -IB reader.py compact --sha256 DIGEST --check`. Then use `--inspect --weights FILE` in place of `--check`. For a new, separately identified collection pass `--weights FILE --runtime-sha256 RUNTIME --first` and later `--weights FILE --runtime-sha256 RUNTIME --resume` in the order above. The original code and hardware identity matter. Regeneration across hardware is not guaranteed to be bit-identical.
