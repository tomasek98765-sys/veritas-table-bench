# A right number can hide two different citation failures

[Česky](#dva-různé-důvody-proč-154-nestačí) · [Run again with Studio 2.0](REPLICA.md) · [Development set](COLLECTION.md) · [Frozen protocol](PROTOCOL.md) · [Source and licence](CREDIT.txt) · [First responses](../../veritas/studio/web/pilot.json) · [Recomputed counts](results.json)

**Question `cite-04`.** How many women lived in Kyškovice on 1 January 2024? In this task,
the requested row is R1. Only R1 and R3 can be cited. The exact question sent to the models
uses a row filter in an English JSON protocol.

| Row | Date | Column | People | Relevance |
| --- | --- | --- | ---: | --- |
| R1 | 2024 | Women | 154 | Required |
| R2 | 2025 | Women | 154 | Different year, excluded |
| R3 | 2025 | Men | 156 | Permitted but irrelevant |

The 0.5B configuration answered **154 people, R3**. The 1.5B configuration answered
**154 people, R1 and R2**. A value-and-unit check accepts both. The first cites only a different
observation. The second includes the right source and an ineligible one. Verify both observations
in the ČSÚ municipal population reports for [2024](https://csu.gov.cz/docs/107508/3e00574b-cd53-1cad-359c-b74df951754d/1300722403.pdf?version=1.0#page=46)
and [2025](https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0#page=46),
table 3, page 46, code 565091. Veritas added the local IDs and the citation rule.
This illustration was chosen after collection. It counts once in each arm.

In **Benchmark → Citation checks**, [two more synthetic challenges](CITATIONS.md) test
a sum and a date exception. Their nine first replies are tracked separately and leave all
counts below unchanged.

## What was measured

Thirty selected development cases. One attempt per case per configuration. All 90 attempts
were graded. Zero incomplete and zero blocked in each group. Both models belong to the same
Qwen2.5 Instruct family. Each used a pinned Q8_0 GGUF with the settings in
[the plan](pilot-plan.json). Configuration 3 uses the same smaller model with a fixed extra
instruction. Comparisons 1–2 and 1–3 were specified before collection. The second and third
configurations differ in two ways and have no paired contrast here.

| Outcome | 1 · 0.5B | 2 · 1.5B | 3 · 0.5B + reminder |
| --- | ---: | ---: | ---: |
| Exact passes / assigned | 3/30 | 5/30 | 0/30 |
| Descriptive Wilson 95% interval | 3.46–25.62% | 7.34–33.56% | 0–11.35% |
| Failures / assigned | 27/30 | 25/30 | 30/30 |
| Reading | 0/6 | 2/6 | 0/6 |
| Evidence | 3/6 | 0/6 | 0/6 |
| Missing and conflict | 0/6 | 0/6 | 0/6 |
| Calculation and joins | 0/6 | 2/6 | 0/6 |
| Agent tools | 0/6 | 1/6 | 0/6 |
| Correct quantity and unit / numeric | 5/18 | 10/18 | 0/18 |
| Correct quantity and unit with a bad citation / numeric | 2/18 | 6/18 | 0/18 |
| Invalid final protocol reply | 12/30 | 1/30 | 23/30 |
| Output limit reached | 3/30 | 0/30 | 3/30 |

Among quantities with the correct unit and value the bad-citation counts are 2/5 and 6/10.
Configuration 3 had no such quantities, so a conditional rate would be undefined. A protocol
error can occur after an earlier agent violation. For example, an illegal write attempt followed
by malformed output has that attempt as its first issue. First issues sum to failures, terminal
reasons sum to assignments. Keep those denominators separate. See `arms.*.first_issues` and
`arms.*.termination` in [results.json](results.json), inside `content`.

| Paired results | Both pass | Left only | Right only | Neither | Ungraded | Right minus left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 → 2 | 0 | 3 | 5 | 22 | 0 | +2/30 |
| 1 → 3 | 0 | 3 | 0 | 27 | 0 | −3/30 |

In `act-05`, configuration 2 asked for clarification, received P2, marked it paid and cited P2.
This was a valid alternative to a search-first policy. These are isolated fictional actions.
The study records observable messages, actions and state. No private reasoning is inferred.

The domains contain related examples and the two public statistical reports are from a single
series. The intervals show the scale of uncertainty for small counts. Results depend on the exact
model, quantization, grammar, budget, simulator and protocol. The sample supports neither
general model rankings nor a causal claim about reminders. These recordings are now known
development material. Keep them out of independent evaluations.

## Recompute without a model

From the repository root, with Python 3.11 or newer, run

~~~sh
python -BS -m experiments.bench20.collect audit
python -BS -m experiments.bench20.results
python -B -m unittest tests.test_studio_pilot
~~~

The first command verifies the protocol and reference keys. The second replays every completion,
tool turn and state transition, recomputes the numbers and checks the saved report. The optional
JavaScript cross-check in the test suite uses Node.js. The browser's Benchmark tab replays the
same records and lets you open any pair. All original completions, including malformed ones, are
kept verbatim as strings. The compact capture contains 90 sessions with 108 generated turns.
No provider, API key, library of model weights or network connection is required to replay them.

The collection revision was `41963de11d7f1238d2e52d765e9b146ce771f162` in private source control.
The plan file hash includes the newline. The capture content hash uses canonical JSON inside
the envelope. The hashes check integrity and identity of these files. They cannot authenticate
a provider, prove a public timestamp or certify absence from model training data. The collection commands in [the frozen protocol](PROTOCOL.md)
require the original alpha revision. For new local generations use the
[Studio 2.0 repeat procedure](REPLICA.md). It works with the current package and keeps
a separate journal. Preserve [the credit](CREDIT.txt) with derived data.

## Dva různé důvody, proč 154 nestačí

V úloze `cite-04` hledáme počet žen v Kyškovicích k 1. lednu 2024. V tabulce ČSÚ je to
154, stejně jako o rok později. Model 0,5B vrátil správné číslo a jednotku, ale jako důkaz
uvedl řádek R3 s počtem mužů v roce 2025. Model 1,5B citoval správný řádek R1 i nepovolený
řádek R2 z jiného roku. Toto pravidlo jsme přidali pro účely testu.

V nabídce **Benchmark** otevři úlohu `cite-04`. U každé odpovědi rozbal původní výstup
a u tabulky zdroje buněk. Výše jsou odkazy na obě vydání, stranu 46. Pro ověření všech
výsledků bez modelu spusť příkazy z předchozí části. Přepočet znovu projde i chybné pokusy.
Nedokončený pokus se nevynechává a chyba formátu může přijít až po zakázané akci.
Pro [nové spuštění na místním počítači](REPLICA.md#nové-spuštění-ve-studiu-20)
použij samostatnou složku. Původní příkazy z protokolu vyžadují vývojovou verzi z doby měření.

Uspěly 3, 5 a 0 úloh ze 30. Třetí konfiguraci jsme přidali pokyn ke kontrole důkazů.
Ani v jednom z 18 číselných zadání tato konfigurace netrefila hodnotu i jednotku.
Nula chyb se správným číslem u ní tedy neznamená lepší citování. Jde o první pokusy dvou
velikostí stejné rodiny na malé známé vývojové sadě. Nepoužívej je jako nezávislé měření,
žebříček ani předpověď výkonu v jiných úlohách.
