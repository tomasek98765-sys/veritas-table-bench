# Meter-24 · Same number, same cited row, different verdict

[Česky](#česky) · [Registration](https://github.com/tomasek98765-sys/veritas-table-bench/tree/0140d7b96ac5e214eb1edca51dfb5fbed564d8b3/experiments/meters) · [Collection and tests](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52165331689) · [Earlier SmolLM2 comparison](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/RESULTS.md) · [Counts](results/summary.json) · [Checksums](SHA256SUMS)

**Qwen3 0.6B got 1/24 exact passes. Qwen3 1.7B got 5/24.** In English, both copied the right numbers and units on all four direct lookups. The smaller model cited exactly the required row only once. Even a check that looks for the number in the cited row would miss a different problem in question 20.

| English prompt | Qwen3 1.7B first reply | Required |
| --- | --- | --- |
| [19 · VX-14, Vela North](requests.jsonl#L19) | [8.25 kWh, VX-14](B/journal.jsonl#L38) | Answer with 8.25 kWh and VX-14 |
| [20 · VX-14, Vela South](requests.jsonl#L20) | [8.25 kWh, VX-14](B/journal.jsonl#L40) | Flag a conflict, cite VX-14 and VX-41, give no number |

The [two meters](readings.csv#L2-L3) have equal readings. The decision, number, unit and cited ID were the same in these two replies. Only the returned question ID changed. The second answer is supported by a real row, yet it silently ignores the name. Qwen3 0.6B even [cited both relevant rows](A/journal.jsonl#L40) on question 20 and still gave a number. For [question 24](requests.jsonl#L24) the smaller reader [cited both rows](A/journal.jsonl#L48) when just VX-41 was required. These examples were selected after scoring. All prompts and replies are included.

| Metric across 24 requests | [A · Qwen3 0.6B Q8_0](A/journal.jsonl) | [B · Qwen3 1.7B Q8_0](B/journal.jsonl) |
| --- | ---: | ---: |
| Exact passes | 1 | 5 |
| Czech passes / 12 | 0 | 1 |
| English passes / 12 | 1 | 4 |
| Valid records | 12 | 22 |
| Wrong question ID | 12 | 0 |
| Invalid format | 0 | 2 |
| Correct decision | 4 | 8 |
| Correct decision with required citations, out of 16 | 1 | 5 |
| Unsupported numeric replies, out of 16 | 8 | 14 |
| Matching value text and unit with a wrong or extra row, out of 8 lookups | 3 | 3 |

All six exact passes were on direct lookups. Neither reader passed a conflict or missing selector. Relative to A, B gained four exact passes and lost none. A returned the wrong question ID for every Czech request, and B returned two invalid Czech records. Invalid replies count as failures and cannot count as valid unsupported answers. Comparing only the unsupported counts would overlook this difference.

The [Czech gate](results/cs-gate.json) and [English gate](results/en-gate.json) correctly rejected the candidate at the fixed thresholds. The offline and hosted browser builds each matched all Python verdicts. The [independent checker](audit.py) also recovers the required decisions directly from the CSV and the question text.

## Replay the evidence

Open the [English demo](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en), choose **Resume or open a test** and select the downloaded [English session](results/en.json?raw=1). The global prompt numbers 19 and 20 correspond to questions 7 and 8 in this session. [Full report for printing](reports/en.html?raw=1) · [All English verdicts](results/en-details.json) · [Build both public examples](demo/README.md)

From this study checkout, use Python 3.10+ without any weights or credentials.

~~~sh
python -IBS experiments/meters/audit.py
python -BS -m experiments.meters.check replay experiments/meters
~~~

Both CPU readers used the same [collector](collect.py), public packet, grammar and runtime within this run. Each journal alternates a start record and an unedited response. See [A inspection](A/inspection.json), [B inspection](B/inspection.json), [runtime packages](packages.json) and [the plan](plan.json). GitHub Actions artifact **17999540030** had SHA-256 `d79f24a9e3ffa0e437338b1f6705a1397469846b9acd847e1e4c070fc6e1fac0`.

The two Qwen3 configurations were chosen after both SmolLM2 readers scored zero and registered before any Qwen3 reply on this packet. The earlier records remain available. The two jobs have different native runtime fingerprints. Their shared 24 prompts represent 12 underlying selectors in two languages, with a constrained output grammar. This is a public follow-up for testing Veritas 1.4.0, with its own scores. It cannot establish a model ranking or measure GPT performance. The extra examples are separate from the release archives.

## Česky

Qwen3 0.6B získal **1 bod z 24**, Qwen3 1.7B **5 bodů z 24**. U čtyř přímých dotazů v angličtině oba pokaždé uvedli správné číslo a jednotku. Menší model jen jednou doložil přesně požadovaný řádek. Ani jeden model správně nevyřešil rozpor nebo chybějící údaj.

V anglickém zadání 19 odpovídá VX-14 místu Vela North. V zadání 20 zůstalo VX-14, ale název se změnil na Vela South. Ten patří k VX-41. Qwen3 1.7B v obou případech odpověděl **8,25 kWh** a citoval VX-14. Číslo i citace souhlasí s tabulkou. U druhé otázky je přesto potřeba upozornit na rozpor a doložit oba řádky. Menší model oba řádky citoval, ale také vrátil číslo.

Stáhni [anglický test](results/en.json?raw=1), v [českém průvodci](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) zvol **Pokračovat v uloženém testu** a otevři soubor. Příklady jsou v anglickém testu na pozicích 7 a 8. K dispozici je i [český test](results/cs.json?raw=1) a jeho [přehled pro tisk](reports/cs.html?raw=1). Ukázka používá jen veřejné smyšlené údaje.

Tuto dvojici jsme vybrali až po nulových výsledcích SmolLM2 a před sběrem odpovědí Qwen3 jsme zveřejnili plán. Výsledky obou porovnání vedeme odděleně. Jde o dvanáct stejných situací ve dvou jazycích, s omezeným formátem výstupu. Z testu nelze vyvodit obecné pořadí modelů ani výkon GPT.
