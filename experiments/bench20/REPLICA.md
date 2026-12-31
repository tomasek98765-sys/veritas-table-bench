# Repeat the development pilot with Studio 2.0

[Český postup](#nové-spuštění-ve-studiu-20) · [Original results](README.md) · [Protocol](PROTOCOL.md) · [Source and licence](CREDIT.txt)

The original 90 first attempts used Studio 2.0.0a1. To **check those existing results** with no model, run
`python -BS -m experiments.bench20.results` from the repository root or the full ZIP's `developer`
directory. To **generate new answers** use the steps below. Keep the two sets of results separate.
A new run on these 30 known development tasks tests compatibility with the earlier experiment.
It adds zero new questions to the collection. There is no independent validation or additional
information about a model's general performance in seeing the same answers again.

## Before collection

Use a separate local working directory for evidence, with space for two model files and their runtime.
Use Python 3.12 and an environment with an existing CPU installation of `llama-cpp-python==0.3.38`.
The production adapter needs local ChatML weights. Obtain the two exact [GGUF files](../matched/README.md)
from their publishers subject to their terms, retaining filenames. Their SHA-256 digests are in
[collect.py](collect.py) and [the original plan](pilot-plan.json). No script downloads weights, calls
an API, writes to an external service or selects another model. Budget enough CPU time for 90 trials.
For each trial the controller sees the plan, while the model gets only the pinned messages and
any simulator replies during its own session. No reference answer, previous reply or score is sent.

Use the included source tree. Alternatively, to exercise a matching installed wheel, copy only
`experiments/__init__.py` and `experiments/bench20/` into an otherwise empty operator directory,
preserving their relative paths. Run the following commands there with the wheel installed in that
interpreter. Confirm which copy is in use with `python -B -c "import veritas; print(veritas.__file__)"`.
Use the same interpreter for every step. `-S` disables installed packages, so omit it in wheel mode.

~~~sh
python -B -m experiments.bench20.replica prepare ../compat-run
python -B -m experiments.bench20.replica collect ../compat-run --arm small --weights /path/to/gguf
python -B -m experiments.bench20.replica collect ../compat-run --arm large --weights /path/to/gguf
python -B -m experiments.bench20.replica collect ../compat-run --arm reminder --weights /path/to/gguf
python -B -m experiments.bench20.replica verify ../compat-run
~~~

Stop at any error. `prepare` works offline without model libraries. It checks all 30 cases against
the catalog, recomputes the original keys, replays all 90 historical records and fixes a separate
plan with the current Studio version, execution source digests, controls and initial prompt hashes.
Save its printed content SHA-256 outside the journal. Keep the exact source snapshot for replay.
The adapter verifies each model's weight digest before loading it. Only one model is loaded at a time.
The 0.5B and 1.5B standard configurations receive the same input. The final group is the smaller
model with one fixed reminder. All settings and the assignment order follow the original protocol.

Each dispatch and reply is saved before moving on. An arm can continue past a fully verified prefix
using the same command in the same environment. Never delete an unfinished attempt to retry it.
Keep interrupted evidence and disclose the actual coverage. A new complete experiment requires
a new folder. Extra, altered or missing attempts, inputs, summaries and changes in the pinned
source files stop verification. Neither a plausible journal nor a checksum authenticates the
operator, model provider, hardware or time of generation.

## Reading the verification report

`verify` is offline. It recomputes the results for each arm using the original definitions, including
the denominator of 30 per arm regardless of incomplete replies. A report requires 90 intact attempts.
The status of each first attempt, including malformed output and tool failures, is preserved.
`identical_replies` counts trials with exactly the same ordered list of raw response strings across
**all** turns, including whitespace and nulls. `identical_results` counts identical detailed results.
`changed` lists case IDs with a difference in any request hash, reply, termination code, tool receipt,
observed ledger state or result. Duration, token accounting and timestamps remain in the journal and
are excluded from those comparisons. Inspect differences before drawing conclusions. A successful
command means that the evidence verifies. It does not require identical text or passing models.
Temperature zero alone does not ensure identical output across runtimes and CPUs.

## Nové spuštění ve Studiu 2.0

K ověření dříve uložených odpovědí stačí `python -BS -m experiments.bench20.results`
ze složky `developer` v úplném balíčku nebo z kořene zdrojových souborů. Model nepotřebuješ.

Pro nové odpovědi připrav místní prostředí s Pythonem 3.12, `llama-cpp-python==0.3.38`
a [dvěma soubory GGUF](../matched/README.md) se stejnými názvy a kontrolními součty.
Spusť pět příkazů výše ve stejném pořadí. Nahraď `/path/to/gguf` cestou ke složce s modely.
Adresář `../compat-run` musí být při prvním spuštění nový. První příkaz ověří původní zadání
a vypíše kontrolní součet nového plánu. Ulož ho zvlášť. Další tři příkazy spouštějí místní
modely postupně. Poslední příkaz přepočítá záznamy bez připojení k síti.

Při chybě zastav a zachovej i nedokončené pokusy. Pokračovat můžeš jen po úplných ověřených
záznamech. První odpověď se nepřepisuje. V každé skupině je stejných 30 známých úloh.
Položka `identical_replies` počítá shodu všech odpovědí včetně mezer a všech kroků agenta.
`identical_results` počítá shodné výsledky včetně podrobné diagnostiky. Rozdíly najdeš
v `changed` podle ID úlohy. Nové měření eviduj odděleně, původní výsledky zůstávají beze změny.
