# Anchor-72

[Results](RESULTS.md) · [Výsledky](RESULTS.cs.md) · [Interactive replay](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) · [Přehrát česky](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=cs#cs)

[Registered protocol · Plán studie](PROTOCOL.md) · [Reader inputs](requests.jsonl) · [Separate evaluation key](reference.jsonl)

Can repeating the actual question ID and the evidence rules help the same local model on a new table?

Pomůže místnímu modelu na nové tabulce zopakování přesného ID otázky a pravidel pro citace?

## Recheck without a model

[Registration commit](https://github.com/tomasek98765-sys/veritas-table-bench/tree/b1204b5b82746eff5db5a57304be45f1506d0344/experiments/anchor) · [GitHub run](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52428367252) · [Operator chronology](original/observed.json) · [First replies](original/) · [All verdicts](verdicts.jsonl)

The SHA-256 of `plan.json` is `03f6a37c9a616b66f00e633f90dbd109c52cf95b9dd84debe148bff6f5af4169`. Source and operator file hashes were frozen before any generation. The five weight files were checked locally. A public GitHub run identifies the registration commit. The verification marker and file times are operator observations. These records and the raw journals permit consistency checks, with no external attestation of the local hardware, model identity or clock.

Use Python 3.10+ in the source root or **developer/** from the full ZIP. Pick an unused output folder. The checks use the standard library and require no network, weights or API key.

~~~sh
python -BS -m experiments.anchor.retrospective
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m experiments.anchor.tables
~~~

1. `retrospective` rechecks the ID observation in Relay-48, the earlier study that motivated this experiment. Those replies have no effect on Anchor scores.
2. `verify` rebuilds the exact matched inputs, checks the order, inspection records and journals, replays all first replies, checks the selectors independently against the rows and compares the resulting bytes with the archive. **results.json** contains the totals, criteria and session digests. Each line in **verdicts.jsonl** links one matched pair to both original journal lines. A journal has a start and an end line per attempt. Attempts and lines start at 1.
3. `tables` regenerates the two human-readable reports in memory and checks them byte for byte. The replay shows the same replies in 30 small tests.

In **runs/anchor/MODEL/TABLE/LANGUAGE/** open **test.json** in the [guide](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en). Use **blank.json** for a fresh attempt. Folder letters A–E identify weight files in [the plan](plan.json). Within each folder, files A and B identify the two instructions. The browser uses a shared outer question ID for each pair. The transcript’s individual routing tickets are recovered through the request digests. Model input and first-reply text remain untouched. Import the original **captures/** with [these commands](../../docs/ci.md#anchor-72). The reimport starts with empty names and retains the same verdicts.

### Optional cross-check with the original 1.5.0 wheel

From a trusted checkout, download the [archived wheel](https://github.com/tomasek98765-sys/veritas-table-bench/releases/download/v1.5.0/veritas_table_bench-1.5.0-py3-none-any.whl) to the parent folder. Check the digest against the [1.5.0 manifest](https://github.com/tomasek98765-sys/veritas-table-bench/releases/download/v1.5.0/SHA256SUMS).

~~~sh
python -IBS experiments/anchor/legacy.py ../veritas_table_bench-1.5.0-py3-none-any.whl
~~~

The script checks the exact wheel SHA-256 before importing a temporary copy in an isolated Python process. It leaves the installed version alone. It uses 1.5.0 to reconstruct both arms from the original base prompts and the registered notes. It checks all 144 prompts and reference answers plus the pass flag, rejection reason and error list for all 720 replies. Add `--inputs-only` to compare just the prompts and key. For inspection and timing checks use the full verifier above.

## Kontrola bez modelu

Z kořene zdrojových souborů nebo ze složky **developer/** spusť tři příkazy z části [Recheck without a model](#recheck-without-a-model). Stačí Python 3.10 nebo novější. První příkaz přepočítá zjištění ze starší studie Relay-48, které vedlo k novému pokusu. Druhý porovná zadání s předem zveřejněným plánem, zkontroluje pořadí všech pokusů a přepočítá první odpovědi. Třetí ověří obě jazykové verze výsledků. Záznamy neprokazují samy o sobě identitu modelu ani přesnost času.

Ve složce **runs/anchor/A/ferries/cs/** otevři v [průvodci](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) vyplněný **test.json** nebo prázdný **blank.json**. Písmeno složky označuje model, písmena souborů A a B variantu pokynu. V [návodu pro CI](../../docs/ci.cs.md#anchor-72) najdeš celý postup pro import jednotlivých záznamů. [Vlastní měření](../../docs/prompt-trials.cs.md) má mít samostatný výstup.

Pro druhou kontrolu si můžeš stáhnout [původní balíček pro Python](https://github.com/tomasek98765-sys/veritas-table-bench/releases/download/v1.5.0/veritas_table_bench-1.5.0-py3-none-any.whl) do nadřazené složky a použít příkaz `python -IBS experiments/anchor/legacy.py` s cestou k balíčku podle příkladu výše. Před spuštěním ověř jeho otisk. Skript ho ještě jednou zkontroluje a bez instalace použije hodnoticí jádro 1.5.0. Ověří 144 zadání a klíčů a porovná hodnocení všech 720 odpovědí.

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
