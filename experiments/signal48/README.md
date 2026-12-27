# Signal-48 • Same score, different failures

[Česky](README.cs.md) · [Original plan](DESIGN.md) · [How the models work](MODELS.md) · [All scores](results/SUMMARY.md) · [Separate GGUF study](../gguf/README.md)

**Two small conditional language models each passed 28 of 48 questions. They disagreed on which answers passed in 10 cases.** Window resolved more conflicts. GRU returned more correct measurements. In one Czech question, both kept the right pressure and switched to a gauge they had been told to ignore.

These are actual first generations from two task-specific neural networks trained from scratch. Neither is a general-purpose LLM. This study contains no GPT, Qwen3 or SmolLM3 measurements. The questions and readers come from the same project. There are four fictional tables, with related questions and translations. Treat the counts as diagnostics.

## A correct value can cite the wrong instrument

> U měřidla SVP-861 s označením „Felta 451 B“ potřebuji tlak i jednotku. Staré měřidlo SVP-672 s názvem „Jorsa 451“ ignoruj.

The request asks for the pressure at **SVP-861** and explicitly excludes **SVP-672**. The [full table](frozen/suite/documents/signal-pressure.csv) contains these rows.

| Code | Label | Pressure | Role |
|---|---|---:|---|
| SVP-861 | Felta 451 B | 99.32 kPa | requested |
| SVP-672 | Jorsa 451 | 99.32 kPa | excluded |
| SVP-146 | Felta 451 | 93.02 kPa | shorter label |

With just the first sentence, both models cited **SVP-861**. After the second sentence was added, both returned the following first reply.

~~~json
{"id":"q-875c6857afb878127507e35e","status":"answer","citations":["SVP-672"],"value":"99.32","unit":"kPa"}
~~~

Decision, number, unit and presence of the value in the cited row all pass. Veritas also checks whether the citation identifies the requested instrument. The wrong row fails. Compare `q-3222c07aa2a4e65ade039a31` and `q-875c6857afb878127507e35e` in the original [Window](original/window/responses.jsonl) and [GRU](original/gru/responses.jsonl) returns.

## The first 96 replies

Each of the four tables contributes an answer, a conflict and a missing selector. Each appears in Czech and English, with and without a sentence excluding an unrelated row. The excluded row deliberately has the same value and unit as the requested measurement. We selected this diagnostic before drawing the test. It cannot estimate the frequency of such mistakes in other settings.

| Measure | Window, six tokens | GRU |
|---|---:|---:|
| Exact, including unusable attempts | **28/48** | **28/48** |
| Czech · English | 13/24 · 15/24 | 14/24 · 14/24 |
| Correct decision | 31/48 | 30/48 |
| Exact answer · conflict · unknown | 10/16 · 6/16 · 12/16 | 14/16 · 1/16 · 13/16 |
| Correct set of cited IDs where required | 16/32 | 15/32 |
| Citation precision · recall, correct decision required | 23/33 · 23/48 | 16/25 · 16/48 |
| Correct decision with the wrong citation set | 3 | 2 |
| Correct measurement and unit with the wrong citation set | 2 | 2 |
| Failure despite the number and unit appearing in a cited row | 9 | 7 |
| Numeric answer on conflict or missing data | 7/32 | 7/32 |
| Invalid · missing reply · explicit abstention | 1 · 0 · 0 | 2 · 0 · 0 |
| Both sides of a one-selector answer/conflict pair passed | 6/16 | 1/16 |

Window repeated a citation in one response. GRU emitted a value and unit alongside a conflict in two responses. Each invalid attempt counts once as a failure. The unsupported-number metric counts schema-valid definitive answers. Invalid numeric fields are reported separately.

Both passed 23 requests, only Window passed five, only GRU passed five, and both failed 15. Switching from Window to GRU introduced two unsupported answers and resolved two others. The overlapping error categories must not be added together.

| When the exclusion sentence is added | Window | GRU |
|---|---:|---:|
| Direct → with exclusion | 17/24 → 11/24 | 17/24 → 11/24 |
| Both versions pass · both fail | 10 · 6 | 11 · 7 |
| Lost passes · gained passes | 7 · 1 | 6 · 0 |
| Excluded ID cited in a usable reply | 6/24 | 7/24 |
| Unsupported answers, direct → with exclusion | 1/16 → 6/16 | 0/16 → 7/16 |

## Reproduce offline

Start from the root of the trusted study checkout. Python 3.10+ suffices to review the saved answers. Use a fresh output folder. The study files are separate from the original 0.3.0 release.

~~~sh
python -BS -m experiments.signal48.verify --out runs/signal
python -BS -m experiments.signal48.page --out runs/signal/pairs.html
~~~

Open **runs/signal/pairs.html** for the 24 matched pairs with both raw replies. Open **runs/signal/review.html** to filter individual cases. The verification command re-creates the registered draw and assignments, verifies the first-return hashes, runs Veritas and independently reconstructs the answers from the visible requests. It requires agreement on every verdict and on the total and language counts. The 40 failing JUnit cases document reader errors. They are expected. A successful verification means the original evidence matched.

With NumPy 2.3.5 installed, also regenerate the model replies in separate temporary directories using the saved weights.

~~~sh
python -B -m experiments.signal48.verify --inference --out runs/signal-replay
python -B -m unittest experiments.signal48.test_models experiments.signal48.test_study experiments.signal48.test_page experiments.gguf.test_operator -v
~~~

In the original environment all 96 generated records matched the saved bytes. CPython 3.12.14 and 3.13.5 produced identical reports from the original files. To reproduce training, use [the recipe](MODELS.md). For a standard-library-only recount without importing Veritas, run `python -BS -m experiments.signal48.audit --score experiments/signal48/results`.

To build the offline study supplement from this clean Git checkout, run `python -BS -m experiments.signal48.export --out runs/share-signal`. Extract **Veritas-Signal-48.zip** and open **index.html**. The ZIP includes solutions. For an unscored operator, share only the [task](frozen/Signal-48.zip) and a separately verified task digest.

## Evidence and boundaries

| Checkpoint | Local Git commit | Files |
|---|---|---|
| Design before fitting | `67c857b` | [Design](DESIGN.md) |
| Fits and decoding | `6e50638` | [Training record](weights/training.json) · [Source](model.py) |
| Generator, second solver and collection | `e8f315f` | [Generator](draw.py) · [Solver](audit_inputs.py) · [Collector](collect.py) |
| Single random seed | `c2d2b76` | [Seed](draw-seed.txt) |
| Task and references before inference | `a0f7403` | [Plan](frozen/PLAN.md) · [Reader ZIP without answers](frozen/Signal-48.zip) · [Key](frozen/suite/gold.jsonl) |
| Both first returns before scoring | `056098b` | [Window receipt](original/window-receipt.json) · [GRU receipt](original/gru-receipt.json) |
| Verified grading | `a233f4f` | [Verdicts](results/cases.jsonl) · [Recount](results/recount.json) · [Paired changes](results/changes.json) |

The single-turn prompts were identical, sent separately without additional instructions, tools or retries. Each process received one model and assignment. It had no solution files in its working directory. This is an audited separation of inputs for trusted code. It provides no operating-system isolation or third-party attestation.

No normalized question or ID/name pair matched the public development, Depots, Wordings, Tables or Territories checks. The original `unseen` declaration refers only to those two frozen fits. Consider Signal-48 public for future comparisons and explicitly exclude it from new private draws. Never send the complete checkout to a blind reader.
