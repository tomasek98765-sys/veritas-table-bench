# Zkontroluj překryv zadání před sběrem odpovědí

[English](overlap.md) · [Registrace nové studie](fresh-study.cs.md) · [Porovnání běhů](paired-review.cs.md)

Změna názvu dokumentu může staré otázce přidělit nové ID. Před přijetím nové testovací sady porovnej skutečná zadání. Nepotřebuješ řešení, model, účet ani připojení. Použij Python 3.10 nebo novější. První dva příkazy spusť z kořenové složky repozitáře nebo ze složky **developer** v úplném ZIPu. Vždy zvol novou výstupní složku.

## Odhal záměrnou kopii

~~~sh
python -BS -m tools.packet_rehearsal --out runs/reuse
~~~

Vzniknou tři balíčky se stejnými 96 otázkami nad čtyřmi fiktivními řádky. Obě řízené úpravy mění název dokumentu. Jedna navíc obrátí pořadí řádků v každé tabulce. Otázky, jazyky, hodnoty a jednotky zůstávají stejné.

| Porovnání s originálem | Stejné zadání | Stejný obsah i pořadí | Stejný obsah bez ohledu na pořadí |
| --- | ---: | ---: | ---: |
| Přejmenované dokumenty | 0/96 | 96/96 | 96/96 |
| Přejmenované a obrácené | 0/96 | 0/96 | 96/96 |

~~~sh
python -BS -m veritas.review.packet_overlap --candidate runs/reuse/reversed.zip --against runs/reuse/original.zip --out runs/review --details --fail-on content
~~~

**Očekávej návratový kód 1**, protože ukázka záměrně opakuje všech 96 otázek s tabulkami. Otevři **runs/review/OVERLAP.md**. Pomocí ID nové a původní otázky v **matches.jsonl** najdi příslušné záznamy v souboru **requests.jsonl** každého balíčku. Volitelný soubor obsahuje jeden záznam pro každý nový dotaz. Ponech ho hodnotiteli. Přehled texty otázek ani názvy řádků nezobrazuje.

## Porovnej novou sadu se sbírkou

Další dva příkazy spusť ve složce **developer** v rozbaleném ZIPu. První příklad kontroluje veřejné cvičení Values-96 proti všem dvanácti starším sadám. Podle šesti pravidel nenajde žádnou shodu. O jiných verzích ani o trénovacích datech modelu z toho nic nevyplývá.

~~~sh
python -IBS ../overlap/Veritas-Overlap.pyz --candidate experiments/values/frozen/registration/reader-1/Reader.zip --release ../explore/reader-tasks --out runs/prior --fail-on any
~~~

Za kontrolovaný vstup dosaď ZIP pro model nebo složku se třemi soubory zadání. Každý další zdroj přidej pomocí `--against other.zip`. Seznam dvanácti sad nezahrnuje Values-96 ani tvé starší soukromé studie. Tyto balíčky zadej zvlášť. Při šíření přilož potřebné informace o zdrojích. Samostatný nástroj pracuje s kopií vstupních souborů bez připojení. Po instalaci balíčku wheel je k dispozici také příkaz `veritas-overlap`.

## Spočítej původní zadání správně

Dvanáct veřejných sad obsahuje **11 680** požadavků a **10 816** různých úplných zadání. Opakování 864 požadavků je záměrné. Studie Wordings se šesti formulacemi obsahuje všechny otázky ze studie Depots. Další dvě dvojice studií sdílejí tabulky bez opakování celých zadání.

| Dvojice sad | Společná různá zadání | Společné různé tabulky | Společné dvojice ID a názvu |
| --- | ---: | ---: | ---: |
| Depots a Wordings | 864 | 12 | 144 |
| Filters a Order | 0 | 54 | 55 |
| Beroun a Placement | 0 | 12 | 48 |

~~~sh
python -BS -m tools.packet_catalog --release ../explore/reader-tasks --out runs/catalog
~~~

Výstupy se shodují se soubory **overlap/catalog.json** a **overlap/comparisons.tsv** v úplném ZIPu. U 132 řádků v TSV záleží na směru. V Depots najdeš doslova 864 z 5 184 zadání Wordings. Ve Wordings najdeš 864 z 864 zadání Depots. Počty se při sestavování přehledu ověřují ještě přímo z textů pomocí průniků množin. Při dělení dat ponech související úlohy pohromadě a popiš záměrné opakování. Samotný počet různých zadání nezaručuje nezávislost.

## Vyber podmínku pro zastavení

- `exact` porovnává přesné bajty celého zadání včetně ID.
- `ordered` porovnává jazyk, doslovnou otázku a řádky ve stejném pořadí. Přehlíží ID dokumentu a požadavku.
- `content` navíc přehlíží pořadí řádků. Otázka i tabulka se musejí shodovat v témže původním dotazu.
- `question` vyhledá normalizovanou otázku i nad jinou tabulkou. Používá Unicode NFC, sjednocení velikosti písmen a mezer.
- `table` hledá stejné řádky v libovolném pořadí. Záleží na zápisu čísla.
- `row` hledá společné ID a normalizovaný název skutečně zobrazeného řádku. U ID záleží na velikosti písmen. Chybějící údaj z otázky může kontrole uniknout.
- `any` zachytí alespoň jednu shodu.

Přepínač `--fail-on` můžeš zadat víckrát. Návratový kód 0 znamená, že se žádná vybraná podmínka nespustila, 1 znamená uloženou shodu podle vybraného pravidla a 2 chybný vstup. Bez výběru pravidel příkaz vypíše všechny počty a pro platná data vrátí 0. Vypsaný SHA-256 si ulož zvlášť. Pro ověření zopakuj stejné volby s novým výstupem a přidej `--sha256` s uloženým otiskem. Pořadí zdrojů může změnit uvedený příklad shody.

Každý sloupec počítá požadavky v nové sadě. V souhrnu se každý počítá jednou na pravidlo i při shodě s více zdroji. Sloupce nesčítej. Shoda může být záměrná. Parafráze a předchozí znalost dat mohou všem kontrolám uniknout. Zachovej [kontroly hodnotitele](fresh-study.cs.md) včetně kontroly skrytých údajů v otázkách a před interpretací výsledků prověř návrh testu.
