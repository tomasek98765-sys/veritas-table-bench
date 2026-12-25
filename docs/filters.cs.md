# Chybějící řádky a pořadí slov

[English](filters.md) · [Připrav nový test](fresh-study.cs.md) · [Ověř příspěvek](submissions.md#recompute-a-contribution)

## Vyzkoušej tabulku jedním příkazem

Spusť Python 3.10 nebo novější ve zdrojovém adresáři nebo v rozbalené složce **developer**. Vyber novou výstupní složku. Stačí standardní knihovna, dvě jednoduchá vyhledávací pravidla a čtyři řádky z přiložené tabulky.

~~~sh
python -BS -m tools.filtered_tables --table examples/tiny.csv --demo --out runs/views
~~~

Otevři **runs/views/demo/review.html**. První pravidlo hledá podle kódu a u 56 otázek vrátí 24 čísel bez opory v datech. Druhé ověřuje i název a tady uspěje 56krát. V **demo/id/FILTERS.md** najdeš porovnání, v **demo/id/view-pairs.jsonl** jednotlivé dvojice rozhodnutí. Neúspěchy v **demo/junit.xml** jsou součástí ukázky.

Pro srovnání obou pořadí slov nad stejnou tabulkou zopakuj pokus v další složce.

~~~sh
python -BS -m tools.filtered_tables --table examples/tiny.csv --orders --demo --out runs/orders
~~~

Prohlédni si **runs/orders/demo/id/ORDER.md**. První pravidlo uspěje v 64 ze 112 případů, druhé ve 112 ze 112. Na těchto datech nemá prohození slov na pravidla vliv. Sloupce s úspěchem pouze v prvním či druhém znění odhalí i změny, které by se v součtu vyrušily. Pravidla čtou přesný text zadání a mohou selhat u nejednoznačného jazyka.

## Dva pokusy se skutečnými řádky

V balíčku otevři **explore/Filters.cs.html**. Ve zdrojích otevři **docs/demo/Filters.html** a zvol CS. Nahoře přepínej mezi dvěma pokusy. Jazyk rozhraní a jazyk otázky se volí zvlášť. Pro kontrolu hodnocení rozbal uloženou odpověď nebo celé zadání.

**Filters-756.** ČSÚ zveřejnil počty obyvatel k 1. 1. 2025. Z jedné stránky jsme převzali 55 obcí a vždy jednu vynechali. V anglické ukázce zmizí název Hulice, ale kód 529745 dál patří Hvězdonicím. Window uvede 343 obyvatel. Číslo i kód jsou skutečné. Pokud však v tabulce chybí Hulice, správná odpověď je „nelze určit“ bez citací. Kontrola čísla v citovaném řádku chybu přehlédne.

**Order-1512.** První pokus vedl k navazujícímu měření nad stejnými případy. Prohoď celé části otázky s názvem a kódem. Tabulka, pokyny i slova zůstávají uvnitř dvojice stejné. Změní se ID požadavku. Z 54 anglických dotazů, ve kterých chybí jen název, Window zvládne 45 s názvem na začátku a 1 s kódem na začátku. Zhorší se ve 44 dvojicích, nezlepší se v žádné. GRU zvládne 54 a 52. V češtině oba zvládnou všech 54 v obou pořadích. Skupinu jsme vybrali až podle prvního pokusu. S jazykem se mění i instrukce, takže vliv samotného jazyka z výsledků neurčíš.

| Správně včetně citací | Window | GRU | Pravidlo kód i název |
| --- | ---: | ---: | ---: |
| Filters-756 | 701/756 | 754/756 | 756/756 |
| Order-1512 | 1439/1512 | 1504/1512 | 1512/1512 |

Oba malé neuronové modely se učily na 500 vývojových zadáních. Běží místně a vždy vybírají nejpravděpodobnější další token. První odpovědi obsahují i chybný JSON a opakované citace. Pravidla slouží jako samostatná kontrola. Případy sdílejí řádky a zadání, takže výsledky obou studií nesčítej. Navazující test používá známé případy. Měření nezahrnuje obecné asistenty ani nezávislý externí test.

## Co přehlédne kontrola bez citací?

Tento dodatečný rozbor jsme zvolili až po prohlédnutí výsledků. Zachovej původní kontrolu zápisu JSON, ID požadavku, rozhodnutí, hodnoty a jednotky. Vynech pouze celé pole citací. Do obou hodnocení započítej každý pokus. Takto přesně vymezená kontrola slouží k diagnostice.

~~~sh
python -EBS -m tools.review_run --task order-1512 --submission experiments/order/original/window --evidence --out runs/order-evidence
~~~

Otevři **runs/order-evidence/EVIDENCE.md**. Window by uspěl v 1 481 z 1 512 případů místo 1 439. Všech 42 dodatečně uznaných odpovědí je neplatných. U 32 správných rozhodnutí „nelze určit“ a 10 správně rozpoznaných rozporů se v citaci opakuje stejný kód. Zbývajících 30 neplatných odpovědí neprojde ani mírnější kontrolou. U GRU přibude šest uznaných odpovědí. Kontrolnímu pravidlu žádná nepřibude.

U 54 anglických dotazů s chybějícím názvem a kódem na začátku by kontrola bez citací uznala **33 z 54** odpovědí modelu Window. Úplná kontrola uznala **1 z 54**. Zbylých 32 obsahuje dvakrát stejný kód. Původní záznamy i tuto podskupinu ověříš příkazem **python -BS -m unittest tests.test_citation_gap**. Volba **--fail-on-citation-gap** vrátí po uložení zprávy návratový kód 1, pokud by navíc prošla alespoň jedna odpověď.

## Přepočítej výsledky z prvních odpovědí

~~~sh
python -BS -m experiments.filters.verify --out runs/check-views
python -BS -m experiments.order.verify --out runs/check-order
~~~

Každý příkaz obnoví zadání, zkontroluje záznamy o běhu, přepočítá všechny výsledky a nezávisle ověří součty dvojic. Ve výstupu otevři **window/** nebo **gru/**, případně **models/review.html**. V **experiments/filters/** a **experiments/order/** najdeš odpovídající **DESIGN.md**, **frozen/plan.json** a **original/**. S předepsanými verzemi výpočetních knihoven můžeš nahradit **-BS** za **-B** a přidat **--inference** pro opakování generování.

Při opakování přilož k oběma ZIPům se zadáním **experiments/filters/CREDIT.txt**. V balíčku se stejný soubor jmenuje **CREDIT-MUNICIPALITIES.txt**. Uvádí zdroj ČSÚ i naše úpravy podle CC BY 4.0. Do modelu patří jen samotná zadání. Povolený příspěvek se dvěma soubory ověř přes **tools.review_run --task filters-756** nebo **--task order-1512**. Původní běh Filters zůstává pod původním plánem. Nový příspěvek na známé sadě nelze vydávat za test na dosud neviděných datech.

## Zaregistruj vlastní párové porovnání

Připrav samostatný soubor **local.csv** v UTF-8 se sloupci **id,label,value,unit**. Použij alespoň čtyři různé kódy a názvy. Sousední dvojice se střídají na jednom místě v tabulce. Následující řádek slouží jako stálá kontrola. U sudého počtu řádků se na konci přejde zpět na první. Při pěti řádcích je pátý pouze kontrolní nebo doprovodný. Před měřením ověř otázky, jednoznačnost, překlady, řešení i oprávnění k použití každého řádku.

~~~sh
python -BS -m tools.filtered_tables --table local.csv --orders --out runs/input
python -BS -m tools.fresh_study plan --suite runs/input/suite --require-wordings 2 --system readers/a.json --system readers/b.json --out runs/plan
~~~

Podle [návodu k registraci](fresh-study.cs.md) připrav skutečné popisy modelů, ulož kontrolní součet, ověř předchozí znalost dat a zaznamenej první odpovědi. Zpracovatelům neposílej **suite/**, zdrojovou tabulku ani **factors.json**. Z viditelných řádků napříč dotazy v **Reader.zip** lze sestavit i celou zdrojovou tabulku. Použij pouze data, k nimž máš oprávnění. Místo **REGISTRATION** níže zadej uložený kontrolní součet.

~~~sh
python -BS -m tools.fresh_study score --suite runs/input/suite --registration runs/plan --sha256 REGISTRATION --run runs/a --run runs/b --filtered-table local.csv --html --out runs/result
~~~

Vyhodnocení obnoví páry z CSV a ověří otázky i řešení před zápisem do **evidence/reader-1/ORDER.md** a do zprávy pro druhý model. Při zkoušce chybějících řádků s původním zněním vynech **--orders** i **--require-wordings 2**. Pro každý model pak otevři **FILTERS.md** ve složce s výsledky. Cvičení nebo známou sadu drž odděleně od nového testu na dosud neviděných datech.
