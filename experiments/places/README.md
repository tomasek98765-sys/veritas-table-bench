# Places-72 · Two cities, one estimate

[Česky](#česky) · [Results and individual replies](RESULTS.md) · [Try the example](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a12#en) · [Protocol](PROTOCOL.md) · [Machine-readable results](results.json)

Which row justifies **1,643 people**? In the [four-row table](aurora.csv), Aurora city in Minnesota and Aurora city in Texas have the same population estimate. A number check cannot tell the rows apart. If the code identifies Minnesota and the name identifies Texas, the reply must flag a conflict and cite both rows. The Census Bureau provided the estimates. Veritas constructed the mismatch.

The public [registration](https://github.com/tomasek98765-sys/veritas-table-bench/tree/1ef91848098c0920121eec59910e65022a78c294/experiments/places) predates the recorded attempts. The original [operator instructions](OPERATOR.md) describe that preparation stage. The release adds the first responses, reports and a replay next to the unchanged design. The CLI and browser evaluate the same replies. There are **432 first replies** in 216 pairs from three local configurations on 72 Czech and English questions per condition. A and B label instructions within the same model.

## Verify the saved replies

Use Python 3.10+ at the project root or in **developer/** inside the complete ZIP. The standard library is enough. Choose an unused output path. These commands do not call a model or use a network connection.

~~~sh
python -BS -m experiments.places.verify
python -BS -m experiments.places.replay --out runs/places
python -BS -m experiments.places.report --lang en
~~~

1. `verify` alone reconstructs the original design. The [plan](plan.json) has SHA-256 `f995240ff017c9b43e65c5d3ef32bbf53f030a83ba5d9057fac9b2f1446d059b`.
2. `replay` validates the recorded registration, checks the three journals for missing or reordered starts and responses, recomputes every verdict and compares the files with [SHA256SUMS](SHA256SUMS). Omit `--out` to check without exporting. With it, inspect **runs/places/diagnostics/review.md** and all 18 tests under **runs/places/tests/**. A mismatched record or occupied destination returns exit code 2.
3. `report` regenerates the [English](RESULTS.md) or [Czech](RESULTS.cs.md) report on standard output. The general review can highlight additional risks. The [registered decision](PROTOCOL.md#evaluation-rule) uses its own fixed criteria.

## Trace one pair

Choose a case in the report. The label links to the [verdict](verdicts.jsonl), the case opens the browser and the A and B cells open the raw replies. For each arm, `attempt` is the one-based line number in [requests.jsonl](requests.jsonl) and the [separate key](reference.jsonl). The outer ticket `p-…` routes the request. The model sees the question ID `w-…`. A city’s seven-digit code belongs in citations. A leading zero matters.

| Reader | Weights | Original journal |
| --- | --- | --- |
| S | [SmolLM3 3B](https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/tree/4965cb60b150737b68a0408c36aeefb65078f894) | [144 replies](original/S/journal.jsonl) |
| M | [Qwen3 4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/bc640142c66e1fdd12af0bd68f40445458f3869b) | [144 replies](original/M/journal.jsonl) |
| L | [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/7c41481f57cb95916b40956ab2f0b139b296d974) | [144 replies](original/L/journal.jsonl) |

The two lines for attempt `i` are its start at `2i−1` and its raw result at `2i`. In the compact export, R1–R3 follow S, M, L and T1–T3 follow Aurora, Clayton, Ward. The browser lets you explore or export one 12-pair test at a time. **Try with your own model** starts a blank private trial. A new run can differ even with the same weights. Keep it separate from the archived replies. The sample is public, selected and small. It cannot establish performance on unseen data.

## Česky

[Výsledky včetně odpovědí](RESULTS.cs.md) · [Otevřít rozpor a12](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a12#cs) · [Plán](PROTOCOL.md#česky)

Aurora v Minnesotě i Aurora v Texasu má odhad **1 643 obyvatel**. Samotné číslo neprozradí, ze které obce pochází. Při dotazu na kód Minnesoty a název obce v Texasu má odpověď označit rozpor a citovat oba řádky. Odhady pocházejí od amerického Census Bureau. Nesoulad záměrně vytváří otázka.

Původní pokyny pro sběr zachycují stav před prvním pokusem. Ke stejnému veřejnému plánu jsme připojili 432 prvních odpovědí tří místních konfigurací. Písmena A a B označují dva pokyny pro stejný model. Celkem jde o 216 dvojic. Všechna selhání se počítají.

Z kořene projektu nebo ze složky **developer/** v úplném ZIPu spusť s Pythonem 3.10 nebo novějším následující příkazy. Nepotřebuješ připojení ani stažený model. Výstupní složka musí být nová.

~~~sh
python -BS -m experiments.places.verify
python -BS -m experiments.places.replay --out runs/places
python -BS -m experiments.places.report --lang cs
~~~

První příkaz ověří samotný plán. Druhý ověří pořadí všech pokusů, znovu spočítá výsledky a vytvoří 18 souborů testů a souhrn **runs/places/diagnostics/review.cs.md**. Bez `--out` jen ověřuje. Při neshodě nebo obsazené složce vrátí kód 2. Třetí příkaz vypíše českou zprávu. V ní rozhoduje předem zveřejněné pravidlo. Obecný rozbor umí upozornit i na další rizika.

V tabulce příkladů otevři typ chyby pro verdikt, případ pro přehrání a sloupce A a B pro původní odpovědi. Číslo `attempt` začíná jedničkou a odkazuje na stejný řádek zadání i klíče. Příslušný výstup v deníku má dvojnásobné číslo řádku. Kód `p-…` patří přenosu zadání, `w-…` otázce a sedmimístné kódy obcí citacím. Zachovej počáteční nuly. Ve výstupu R1–R3 odpovídají konfiguracím S, M, L a T1–T3 tabulkám Aurora, Clayton, Ward.

V prohlížeči si můžeš uložit 12 dvojic z jednoho výběru. Volba **Vyzkoušet na vlastním modelu** otevře novou kopii bez odpovědí. Nové měření ukládej odděleně. Výběr je malý a veřejný. Nepředpovídá výkon na neznámých tabulkách.
