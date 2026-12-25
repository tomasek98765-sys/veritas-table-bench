# Jak každé čtečce předat vlastní ověřené zadání

[English](assignments.md) · [Návod pro obsluhu](operator.cs.md) · [Plán měření](plans.md) · [Návrh kontroly](assignment-design.md)

Hodnotitel kontroluje nastavení čtečky při odevzdání výsledků. Tento postup porovná nastavení nahlášené obsluhou s uloženým plánem **ještě před prvním voláním**. Zastaví také pokus o pokračování pod jiným plánem nebo na jiné pozici, i kdyby všechny otázky zůstaly stejné.

Jde o doplněk k Veritasu 0.3.0. Zachovává původní ZIP s úlohou, způsob sběru i formát výsledků. Úplné zdroje a archiv hodnotitele obsahují řešení. Obsluze patří pouze malý ZIP **operator** a vlastní zadání.

## Místní zkouška

Stačí Python 3.10 nebo novější a důvěryhodná kopie zdrojů s tímto doplňkem. Vyzkoušíš dvě jednoduchá pravidla nad veřejným českým pilotem. Žádný jazykový model se zde neměří. Zkouška nepotřebuje další knihovny, síť ani přihlášení.

~~~sh
python -BS -m tools.package_operator --out runs/kits
python -BS -m tools.territories --out runs/pilot
python -BS -m veritas study plan --suite runs/pilot/suite --packet runs/pilot/Territories-80.zip --disjoint-from all --example both --example id --out runs/planned
~~~

Pro nejkratší ukázku rozbal **runs/kits/Veritas-0.3.0-reader-demo.zip** do samostatné složky a v ní spusť `python -BS -m tools.assignment_demo --cs`. Program uloží sedm pokusů, ověří stav a dokončí zbývajících 73. Pouze u této pevné ukázky je očekávaný otisk přibalený. ZIP neobsahuje řešení. Výsledek slouží jako příklad formátu pro odevzdání.

Pro zkoušku obou čteček zůstaň ve složce hodnotitele. Před sběrem si odděleně zaznamenej **otisk plánu**. Pro tento konkrétní příklad ve verzi 0.3.0 vychází `872ec3aba9f2d568e51975a84757bf0974152484efab7cbb2206f055cdebfcfe`. V příkazech nahraď `PLAN_DIGEST` zaznamenaným otiskem.

~~~sh
python -BS -m tools.assign --suite runs/pilot/suite --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --reader 1 --out runs/first
python -BS -m tools.assign --suite runs/pilot/suite --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --reader 2 --out runs/second
~~~

V obou složkách je **Reader.zip** a **assignment.json**. Úlohy se shodují, otisky zadání se liší. Každé zadání obsahuje jen popis vybrané čtečky, pozici číslovanou od jedničky, počet dotazů, verzi, protokol a kontrolní otisky. Níže použij místo `FIRST_DIGEST` a `SECOND_DIGEST` příslušné **otisky zadání** vypsané nástrojem **tools.assign**. Otisky plánu, **requests.jsonl** a **Reader.zip** mají každý jiný účel.

~~~sh
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --check
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --work runs/one --limit 7
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --work runs/one --resume
python -BS -m tools.assigned_example --method id --assignment runs/second --sha256 SECOND_DIGEST --work runs/two
python -BS -m veritas study score --suite runs/pilot/suite --packet runs/pilot/Territories-80.zip --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --run runs/one/collection/submission --run runs/two/collection/submission --html --out runs/evaluated
~~~

Otevři **runs/evaluated/review.html**. Pravidlo podle kódu a názvu má správně **32/80** a uvedlo **0/48** nepodložených čísel. Pravidlo pouze podle kódu má **16/80** správně a **16/48** nepodložených čísel. Obě se 48krát zdržela odpovědi. Výsledky cvičných pravidel ověřují postup sběru a přenosu. Uváděj je odděleně od dvou trénovaných klasifikátorů z [původního pilotu](territories.cs.md).

**Vyzkoušej chybu bez rizika.** Pouze v příkazu s `--check` změň `--method both` na `--method id`. Program skončí s kódem 2 ještě před sběrem. Pokud při vyhodnocení prohodíš pořadí hotových běhů, kontrola je odmítne ještě před zápisem skóre.

## Jak připravit měření pro další vývojáře

1. Připrav prověřenou [úlohu](submissions.md#choose-a-task) nebo oddělenou neveřejnou sadu. Před sběrem urči metriku, čtečky, jejich pořadí a dřívější přístup k datům. Ověř licenci a nezávislost. Se všemi pěti přiloženými úlohami zacházej jako s veřejnými. Všech 864 původních dotazů z Depots se opakuje ve Wordings. Výsledky nesčítej.
2. Každé `--example` nahraď volbou `--system` se zkontrolovaným [popisem systému](submissions.md#describe-the-reader). Otisk plánu zaznamenej na důvěryhodném místě. Plán, kód hodnotitele, správné odpovědi, stažené ukázky i soukromé záznamy ponech u hodnotitele. Při předání i vyhodnocení zachovej `--suite`, všechny volby `--disjoint-from` a případnou hodnotu `--require-wordings`. Pro Wordings použij `--require-wordings 6`. U samotné vývojové sady zvol `--suite all` a vynech porovnávání s ní samotnou.
3. Pro každou čtečku vytvoř nástrojem **tools.assign** samostatnou složku. Obsluze předej její dva datové soubory a nezávisle také otisk zadání. Použij prověřený kód z **Veritas-0.3.0-operator.zip**. Neobsahuje žádnou úlohu. [Návod pro obsluhu](operator.cs.md) popisuje skutečné nastavení, funkci pro jednu zprávu i zotavení po přerušení. U nových dat ověř práva a případné povinné citace předej zvlášť beze změny zadání pro model.
4. Od každé čtečky převezmi jen **run.json** a **responses.jsonl** do samostatné složky. Nespouštěj cizí příspěvky jako kód. Pro **study check** nebo **study score** použij původní úlohu, složky všech čteček v pořadí podle plánu, původní plán a samostatně zaznamenaný otisk. V **study.json** ověř shodu plánu a pole **expected_digest_supplied**. Před přijetím veřejného výsledku proveď i [kontrolu příspěvku](submissions.md#submit-for-review).
5. Použitý program a jeho nastavení ověř zvlášť. Kontrola porovnává zaznamenané údaje a bajty souborů. Datum, otisk ani úspěšné přehrání nedokážou, kdo model skutečně provozoval, co viděl při tréninku, zda měl oprávnění, kolik učinil pokusů ani kdy plán vznikl. Před sdílením zkontroluj citlivé údaje. Při nutné změně nastavení uchovej původní záznam a naplánuj nový běh.
