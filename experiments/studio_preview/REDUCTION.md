# Planned test of the Aloe failure

The observed failure in `original/table.json` motivates this development experiment. Its initial
task and model behavior are known. This is a reproduction test, not a held-out evaluation.

The preselected signature requires an excluded P1 citation, the expected answer decision, a correct
value, a correct unit and an incorrect citation check. Keep the lookup question, the complete
set of selected IDs and all alternative proofs unchanged. Verify that invariant using the independent
SQL and Decimal implementation. Keep explicit exclusions and allow-list entries fixed. Only remove
one unprotected data row at a time in input order. Start each candidate with a fresh context.
Repeat the original task before attempting any deletions. Stop if that initial series misses the
threshold. Retry no individual call and keep every raw response, including interruptions or invalid
JSON. Use three attempts per candidate, seeds 19, 20 and 21. Require at least two matching failures
to retain a candidate and cap the search at 12 runs. All other parameters come from the original
session. Greedy decoding makes these repetitions a consistency check. They are not independent
evidence of an underlying population frequency.

```sh
python -m veritas.studio shrink experiments/studio_preview/original/table-case.json experiments/studio_preview/original/table.json --engine llama-cpp --weights qwen2.5-0.5b-instruct-q8_0.gguf --sha256 ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e --limit 12 --repeats 3 --min-hits 2 --out reduction
python -BS -m veritas.studio verify-reduction reduction
```

Report each numerator and denominator, the initial and retained row counts, whether the budget
bound was reached and any missing evidence. The result is a local, single-row deletion search.
It is not a proof of global minimality. The unmodified original files remain available.
