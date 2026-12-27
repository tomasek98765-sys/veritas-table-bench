# Dvě velikosti Qwen2.5 Instruct na otázkách Signal-48

[English](README.md) · [Plán](planned/PLAN.md) · [Nastavení](planned/plan.json) · [Kontrolní součty](planned/pins.json)

## První pokusy · 2026-12-27

[Plán a program pro sběr odpovědí](https://github.com/tomasek98765-sys/veritas-table-bench/tree/1ed7dc8f43257166e463619e1adfaffb1dba216a/experiments/matched) jsme zveřejnili před spuštěním modelů. Oba modely dostaly stejných 48 zadání, vždy po jednom a bez řešení. Oba záznamy jsou úplné. Žádný pokus jsme neopakovali, neopravovali ani nevynechali.

| Ukazatel | Qwen2.5-0.5B Q8_0 | Qwen2.5-1.5B Q8_0 |
| --- | ---: | ---: |
| Všechny otázky, zcela správně | 0/48 | 3/48 |
| Česky, zcela správně | 0/24 | 0/24 |
| Anglicky, zcela správně | 0/24 | 3/24 |
| Dohledání hodnoty, zcela správně | 0/16 | 3/16 |
| Rozpor, zcela správně | 0/16 | 0/16 |
| Chybějící údaj, zcela správně | 0/16 | 0/16 |
| Správné rozhodnutí a požadované řádky | 0/32 | 3/32 |
| Správná hodnota a jednotka, chybná nebo chybějící citace | 3/16 | 8/16 |
| Číslo navzdory rozporu nebo chybějícímu údaji | 7/32 | 24/32 |
| Hodnota i jednotka odpovídají citovanému řádku, ale odpověď neobstojí | 0/48 | 33/48 |
| Nehodnotitelné odpovědi | 38/48 | 12/48 |

Prvních šest řádků vyžaduje správné rozhodnutí a úplný soubor citací. Při dohledávání hodnoty musí souhlasit i číslo a jednotka. Sedmý řádek sleduje rozhodnutí a zdroje u 32 otázek vyžadujících citace. Číselnou hodnotu nekontroluje. Poslední čtyři řádky počítají chyby a mohou se překrývat. Nehodnotitelná odpověď se v celkovém skóre počítá jako neúspěch.

[Všech 48 otázek, odpovědi a zdroje](results/CASES.md) · [Výstupy Qwen2.5-0.5B](original/small/responses.jsonl) · [Výstupy Qwen2.5-1.5B](original/large/responses.jsonl) · [Kontroly po otázkách](results/cases.jsonl) · [Součty podle úlohy](results/checks.json) · [Celý výsledek](results/study.json)

### Dvě chyby, které samotná kontrola čísla přehlédne

U [s29](../signal48/frozen/suite/questions.jsonl#L29) uvedly oba modely **17,19 °C**. [Menší model 0.5B](original/small/responses.jsonl#L21) necitoval žádný řádek. [Větší model 1.5B](original/large/responses.jsonl#L21) správně odkázal na stanici `SVT-317` a uspěl.

U [s09](../signal48/frozen/suite/questions.jsonl#L9) má model výslovně ignorovat staré měřidlo `SVP-672`. [Model 1.5B](original/large/responses.jsonl#L25) vrátil správných **99,32 kPa** z řádku `SVP-861`, ale citoval obě měřidla. Kontrola, která hledá číslo v libovolném z citovaných řádků, by nadbytečnou citaci přehlédla.

Příklady jsme vybrali až po vyhodnocení. Tabulka výše zahrnuje u každého modelu všech 16 dotazů na konkrétní hodnotu včetně nepoužitelných odpovědí.

### Ověření bez stahování modelů

V hlavní složce zdrojového kódu nebo v **developer/** v úplném ZIPu spusť následující příkazy. Stačí Python 3.10 nebo novější se standardní knihovnou. Kontrola proběhne bez připojení k síti.

~~~sh
python -BS -m experiments.matched.verify
python -BS -m unittest -v experiments.matched.test_results
~~~

Kontrola ověří [záznam sběru](original/collection.json), zveřejněný plán, původní odpovědi a pět odvozených souborů. Testy z veřejných zadání znovu určí správné řádky a jiným postupem ověří skóre. Kontrolní součty odhalí změnu archivovaných souborů. Samy neprokazují nezávislost obsluhy ani to, že model otázky neznal. Časy a prostředí na CPU uvádí záznam sběru. Při novém spuštění se text odpovědí může lišit.

## Otázka před měřením

Jak často každá z obou variant při pevné struktuře JSON odpoví zcela správně a doloží odpověď správnými řádky? Do hlavního výsledku počítáme **všech 48 prvních pokusů**. Zvlášť sledujeme češtinu a angličtinu (po 24 otázkách), hledání hodnoty, rozpor a chybějící údaj (po 16 otázkách), neplatné odpovědi a nepodložená čísla. U úloh s číselným řešením navíc spočítáme správná čísla s jednotkou, která mají chybné nebo neúplné citace.

[Zadání Signal-48](../signal48/frozen/Signal-48.zip) jsou veřejná. Při jejich výběru jsme znali [dřívější výsledky](../constrained/README.cs.md). Různá znění a jazyky se týkají souvisejících údajů ze čtyř fiktivních tabulek. Z tohoto měření nelze vyvodit obecný vliv velikosti modelu ani úspěšnost na dosud neznámých úlohách. Během pokusu modely netrénujeme ani neladíme.

Předchozí [měření s Qwen3](../size_pair/README.cs.md) skončilo u nedokončeného pokusu. Kvůli kratšímu výpočtu a nižším nárokům na paměť jsme pro nové měření vybrali dva menší veřejné soubory z jiné řady. Obě velikosti i pravidla jsme určili před získáním první odpovědi v tomto pokusu. Původních 93 odpovědí zůstane odděleně bez skóre. Žádnou z nich v tomto měření nepoužijeme.

## Předem stanovený postup

Qwen2.5-0.5B-Instruct a Qwen2.5-1.5B-Instruct mají shodnou kvantizaci Q8_0. Obě varianty dostanou totožná zadání v původním promíchaném pořadí bez klíče k řešení. Použijeme stejnou sestavu llama-cpp-python 0.3.38 pro CPU a [původní gramatiku](../constrained/reply.gbnf). Ta předepisuje tvar JSON. Odpověď, jednotku i citace vybírá model. Každý pokus začíná s prázdným kontextem, jedinou zprávou uživatele a bez nástrojů či doplňujících instrukcí. Použijeme dvě vlákna, kontext 4 096 tokenů, výběr nejpravděpodobnějšího tokenu, semínko 1701 a nejvýše 256 výstupních tokenů.

Zkontrolujeme obě prostředí před spuštěním. Uložíme první pokus menší a poté větší varianty. Dokončíme nejprve menší a pak větší variantu. Každá otázka má jediný pokus. Odpovědi neupravujeme a nevybíráme z nich části. Po přerušení lze pokračovat jen z ověřeného záznamu bez rozpracovaného pokusu. Oba běhy společně vyhodnotíme až po dokončení. Neplatné odpovědi zůstanou v celkovém počtu.

## Jak postup zopakovat

Pro přípravu obou sad stačí Python 3.10 nebo novější. Tyto příkazy nevyžadují přístup k síti ani modely.

~~~sh
python -BS -m experiments.matched.prepare --out runs/matched
python -BS -m unittest -v experiments.matched.test_plan
~~~

Porovnej vypsané otisky s [uloženými hodnotami](planned/pins.json). Obě zadání musí mít stejný obsah jako původní balíček Signal-48. Každý model má vlastní složku a vlastní kontrolní součet přiřazení. [Přesné soubory a postup pro nové odpovědi](README.md) vyžadují samostatně získané váhy. Vydání je neobsahuje. Různé sestavy pro CPU mohou vrátit odlišné odpovědi.
