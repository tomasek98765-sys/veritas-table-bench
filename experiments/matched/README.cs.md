# Dvě velikosti Qwen2.5 Instruct na otázkách Signal-48

[English](README.md) · [Plán](planned/PLAN.md) · [Nastavení](planned/plan.json) · [Kontrolní součty](planned/pins.json)

## Otázka před měřením

Jak často každá z obou variant při pevné struktuře JSON odpoví zcela správně a doloží odpověď správnými řádky? Do hlavního výsledku počítáme **všech 48 prvních pokusů**. Zvlášť sledujeme češtinu a angličtinu (po 24 otázkách), hledání hodnoty, rozpor a chybějící údaj (po 16 otázkách), neplatné odpovědi a nepodložená čísla. U úloh s číselným řešením navíc spočítáme správná čísla s jednotkou, která mají chybné nebo neúplné citace.

[Zadání Signal-48](../signal48/frozen/Signal-48.zip) jsou veřejná. Při jejich výběru jsme znali [dřívější výsledky](../constrained/README.cs.md). Různá znění a jazyky se týkají souvisejících údajů ze čtyř fiktivních tabulek. Z tohoto měření nelze vyvodit obecný vliv velikosti modelu ani úspěšnost na dosud neznámých úlohách. Během pokusu modely netrénujeme ani neladíme.

Předchozí [měření s Qwen3](../size_pair/README.cs.md) skončilo u nedokončeného pokusu. Kvůli kratšímu výpočtu a nižším nárokům na paměť jsme pro nové měření vybrali dva menší veřejné soubory z jiné řady. Obě velikosti i pravidla jsme určili před získáním první odpovědi v tomto pokusu. Původních 93 odpovědí zůstane odděleně bez skóre. Žádnou z nich v tomto měření nepoužijeme.

## Pevný postup

Qwen2.5-0.5B-Instruct a Qwen2.5-1.5B-Instruct mají shodnou kvantizaci Q8_0. Obě varianty dostanou totožná zadání v původním promíchaném pořadí bez klíče k řešení. Použijeme stejnou sestavu llama-cpp-python 0.3.38 pro CPU a [původní gramatiku](../constrained/reply.gbnf). Ta předepisuje tvar JSON. Odpověď, jednotku i citace vybírá model. Každý pokus začíná s prázdným kontextem, jedinou zprávou uživatele a bez nástrojů či doplňujících instrukcí. Použijeme dvě vlákna, kontext 4 096 tokenů, výběr nejpravděpodobnějšího tokenu, semínko 1701 a nejvýše 256 výstupních tokenů.

Zkontrolujeme obě prostředí před spuštěním. Uložíme první pokus menší a poté větší varianty. Dokončíme nejprve menší a pak větší variantu. Každá otázka má jediný pokus. Odpovědi neupravujeme a nevybíráme z nich části. Po přerušení lze pokračovat jen z ověřeného záznamu bez rozpracovaného pokusu. Oba běhy společně vyhodnotíme až po dokončení. Neplatné odpovědi zůstanou v celkovém počtu.

## Jak postup zopakovat

Pro přípravu obou sad stačí Python 3.10 nebo novější. Tyto příkazy nevyžadují přístup k síti ani modely.

~~~sh
python -BS -m experiments.matched.prepare --out runs/matched
python -BS -m unittest -v experiments.matched.test_plan
~~~

Porovnej vypsané otisky s [uloženými hodnotami](planned/pins.json). Obě zadání musí mít stejný obsah jako původní balíček Signal-48. Každý model má vlastní složku a vlastní kontrolní součet přiřazení. [Přesné soubory a postup pro nové odpovědi](README.md) vyžadují samostatně získané váhy. Vydání je neobsahuje. Různé sestavy pro CPU mohou vrátit odlišné odpovědi.
