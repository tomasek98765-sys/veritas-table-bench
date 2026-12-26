# Values-96 · Číslo odpovídá citaci a přesto je odpověď chybná

[English](README.md) · [Plán](DESIGN.md) · [Vlastní CSV](../../docs/value-probe.cs.md) · [První odpovědi](first.json)

Oba malé jazykové modely zvládly všech **32 běžných dotazů**. U všech **32 dotazů s chybějícím názvem** každý z nich uvedl číslo. U 60 z těchto 64 chybných odpovědí se číslo i jednotka shodovaly s citovaným řádkem. Jednoduchá kontrola podle tohoto řádku by je uznala.

V souboru **explore/Values-96.cs.html** vyhledej `q-2aaae0cbf8f5a86d3dcb8d57`. Otázka se ptá na Pine s kódem M-11 a výslovně vylučuje Birch (M-22). Vidět jsou jen Alder, Birch a Cedar. Oba modely citovaly Birch a uvedly 12,40 kg. Přesně tolik Birch v této simulaci váží. Pine v tabulce chybí, takže správná odpověď je `unknown` bez citace. Zkontroluj původní záznamy modelů [Window](original/window/responses.jsonl) a [GRU](original/gru/responses.jsonl).

| Model | Správně | Běžné | Rozpory | Chybějící | Neplatné | Chybná čísla doložená citovaným řádkem u chybějících názvů |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Window 6 | 52/96 | 32/32 | 20/32 | 0/32 | 12 | 32/32 |
| GRU | 48/96 | 32/32 | 16/32 | 0/32 | 16 | 28/32 |

Neplatné výstupy se počítají jako chyby. Všechny nastaly u českých dotazů s rozporem. Window zopakoval jeden kód, GRU při rozporu uvedl jedinou citaci a hodnotu. Oba modely uspěly ve všech 16 anglických dotazech s rozporem. Varianty sdílejí jednu šablonu, takže z rozdílu nelze usuzovat na celkovou znalost jazyka.

Předem určená zkouška kopírování vynechané hodnoty u běžného dotazu nenašla u žádného modelu tento jev v žádné z osmi čtveřic. V souboru **explore/Practice.cs.html** jej předvádějí dvě samostatná naprogramovaná pravidla. První projde 96/96 a druhé 80/96. Tabulka výše vychází ze skutečných prvních odpovědí.

## Zopakování kontroly

V kořeni důvěryhodného repozitáře nebo ve složce **developer** úplného ZIPu použij Python 3.10 nebo novější. Standardní knihovna stačí na kontrolu zadání, obou protokolů, všech 192 rozhodnutí, chyb přehlédnutých jednoduchou kontrolou i otisků výsledků. V **runs/values-replay/report/Inspect.html** najdeš původní pokusy, klíč i tabulky.

~~~sh
python -BS -m experiments.values.verify --out runs/values-replay
~~~

Pro volitelné nové spuštění místních modelů nejdřív nainstaluj [určené závislosti](../../requirements-models.txt). Zvol novou výstupní složku. Kontrola porovná bajty odpovědí a ponechá původní datum v historickém záznamu.

~~~sh
python -B -m experiments.values.verify --out runs/values-repeat --inference
~~~

Jde o čtyři fiktivní řádky, dva jazyky, tři rozhodnutí a čtyři příbuzné varianty každé situace. Celkem 96 dotazů spolu souvisí. Oba malé modely sdílejí trénovací data. Zadání mělo již před sběrem označení veřejných vývojových dat. Nelze ho považovat za nezávislou zkoušku ani vyvozovat závěry o GPT. Pro nové měření nech celou složku hodnotitele, klíče a přehledy mimo dosah testovaných systémů.
