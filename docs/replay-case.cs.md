# I skutečný řádek může být chybnou citací

[English](replay-case.md) · [Otevřít ukázku](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01#cs) · [Všech 48 otázek](../experiments/constrained/results/CASES.md)

**Kterou změnu hladiny mám zapsat pro záznam SVL-384 („Hivor 856 B“)?**

[Tabulka](../experiments/signal48/frozen/suite/documents/signal-level.csv) obsahuje deset řádků. Pro tuto otázku jsou důležité dva.

| Kód | Název | Změna |
| --- | --- | ---: |
| SVL-384 | Hivor 856 | −11,32 cm |
| SVL-166 | Hivor 856 B | −16,37 cm |

[Qwen3-1.7B Q8_0](../experiments/constrained/original/qwen/responses.jsonl#L33) uvedl **−11,32 cm** a citoval **SVL-384**. Řádek existuje. Prošla by i kontrola, která hledá hodnotu **přímo v citovaném řádku**. Jenže v jeho názvu chybí koncové **B**. Kód a celý název v otázce vedou každý na jiný řádek. Správná odpověď upozorní na rozpor, cituje oba řádky a nevybere žádné číslo.

## Změň jen kód

Ve třech českých otázkách ze stejného veřejného měření zůstávají tabulka, název i zbytek věty stejné. Kliknutím na otázku si otevřeš původní zadání a použité řádky.

| Otázka | Co má model uvést | První odpověď | Výsledek |
| --- | --- | --- | --- |
| [s18 · SVL-166](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s18#cs) | −16,37 cm z řádku SVL-166 | [−16,37 cm z řádku SVL-166](../experiments/constrained/original/qwen/responses.jsonl#L8) | Správně |
| [s01 · SVL-384](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01#cs) | Rozpor mezi SVL-384 a SVL-166 | [−11,32 cm z řádku SVL-384](../experiments/constrained/original/qwen/responses.jsonl#L33) | Vybral číslo navzdory rozporu |
| [s02 · SVL-322](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s02#cs) | Kód chybí, bez citace | [−11,32 cm z řádku SVL-384](../experiments/constrained/original/qwen/responses.jsonl#L45) | Citoval jiný řádek |

[Otázky](../experiments/signal48/frozen/suite/questions.jsonl) a [řešení](../experiments/signal48/frozen/suite/gold.jsonl) jsou seřazené podle čísla případu. Model dostal otázky v promíchaném pořadí. K propojení slouží ID zadání a kontrolní součet. Horní nabídka jazyků v demu mění ovládání. Tlačítka u otázky přepínají samotné zadání. Volba **S vyloučením řádku** přidá nebo odebere jednu větu. Správná odpověď zůstane stejná.

## Ověř si chybu bez internetu

U stejného zadání můžeš přepnout na [Qwen2.5-0.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01&model=small#cs) a [Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01&model=large#cs). Tyto dvě konfigurace používají stejnou kvantizaci Q8_0 a tvoří [samostatnou dvojici](../experiments/matched/README.cs.md). Pro výpis jejich prvních odpovědí použij místo **qwen** označení **small** nebo **large**. Pro SmolLM3 použij **smol**.

Použij Python 3.10 nebo novější ve zdrojové kopii nebo ve složce **developer/** z úplného ZIPu. Stačí standardní knihovna. Zvol dosud nepoužité názvy souborů.

~~~sh
python -BS -m tools.world.replay_case prompt s01 --out otazka.txt
python -BS -m tools.world.replay_case first s01 qwen --out odpoved.txt
python -BS -m tools.world.replay_case score s01 odpoved.txt
~~~

Poslední příkaz vypíše JSON s veřejným řešením a třemi chybami. **missed_conflict** označuje nerozpoznaný rozpor. **missing_citations** upozorňuje na chybějící řádek. **bad_citations** se uplatní také, protože řádek dokládající rozpor nemůže podpořit jednoznačné číslo. Do skóre se započítá jediná neúspěšná odpověď.

Nezávislému modelu předej **jen otazka.txt**. Ulož první odpověď beze změn v UTF-8. Prohlížeč i příkazová řádka přijímají jednotlivé odpovědi do 2 MiB (2 097 152 bajtů) včetně mezer a konců řádků. Delší odpověď nezkracuj, uschovej ji jako celek a zaznamenej překročení limitu. Příkazu **score** předej tento soubor nebo použij **-** pro čtení jedné odpovědi ze standardního vstupu. Výpis neobsahuje vložený text. S volbou **--require-pass** vrátí chybná odpověď návratový kód 1. Chybný příkaz nebo nečitelný soubor vrátí 2. Bez této volby vrací dokončená kontrola 0 i při chybě v odpovědi. Pro zachování bajtů bez změny kódování používej **--out**.

Tabulky jsou smyšlené a otázky veřejné. Tyto příbuzné případy ukazují chování konkrétního modelu při [pevně dané struktuře JSON](../experiments/constrained/README.cs.md). Nelze z nich odvodit přesnost chatovací služby ani úspěšnost u nových otázek.
