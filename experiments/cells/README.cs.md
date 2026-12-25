# Beroun-576 · Sedí rok i sloupec citované buňky?

[English](README.md) · [Otevřít ukázku](../../docs/demo/Beroun.html) · [Plán](DESIGN.md) · [Zdroj dat](CREDIT.txt) · [Kontrola údajů](SOURCE-CHECK.md) · [Navazující pokus](../placement/README.cs.md)

Na dotaz o počtu mužů v Chrustenicích k 1. lednu 2025 odpověděl GRU správně **536 osob**. Odkázal ale na **B022**, kde je **547 žen**. Otázka přitom tuto buňku výslovně vyloučila. Správný kód byl B032. V ukázce zvol **CS**, **Správná buňka** a **Chyba v Chrustenicích**. Pod tabulkou najdeš celé zadání i původní odpověď.

Hlavní otázka studie byla užší. Zamění model hledanou buňku za vyloučenou, pokud je v obou **stejný počet**? Ani jeden model to neudělal v žádné ze **44** příležitostí při změně roku ani ve **12** příležitostech při změně sloupce. Tři hodnoty 153 v Měňanech jsou cvičení sestavené ze skutečných dat. Takovou chybu jsme u modelů nezaznamenali.

| Na stejných 576 zadáních | Window | GRU | Textové pravidlo |
| --- | ---: | ---: | ---: |
| Správný počet a jednotka | 288/288 | 288/288 | 96/288 |
| Navíc správná citace | 288/288 | 287/288 | 96/288 |
| Rozpor doložený oběma buňkami | 237/288 | 275/288 | 96/288 |
| Celkem správně | 525/576 | 562/576 | 192/576 |
| Neplatná odpověď s opakovaným kódem | 51 | 12 | 0 |

Kdyby kontrola úplně vynechala pole citací, oběma modelům by prošlo všech 576 odpovědí. Kontrola čísla v citované buňce odhalí chybu v Chrustenicích. Úplná kontrola navíc vyžaduje správné kódy a odmítne opakovaný kód u rozporu. Textové pravidlo se ve 384 případech zdrželo odpovědi. Jeho výsledky uvádíme samostatně.

## Výběr a omezení

Na třetí straně obou [tabulek ČSÚ](CREDIT.txt) jsme propojili 54 obcí a ověřili 108 součtů. Vybrali jsme všech 12 obcí, u kterých se počet opakuje ve stejném sloupci nebo roce. Každá přispěla čtyřmi buňkami. Na každou připadly dva jazyky, dvě rozhodnutí a tři varianty zadání. U rozporů se s přidáním výluky mění i hledaná dvojice. Výsledek proto nemůžeme připsat samotné větě navíc.

Před spuštěním jsme otázky porovnali s devíti tehdy známými sadami. Oba [malé místní modely](../signal48/MODELS.md) byly dříve natrénované na 500 vývojových otázkách. Každý dostal stejné zprávy, vždy jednu v novém kontextu, bez nástrojů a bez oprav. Generoval jedinou odpověď s výběrem nejpravděpodobnějšího tokenu a limitem 64 tokenů. Vstupem byly přepsané řádky. Studie neměří čtení PDF, schopnosti jiných modelů ani četnost chyb v populaci. Kontrola shod nedokládá nezávislé autorství ani úplnou neznalost dat. Plán jsme uložili interně, bez externí registrace či nezávislého lidského posouzení.

## Jak výsledek ověřit

Použij Python 3.10 nebo novější. V rozbaleném výzkumném ZIPu začni ve složce **developer**. Použij nové výstupní cesty.

~~~sh
python -BS -m experiments.cells.verify --out runs/beroun
python -BS -m experiments.placement.page --lang cs --out runs/Beroun.html
~~~

Porovnej [results.json](results.json) s **runs/beroun/results.json**. SHA-256 je `be2b415c6428a2ac4f3b2e2c351bf71270742045ac003ce86054407c3f53b44b`. [Původní registraci](frozen/registration/registration.json) lze přepočítat v tehdejším rozsahu devíti sad pouze s přesně stejnými vstupy a otiskem záznamu. Nové plány prověřujeme proti dvanácti sadám. [Původní odpovědi](original/) jsme uložili před vyhodnocením. V [odpovědích GRU](original/gru/responses.jsonl) vyhledej `q-c6f7f466d53936f11c9f7d2d` pro Chrustenice.

Pro nové vygenerování odpovědí spusť v [původním prostředí s NumPy](../signal48/MODELS.md) příkaz `python -B -m experiments.cells.verify --inference --out runs/beroun-repeat`. Ověření vyžaduje zachování všech chyb.

## Jak prověřit další model

K [Reader.zip](frozen/registration/reader-1/Reader.zip) přilož [CREDIT.txt](CREDIT.txt). V úplném výzkumném balíčku jsou označené **Beroun-576.zip** a **CREDIT-BEROUN.txt**. Celý balíček obsahuje řešení. Modelu předávej vždy jen původní text konkrétního zadání. Ulož i chybné první odpovědi. Dodrž [formát dvou souborů](../../docs/submissions.md) a uveď skutečnou předchozí znalost dat. Pro opakovaný test na známé sadě nepoužívej `unseen`.

~~~sh
python -BS -m tools.review_run --task beroun-576 --submission runs/my-reader --out runs/my-review --html --evidence
~~~

Pro rychlé vyzkoušení nahraď **runs/my-reader** cestou **experiments/cells/original/both**. Výsledkem je 192 správných odpovědí a upozornění na shodu s archivem. Původ modelu a podmínky sběru musí posoudit člověk.
