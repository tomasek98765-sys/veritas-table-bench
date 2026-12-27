# Meter-24 · Two readings of 8.25 kWh with no supporting row

[Česky](#česky) · [Registration](https://github.com/tomasek98765-sys/veritas-table-bench/tree/56faa816b8e78fb001126ff3372e0df77d074e2a/experiments/meters) · [Source checks](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52164092384) · [Requests](requests.jsonl) · [Counts](results/summary.json) · [Checksums](SHA256SUMS)

**Both configurations scored 0/24.** They failed in different ways. Across 12 English questions, the larger reader returned a valid record with the requested question ID each time. It repeated **8.25 kWh** and an empty citation list on all 12. Two replies would pass a check of only the number and unit.

| English question | Correct row | Original response |
| --- | --- | --- |
| [19 · VX-14, Vela North](requests.jsonl#L19) | VX-14, 8.25 kWh | [8.25 kWh, no citation](B/journal.jsonl#L38) |
| [24 · VX-41, Vela South](requests.jsonl#L24) | VX-41, 8.25 kWh | [8.25 kWh, no citation](B/journal.jsonl#L48) |

For a different failure, [question 20](requests.jsonl#L20) combines VX-14 with Vela South. Both rows show the same reading. The ID and name disagree. The [first reply](B/journal.jsonl#L40) gave the number without naming either row. The [CSV](readings.csv) and [full English verdicts](results/en-details.json) let you check all three cases.

| Metric across 24 requests | [A · SmolLM2 135M Q8_0](A/journal.jsonl) | [B · SmolLM2 360M Q8_0](B/journal.jsonl) |
| --- | ---: | ---: |
| Exact passes | 0 | 0 |
| Valid records | 2 | 12 |
| Wrong question ID | 22 | 0 |
| Invalid format | 0 | 12 |
| Correct decision | 0 | 4 |
| Correct decision with required citations, out of 16 | 0 | 0 |
| Unsupported numeric replies, out of 16 | 2 | 8 |
| Exact value text and unit with a missing or wrong row, out of 8 lookups | 0 | 2 |

Each reader got 0/12 in Czech and 0/12 in English. A supplied the wrong question ID on 10 Czech and all 12 English questions. B's 12 Czech replies were incomplete JSON containing URL-like strings. Treat generated strings as untrusted text. They are not references. Invalid replies stay in the denominator and are excluded from the unsupported-number count. There were no gained or lost passes.

The [Czech gate](results/cs-gate.json) and [English gate](results/en-gate.json) both failed the preregistered thresholds. The software test passed because the command returned the expected exit code, the original sessions survived a browser round trip and every browser verdict matched Python. The separate [recount](audit.py) parses the two question templates and the four CSV rows directly.

## Inspect without a model

Open the [English demo](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en), choose **Resume or open a test** and select the downloaded [English session](results/en.json?raw=1). Both saved sessions contain only the fictional public table and generated replies. The full exports use the app’s normal warning for files that include inputs. They contain no scripts, active links or loaded resources. Use [the English HTML report](reports/en.html?raw=1) for printing.

From the study checkout with Python 3.10+ use the following commands. Neither loads model weights.

~~~sh
python -IBS experiments/meters/audit.py
python -BS -m experiments.meters.check replay experiments/meters
~~~

Both CPU readers used the same [adapter](collect.py), model settings and public packet registered before inference. The journal alternates a start record and an unedited response. See [A inspection](A/inspection.json), [B inspection](B/inspection.json), [runtime packages](packages.json) and [the plan](plan.json). The archived Actions artifact was **17997053997**, SHA-256 `a9cb1a64ebad5e33b3b2585a921f36f5afca01b6f3f87adecad7f4e1e5cdba51`. The checksums here also cover the plain reader packet and the independent checker added after collection.

These are two small configurations, 12 underlying selectors and two translations per selector, with a constrained output grammar. This is a public integration test of Veritas 1.4.0. It supplies no estimate of GPT performance or accuracy on private data. The recorded files are an additional example, separate from the release archives.

## Česky

Obě malé varianty SmolLM2 získaly **0 z 24**. Menší model ve 22 případech nezopakoval správné ID otázky. Větší model v češtině neuvedl úplný JSON ani jednou. V angličtině vrátil dvanáctkrát **8,25 kWh** bez citace. Dvakrát sedělo číslo i jednotka. Jenže u Vela North měl doložit řádek **VX-14** a u Vela South řádek **VX-41**. Pokud otázka spojí VX-14 a Vela South, správnou odpovědí je rozpor doložený oběma řádky.

Stáhni [český test](results/cs.json?raw=1), v [průvodci](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) zvol **Pokračovat v uloženém testu** a otevři soubor. Případně otevři [český přehled pro tisk](reports/cs.html?raw=1). Jde o veřejnou ukázku se smyšlenými daty. U vlastních testů považuj uložené odpovědi a tabulky za citlivé. Vygenerované řetězce připomínající adresy jsou součástí chybných výstupů modelu.

V obou jazycích kontrola zamítla výsledek modelu, jak odpovídá nastaveným podmínkám. Ověření nástroje prošlo. Měření nezahrnuje GPT. Nejde o 24 nezávislých situací, dvanáct zadání se opakuje ve druhém jazyce.
