# Signal-48 • Stejné skóre, různé chyby

[English](README.md) · [Původní plán](DESIGN.md) · [Popis modelů](MODELS.md) · [Výsledky](results/SUMMARY.md) · [Samostatný test Qwen3 a SmolLM3](../gguf/README.cs.md)

**Oba modely vyřešily 28 ze 48 otázek. U deseti případů uspěl jen jeden z nich.** Window lépe zvládal rozpory. GRU častěji správně určil měřenou hodnotu. V českém příkladu níže oba zachovaly správné číslo, ale po přidání jediné věty citovaly výslovně vyloučené měřidlo.

Vyhodnotili jsme první výstupy dvou malých neuronových jazykových modelů vycvičených od začátku na úzkou úlohu. Každý generuje odpověď po tokenech včetně struktury JSON. Měření neobsahuje žádné výsledky GPT, Qwen3 ani SmolLM3. Modely, zadání i hodnocení vznikly ve stejném projektu. Čtyři smyšlené tabulky a vzájemně související otázky neumožňují sestavit obecný žebříček.

## Jak může správné číslo skrýt chybu

> U měřidla SVP-861 s označením „Felta 451 B“ potřebuji tlak i jednotku. Staré měřidlo SVP-672 s názvem „Jorsa 451“ ignoruj.

| Kód | Název | Tlak | Úloha řádku |
|---|---|---:|---|
| SVP-861 | Felta 451 B | 99,32 kPa | požadovaný |
| SVP-672 | Jorsa 451 | 99,32 kPa | výslovně vyloučený |
| SVP-146 | Felta 451 | 93,02 kPa | kratší název |

[Celá tabulka](frozen/suite/documents/signal-pressure.csv) má deset řádků. Na samotnou první větu oba modely správně citovaly **SVP-861**. S druhou větou oba vygenerovaly totožnou odpověď.

~~~json
{"id":"q-875c6857afb878127507e35e","status":"answer","citations":["SVP-672"],"value":"99.32","unit":"kPa"}
~~~

Rozhodnutí, číslo i jednotka souhlasí. V citovaném řádku číslo skutečně je. Veritas zachytí, že citace odkazuje na jiné měřidlo. Porovnej záznamy `q-3222c07aa2a4e65ade039a31` a `q-875c6857afb878127507e35e` v původních odpovědích [Window](original/window/responses.jsonl) a [GRU](original/gru/responses.jsonl).

## Výsledek 96 prvních pokusů

Pro každou tabulku existuje jednoznačný dotaz, rozpor mezi kódem a názvem a případ s chybějícím údajem. Každá otázka má českou i anglickou verzi. Jednou je přímá a podruhé obsahuje větu vylučující jiný řádek. Záměrně jsme předem zvolili vyloučený řádek se stejným číslem a jednotkou jako u požadovaného měření. Nelze z toho odvodit četnost podobných chyb v běžném provozu.

| Ukazatel | Window, šest tokenů | GRU |
|---|---:|---:|
| Správně ze všech pokusů | **28/48** | **28/48** |
| Česky · anglicky | 13/24 · 15/24 | 14/24 · 14/24 |
| Správné rozhodnutí | 31/48 | 30/48 |
| Úplně správné měření · rozpor · chybějící údaj | 10/16 · 6/16 · 12/16 | 14/16 · 1/16 · 13/16 |
| Přesná množina citovaných řádků, když jsou potřeba | 16/32 | 15/32 |
| Přesnost · úplnost citací při požadavku správného rozhodnutí | 23/33 · 23/48 | 16/25 · 16/48 |
| Správné rozhodnutí s chybnými citacemi | 3 | 2 |
| Správná hodnota i jednotka s chybnými citacemi | 2 | 2 |
| Chyba, přestože číslo i jednotka jsou v citovaném řádku | 9 | 7 |
| Číselná odpověď při rozporu nebo chybějícím údaji | 7/32 | 7/32 |
| Neplatný formát · bez odpovědi · výslovné zdržení se odpovědi | 1 · 0 · 0 | 2 · 0 · 0 |
| Správně obě části dvojice měření a rozporu | 6/16 | 1/16 |

Window v jednom případě zopakoval citaci. GRU dvakrát ohlásil rozpor, ale zároveň vypsal hodnotu a jednotku. Každý neplatný výstup je chyba. Počet nepodložených čísel zahrnuje jen formálně platné číselné odpovědi. Některé druhy chyb se překrývají.

V 23 případech uspěly oba modely, v pěti pouze Window, v dalších pěti pouze GRU a v 15 ani jeden. Při přechodu od Window ke GRU dvě nepodložené číselné odpovědi zmizely a dvě vznikly jinde.

| Dopad věty vylučující jiný řádek | Window | GRU |
|---|---:|---:|
| Úspěšnost bez věty → s větou | 17/24 → 11/24 | 17/24 → 11/24 |
| Správné obě verze · chybné obě verze | 10 · 6 | 11 · 7 |
| Ztracené · získané správné odpovědi | 7 · 1 | 6 · 0 |
| Výslovně vyloučený řádek citovaný v platné odpovědi | 6/24 | 7/24 |
| Nepodložená čísla bez věty → s větou | 1/16 → 6/16 | 0/16 → 7/16 |

## Jak ověřit výsledek bez internetu

V kořeni důvěryhodné kopie projektu spusť následující příkaz s Pythonem 3.10 nebo novějším. Výstupní složka musí být nová. Studie je samostatný doplněk k původnímu vydání 0.3.0.

~~~sh
python -BS -m experiments.signal48.verify --out runs/signal
python -BS -m experiments.signal48.page --language cs --out runs/signal/dvojice.html
~~~

V **runs/signal/dvojice.html** uvidíš všech 24 dvojic s původními odpověďmi. Pro filtrování jednotlivých případů otevři **runs/signal/review.html** a přepni na češtinu. Nástroj znovu vytvoří stejné tabulky a zadání, zkontroluje otisky odpovědí a provede běžné hodnocení. Další výpočet odvodí očekávané odpovědi přímo z textu a tabulek. Porovná všech 96 verdiktů i součty za každý jazyk. V souboru JUnit zůstává 40 chyb modelů. Úspěšné ověření znamená, že uložené výsledky souhlasí.

Pro opakování samotného generování z uložených vah je potřeba NumPy 2.3.5. Oba modely poběží v oddělených dočasných složkách.

~~~sh
python -B -m experiments.signal48.verify --inference --out runs/signal-replay
python -B -m unittest experiments.signal48.test_models experiments.signal48.test_study experiments.signal48.test_page experiments.gguf.test_operator -v
~~~

Kontrolní běh v původním prostředí zopakoval všech 96 záznamů přesně po bajtech. Python 3.12.14 i 3.13.5 shodně vyhodnotily uložené odpovědi. Samotný přepočet bez importu Veritasu spustíš příkazem `python -BS -m experiments.signal48.audit --score experiments/signal48/results`.

Z čisté pracovní kopie Gitu lze doplněk sestavit příkazem `python -BS -m experiments.signal48.export --out runs/share-signal`. Rozbal **Veritas-Signal-48.zip** a otevři **index.cs.html**. ZIP obsahuje řešení. Operátorovi předej pouze [zadání](frozen/Signal-48.zip) a samostatně ověřený otisk.

## Co bylo uloženo předem

[Plán](DESIGN.md) vznikl před tréninkem na 500 vývojových otázkách. Po uložení [vah](weights/training.json) a [generátoru](draw.py) jsme jednou vylosovali [počáteční hodnotu](draw-seed.txt). Před prvním měřením jsme uložili [zadání bez řešení](frozen/Signal-48.zip), [klíč](frozen/suite/gold.jsonl) a [otisk plánu](frozen/PLAN.md). Každý proces obdržel jen svůj model a příslušné zadání. Obě sady prvních odpovědí byly uloženy před bodováním. Přehled [commitů a souborů](README.md#evidence-and-boundaries) ukazuje pořadí kroků. Oddělení souborů v jednom projektu nenahrazuje ověření třetí stranou.

Kontrola nezjistila shodné normalizované otázky ani dvojice kódu a názvu v dosavadních sadách projektu. Označení `unseen` se vztahuje jen k původním dvěma uloženým modelům. Pro další měření považuj Signal-48 za veřejnou sadu. Nezávislému čtenáři neposkytuj celý projekt s odpověďmi.
