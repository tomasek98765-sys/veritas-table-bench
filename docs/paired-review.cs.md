# Které odpovědi se zhoršily?

[English](paired-review.md) · [Kontrola klíče](key-review.cs.md) · [Vlastní tabulka](value-probe.cs.md)

V úplném ZIPu otevři **explore/Pairs.cs.html** nebo si vytvoř nový přehled podle návodu. Výběrem počtu v tabulce otevřeš ID dotazů. Řádky ukazují výsledek prvního systému, sloupce druhého. „Oba“ znamená správnou odpověď v každém z jazyků včetně citací. Stránky fungují bez připojení i bez JavaScriptu.

## Ověř 288 dvojic

Příkazy spouštěj z kořenové složky repozitáře nebo ze složky **developer** v ZIPu. Použij Python 3.10 nebo novější. Každý výstup potřebuje novou složku.

~~~sh
python -BS -m tools.compare_pairs --districts-example --out runs/district-pairs
~~~

Otevři **runs/district-pairs/Pairs.cs.html**. Příkaz znovu vyhodnotí 1 152 původních odpovědí ze studie [Districts-576](../experiments/districts/README.cs.md) podle uložených vstupů a záznamů o modelech. Otázky pracují s průměrným věkem podle údajů ČSÚ. Dva malé místní jazykové modely odpovídaly každý jednou na stejné otázky. Jde o zpětný rozbor.

| Přísné hodnocení | Window 6 | GRU |
| --- | ---: | ---: |
| Správné odpovědi z 576 | 401 | 432 |
| Oba jazyky správně z 288 | 142 | 178 |
| Nepodložená čísla z 576 | 9 | 51 |

GRU opravilo 63 odpovědí a u 32 dříve správných chybovalo. V obou jazycích nově uspělo u 45 dvojic a o tento výsledek přišlo u devíti dalších. U dvou dvojic se jediný správný jazyk změnil z angličtiny na češtinu. V celkovém počtu bodů se tyto dvě změny neprojeví.

Vyber **Oba → Jen CS**. U první dvojice najdi `q-e244dc6b6159b9d4ea0d4082` v souborech **experiments/districts/original/window/responses.jsonl** a **experiments/districts/original/gru/responses.jsonl**. Požadovaný údaj chyběl. První model správně neuvedl číslo. Druhý v angličtině nepodloženě uvedl 43,2 roku pro řádek CZ0425. V češtině oba modely uspěly.

## Porovnej vlastní běhy

Následující příklad používá dvě naprogramovaná pravidla na 30 dvojjazyčných opravách objednávek. Vystačíš si bez modelové služby.

~~~sh
python -BS -m tools.replay --with-orders --out runs/shop
python -BS -m veritas study prepare --suite runs/shop/orders/suite --zip --out runs/orders.zip
python -BS -m veritas study example --packet runs/orders.zip --method id --out runs/by-id
python -BS -m veritas study example --packet runs/orders.zip --method both --out runs/by-both
python -BS -m tools.compare_pairs --suite runs/shop/orders/suite --packet runs/orders.zip --baseline runs/by-id --candidate runs/by-both --out runs/order-pairs
~~~

Druhé pravidlo se zlepšilo z 26/60 na 38/60. Opravilo 18 odpovědí a u šesti dříve správných chybovalo. Přidej k poslednímu příkazu `--fail-on-regression` a zvol novou výstupní složku. Dostaneš úplný přehled a návratový kód 1. Přepínač `--fail-on-new-unsupported` zachytí nová nepodložená čísla při rozporu nebo chybějících údajích včetně případů, které byly chybné už předtím z jiného důvodu. Oba přepínače lze kombinovat. Úspěch vrací 0, chyba vstupu 2.

Při vlastním veřejném porovnání zadej dvě složky s vlastními soubory **run.json** a **responses.jsonl** pro stejný balíček. Důvěryhodnou sadu a balíček udržuj mimo odevzdané složky. Pro nové veřejné běhy na připravené úloze zvol `--task districts-576` místo `--suite` a `--packet`. Přepínač pro archiv přijme jen původní ověřené běhy. Nový neveřejný test připrav jako samostatnou [registrovanou studii](fresh-study.cs.md).

## Zkontroluj jeden příspěvek

~~~sh
python -BS -m tools.review_run --suite runs/shop/orders/suite --packet runs/orders.zip --submission runs/by-id --require-full-pairing --evidence --out runs/one
~~~

Původní hodnocení zůstává k dispozici. **LANGUAGE-PAIRS.md** a **language-pairs.json** obsahují výsledky dvojic. Pro přiznání částečného pokrytí v samostatném hodnocení použij `--language-pairs` místo `--require-full-pairing`. Porovnání dvou běhů vždy vyžaduje úplné pokrytí. Například public-500 má podle tohoto pravidla pouze dvě jednoznačné dvojice a 496 nespárovaných dotazů.

## Co z výsledků vyčteš

- Dotazy se párují podle sady, dokumentu, ID a normalizovaného názvu. U registrovaných variant se přiřadí i příslušné vlastnosti. Každá dvojice musí mít právě jednu českou a jednu anglickou otázku se stejným řešením. Ve vlastní sadě zajisti jednoznačné párování. Překlady ověř ručně.
- Obě odevzdání musí mít stejný balíček, druh systému, rozhraní a deklarovanou znalost dat. Verze i nastavení musí být známé. Parametry generování se musí shodovat. Původ odpovědí ověř zvlášť. Přehled označí shodné odpovědi, jejich nezávislý sběr z nich nevyplývá.
- Neplatný pokus neprojde. Obsah se porovnává jen u dvou platných odpovědí. Stejná chyba zahrnuje i shodné citace. Jeden dotaz může mít více změn. Filtr počítá dvojici vždy jen jednou.
- **paired.json** zachycuje otisky vstupů, výsledky dvojic a změny jednotlivých dotazů. Vynechává text odpovědí. Může přesto odhalit kategorie správných odpovědí i strukturu testu. Ponech ho hodnotiteli.
- Opakování tabulek a podobné formulace omezují zobecnění. Počty nedokazují samostatný vliv jazyka ani nepředpovídají chování jiného modelu.
