# Anchor-72

[Registered protocol · Plán studie](PROTOCOL.md) · [Reader inputs](requests.jsonl) · [Separate evaluation key](reference.jsonl)

Can repeating the actual question ID and the evidence rules help the same local model on a new table?

Pomůže místnímu modelu na nové tabulce zopakování přesného ID otázky a pravidel pro citace?

## Recreate the isolated reader folders

Run from the root of this revision with Python 3.10 or later.

~~~sh
python -BS -m experiments.anchor.register --out runs/anchor-readers
~~~

Compare the displayed digest with the trusted registration. Use each operator folder separately. For a replication, identify the new run explicitly and retain its own outputs. The original runtime identity is specific to the included hashes and platform. See [the CPU setup](../relay/README.md) for the corresponding model files. The operator requires local verified weights, llama-cpp-python 0.3.38 and the matching runtime digest. Never pass the evaluator folder to a reader.

In each folder, use its model letter and the absolute path to the matching GGUF file. Replace PLAN with the verified SHA-256 and WEIGHTS with the local path. Follow the [collection order](PROTOCOL.md#design) across the five model folders.

~~~sh
python -IB collect.py A --plan PLAN --weights WEIGHTS --inspect
python -IB collect.py A --plan PLAN --weights WEIGHTS --first
python -IB collect.py A --plan PLAN --weights WEIGHTS --resume
~~~

Each reader receives 144 independent prompts. Preserve each inspection and journal. The raw first response, including a failure, belongs to its original attempt.
