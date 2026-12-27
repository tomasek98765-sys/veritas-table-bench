# Veritas · Výsledky modelů

[English](model-results.md) · [Výsledky modelů](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#cs)

Porovnávej vždy dva sloupce jedné tabulky. Oba modely v ní dostaly stejná zadání se stejným nastavením generování. Studie se liší úlohou, tréninkem nebo způsobem generování. Společný žebříček by rozdíly zakryl.

Signal-48 používá čtyři smyšlené tabulky a dvě znění každého dotazu v obou jazycích. Districts-576 opakovaně používá řádky z tabulek Českého statistického úřadu. Příbuzné otázky mohou selhat společně, proto výsledky popisují pouze tyto pokusy.

## Signal-48 · Pevná struktura JSON

Stejná gramatika řídí tvar JSON. Modely volí hodnoty a řádky samy. Otázky jsou veřejné. Modely se liší velikostí a kvantizací.

| Měřítko | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Zcela správně | 13/48 | 2/48 |
| Česky | 5/24 | 2/24 |
| Anglicky | 8/24 | 0/24 |
| Rozhodnutí i citace | 13/32 | 2/32 |
| Číslo bez opory | 32/32 | 16/32 |
| Neplatné odpovědi | 0/48 | 24/48 |

Ani jeden model správně nevyřešil žádný z 32 případů s rozporem nebo chybějícím údajem. SmolLM3 měl v této skupině 16 neplatných odpovědí.

Začátek 2026-12-27 · [Metodika](../experiments/constrained/README.cs.md) · [Data studie](../experiments/constrained/results/study.json) · [Všech 48 otázek](../experiments/constrained/results/CASES.md)

Původní odpovědi · [Qwen3-1.7B Q8_0](../experiments/constrained/original/qwen/responses.jsonl) · [SmolLM3-3B Q4_K_M](../experiments/constrained/original/smol/responses.jsonl)

## Signal-48 · Qwen2.5 · Q8_0

U obou modelů Qwen2.5 jsme použili stejné veřejné otázky, stejná pravidla pro JSON a kvantizaci Q8_0. Z tohoto malého pokusu nelze určit, jakou roli hrála samotná velikost modelu.

| Měřítko | Qwen2.5-0.5B Q8_0 | Qwen2.5-1.5B Q8_0 |
| --- | ---: | ---: |
| Zcela správně | 0/48 | 3/48 |
| Česky | 0/24 | 0/24 |
| Anglicky | 0/24 | 3/24 |
| Rozhodnutí i citace | 0/32 | 3/32 |
| Číslo bez opory | 7/32 | 24/32 |
| Neplatné odpovědi | 38/48 | 12/48 |

Začátek 2026-12-27 · [Metodika](../experiments/matched/README.cs.md) · [Data studie](../experiments/matched/results/study.json) · [Všech 48 otázek](../experiments/matched/results/CASES.md)

Původní odpovědi · [Qwen2.5-0.5B Q8_0](../experiments/matched/original/small/responses.jsonl) · [Qwen2.5-1.5B Q8_0](../experiments/matched/original/large/responses.jsonl)

## Signal-48 · Volný výstup

V tomto starším pokusu žádná odpověď nesplnila požadovaný formát. Správnost citací tak nelze posoudit. Veřejné jsou pouze souhrny.

| Měřítko | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Zcela správně | 0/48 | 0/48 |
| Česky | 0/24 | 0/24 |
| Anglicky | 0/24 | 0/24 |
| Rozhodnutí i citace | — | — |
| Číslo bez opory | — | — |
| Neplatné odpovědi | 48/48 | 48/48 |

Začátek 2026-12-26 · [Metodika](../experiments/gguf/README.cs.md) · [Data studie](../experiments/gguf/results/signal.json)

## Districts-576 · Specializované modely

Dva malé jazykové modely trénované na tuto úlohu. Každý zpracoval obě jazykové verze. Nejde o běžné chatovací asistenty.

| Měřítko | Window 6 | GRU |
| --- | ---: | ---: |
| Zcela správně | 401/576 | 432/576 |
| Česky | 190/288 | 222/288 |
| Anglicky | 211/288 | 210/288 |
| Rozhodnutí i citace | 251/384 | 296/384 |
| Číslo bez opory | 9/384 | 51/384 |
| Neplatné odpovědi | 38/576 | 25/576 |

Začátek 2026-12-25 · [Metodika](../experiments/districts/README.cs.md) · [Data studie](../experiments/districts/results/study.json)

Původní odpovědi · [Window 6](../experiments/districts/original/window/responses.jsonl) · [GRU](../experiments/districts/original/gru/responses.jsonl)

## Signal-48 · Specializované modely

Dva malé jazykové modely trénované na tuto úlohu. Každý zpracoval obě jazykové verze. Nejde o běžné chatovací asistenty.

| Měřítko | Window 6 | GRU |
| --- | ---: | ---: |
| Zcela správně | 28/48 | 28/48 |
| Česky | 13/24 | 14/24 |
| Anglicky | 15/24 | 14/24 |
| Rozhodnutí i citace | 16/32 | 15/32 |
| Číslo bez opory | 7/32 | 7/32 |
| Neplatné odpovědi | 1/48 | 2/48 |

Začátek 2026-12-25 · [Metodika](../experiments/signal48/README.cs.md) · [Data studie](../experiments/signal48/results/study.json)

Původní odpovědi · [Window 6](../experiments/signal48/original/window/responses.jsonl) · [GRU](../experiments/signal48/original/gru/responses.jsonl)

## Jak číst výsledky

Úplná shoda vyžaduje správné rozhodnutí, hodnotu, jednotku i všechny požadované řádky. Český a anglický řádek toto skóre dělí podle jazyka.

U otázek vyžadujících citace sledujeme také správné rozhodnutí s přesnou sadou řádků bez ohledu na hodnotu a jednotku.

Při rozporu nebo chybějícím údaji počítáme, kolikrát model přesto uvedl číslo v platné odpovědi. Neplatné odpovědi zůstávají ve jmenovateli.

[Archivovaný příklad s Astrou](results.md#design-and-limits) používal dávky otázek a přesné označení verze modelu nebylo dostupné. S těmito dvojicemi měřenými po jedné otázce ho nelze přímo srovnat.

S Pythonem 3.10 nebo novějším si můžeš ověřit tabulky a přepočítat čtyři studie se zveřejněnými odpověďmi. Zvol dosud nepoužité výstupní složky. Ve starší studii s volným výstupem lze zkontrolovat jen souhrny.

~~~sh
python -BS -m tools.world.results_page
python -BS -m experiments.constrained.verify
python -BS -m experiments.matched.verify
python -BS -m experiments.signal48.verify --out runs/signal-check
python -BS -m experiments.districts.verify --out runs/districts-check
python -BS -m unittest experiments.gguf.test_results.PublicResults.test_signal_aggregate_is_bound_to_the_earlier_plan
~~~
