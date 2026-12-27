# Qwen3 na otázkách Signal-48 · Přerušené měření bez skóre

[English](README.md) · [Plán](planned/PLAN.md) · [Nastavení](planned/plan.json) · [Kontrolní součty](planned/pins.json)

## Co se stalo 27. prosince 2026

[Plán a program pro sběr odpovědí](https://github.com/tomasek98765-sys/veritas-table-bench/tree/dc6b9bad70d3b8a8e87939df425e32583ce890c8/experiments/size_pair) jsme zveřejnili před spuštěním modelů. U Qwen3-0.6B se uložilo [48 prvních odpovědí](interrupted/small.jsonl) a u Qwen3-4B [45](interrupted/large.jsonl). Při dalším pokusu přestalo běžet cloudové prostředí. Zůstal záznam o zahájení, ale původní odpověď ani jednoznačné potvrzení výsledku bez textu se nepodařilo získat. Poslední dvě zadání model nedostal.

**Tuto dvojici nehodnotíme ani nesrovnáváme.** Pokus číslo 46 v promíchaném pořadí zůstává nevyřešený. Neopakovali jsme ho, nepočítali jako chybu a odpověď jsme nedoplňovali. [Přehled a kontrolní součty](interrupted/status.json) odlišují 93 uložených odpovědí, jeden nevyřešený pokus a dvě nezadané otázky. Soubory JSONL jsou výpisy z měření. Úplná pracovní historie zůstává soukromá.

Příkaz `python -BS -m experiments.size_pair.verify` zkontroluje oba záznamy, pořadí, shodu zadání i nevyřešený pokus bez načítání modelů. [Postup po přerušení](../../docs/python-reader.cs.md) vyžaduje zachovat neznámý výsledek. Následuje původní plán měření.

## Otázka před měřením

Jak často každá z obou variant při pevné struktuře JSON odpoví zcela správně a doloží odpověď správnými řádky? Do hlavního výsledku počítáme **všech 48 prvních pokusů**. Zvlášť sledujeme češtinu a angličtinu (po 24 otázkách), hledání hodnoty, rozpor a chybějící údaj (po 16 otázkách), neplatné odpovědi a nepodložená čísla. U úloh s číselným řešením navíc spočítáme správná čísla s jednotkou, která mají chybné nebo neúplné citace.

[Zadání Signal-48](../signal48/frozen/Signal-48.zip) jsou veřejná. Při jejich výběru jsme znali [dřívější výsledky](../constrained/README.cs.md). Různá znění a jazyky se týkají souvisejících údajů ze čtyř fiktivních tabulek. Z tohoto měření nelze vyvodit obecný vliv velikosti modelu ani úspěšnost na dosud neznámých úlohách. Během pokusu modely netrénujeme ani neladíme.

## Pevný postup

Qwen3-0.6B a Qwen3-4B mají shodnou kvantizaci Q8_0. Obě varianty dostanou totožná zadání v původním promíchaném pořadí bez klíče k řešení. Použijeme stejnou sestavu llama-cpp-python 0.3.38 pro CPU a [původní gramatiku](../constrained/reply.gbnf). Ta předepisuje tvar JSON. Odpověď, jednotku i citace vybírá model. Každý pokus začíná s prázdným kontextem, jedinou zprávou uživatele a bez nástrojů či doplňujících instrukcí. Použijeme dvě vlákna, kontext 4 096 tokenů, výběr nejpravděpodobnějšího tokenu, semínko 1701 a nejvýše 256 výstupních tokenů.

Zkontrolujeme obě prostředí před spuštěním. Uložíme první pokus menší a poté větší varianty. Dokončíme nejprve menší a pak větší variantu. Každá otázka má jediný pokus. Odpovědi neupravujeme a nevybíráme z nich části. Po přerušení lze pokračovat jen z ověřeného záznamu bez rozpracovaného pokusu. Oba běhy společně vyhodnotíme až po dokončení. Neplatné odpovědi zůstanou v celkovém počtu.

## Jak postup zopakovat

Pro přípravu obou sad stačí Python 3.10 nebo novější. Tyto příkazy nevyžadují přístup k síti ani modely.

~~~sh
python -BS -m experiments.size_pair.prepare --out runs/size
python -BS -m unittest -v experiments.size_pair.test_plan
~~~

Porovnej vypsané otisky s [uloženými hodnotami](planned/pins.json). Obě zadání musí mít stejný obsah jako původní balíček Signal-48. Každý model má vlastní složku a vlastní kontrolní součet přiřazení. [Přesné soubory a postup pro nové odpovědi](README.md) vyžadují samostatně získané váhy. Vydání je neobsahuje. Různé sestavy pro CPU mohou vrátit odlišné odpovědi.
