# Jak připravit nové srovnání

[English](fresh-study.md) · [Údaje o modelu](submissions.md#describe-the-reader) · [Kontrola zadání](assignments.cs.md) · [Veřejné výsledky](submissions.md#recompute-a-contribution)

Použij důvěryhodnou kopii zdrojů doplňku a Python 3.10 nebo novější. Postup funguje bez internetu. Nástroj porovná test s dvanácti známými sadami, uloží nastavení před sběrem odpovědí a připraví zvláštní zadání pro každý systém.

Pro již známou veřejnou sadu použij **tools.review_run**. Historické první běhy mají vlastní plány. Tento postup slouží pro nové otázky.

## Zkouška na vlastní tabulce

Připrav soubor **local.csv** v UTF-8 se sloupci **id,label,value,unit** a alespoň třemi různými řádky. Použij jedinečné kódy a názvy, desetinnou tečku a data, která smíš k ukázce použít. První příkaz vytvoří dvojice českých a anglických otázek. Druhý připraví srovnání dvou jednoduchých pravidel.

~~~sh
python -BS -m veritas build --table local.csv --lang paired --out runs/questions
python -BS -m tools.fresh_study plan --suite runs/questions --practice --out runs/registration
~~~

Ulož si vypsanou hodnotu **registration SHA-256** odděleně od výsledné složky. V následujících příkazech nahraď `REGISTRATION` těmito 64 znaky. Součet pokrývá celý plán, kontrolu vstupů, pořadí a obě zadání. Každé zadání má navíc vlastní kontrolní součet, se kterým ho může jeho příjemce [předem prověřit](operator.cs.md).

~~~sh
python -BS -m tools.fresh_study check --suite runs/questions --registration runs/registration --sha256 REGISTRATION
python -BS -m veritas study example --packet runs/registration/reader-1/Reader.zip --method id --out runs/id
python -BS -m veritas study example --packet runs/registration/reader-2/Reader.zip --method both --out runs/both
python -BS -m tools.fresh_study score --suite runs/questions --registration runs/registration --sha256 REGISTRATION --run runs/id --run runs/both --html --out runs/report
~~~

Otevři **runs/report/review.html**. Porovnej **changes.json** a **evidence/reader-1/EVIDENCE.md**. I číslo nalezené v tabulce může být nepodloženou odpovědí. Soubor **junit.xml** eviduje chyby měřených systémů. Při úspěšném ověření zůstanou zachované. Volba **--practice** označuje cvičné měření jako práci se známými daty. Nic nezveřejňuje. Otázky použité při nácviku už pro stejné systémy nevydávej za nové.

## Skutečné měření

Chceš-li porovnat nezávislé čtení s řešením, použij před registrací [offline formulář](key-review.cs.md). Přidáním **--key-review runs/review.json** k příkazu pro registraci vyžádáš úplnou shodu. Soubor **key-review.json** zůstane u hodnotitele. Čtenářům ho nepředávej.

1. Odděl test a řešení od trénování, ladění i ukázek. Ověř licenci. Předem zkontroluj překlady, rozpory, chybějící údaje a citace. Nech řešení překontrolovat nezávislou osobou. Ulož datum a výsledek kontroly, postup měření, verze modelů a revizi hodnoticího kódu.
2. Pro každý systém vyplň [popis](submissions.md#describe-the-reader). Při plánování vynech datum. Doplň přesné verze a známá nastavení. Porovnávané systémy musí mít shodné rozhraní a stejný předchozí kontakt s úlohami. U generativních modelů musí souhlasit i parametry generování. První systém slouží jako základ srovnání. Další vývojová data uveď volbou **--disjoint-from** ve stejném pořadí u všech tří kroků.
3. Pro novou sadu použij následující příkaz. Pokud má každý dotaz v každém jazyce přesně dvě formulace, přidej **--require-wordings 2**. Plán tento požadavek zachová pro kontrolu i vyhodnocení.

~~~sh
python -BS -m tools.fresh_study plan --suite data/new --system readers/a.json --system readers/b.json --disjoint-from data/train --out runs/new
~~~

4. Ještě před sběrem odpovědí ulož kontrolní součet registrace odděleně a ověř jej proti původní sadě. Každému příjemci předej pouze jeho složku **reader-1/** nebo **reader-2/**. Příslušný kontrolní součet zadání doruč odděleně důvěryhodnou cestou. Povinné údaje o zdrojích předej zvlášť. Hodnotitel si ponechá **registration.json**, **plan.json**, **PLAN.md** a zdrojovou sadu s řešením.
5. [Ulož přesné první pokusy](operator.cs.md). Každá otázka začíná s čistým kontextem. Zachovej i nepoužitelné odpovědi a potvrzená selhání. Pokus s nejasným výsledkem neopakuj. Odpovědi neupravuj. Výstup každého systému tvoří pouze **run.json** a **responses.jsonl**. Dodrž původní pořadí systémů.

~~~sh
python -BS -m tools.fresh_study check --suite data/new --registration runs/new --sha256 REGISTRATION --disjoint-from data/train
python -BS -m tools.fresh_study score --suite data/new --registration runs/new --sha256 REGISTRATION --disjoint-from data/train --run runs/a --run runs/b --html --out runs/new-report
~~~

Plán ověř hned po vytvoření i před použitím výsledků. Pro kontrolu odevzdaných souborů bez výpočtu skóre přidej k **check** stejné argumenty **--run**. Při změně záznamu, obsahu testu nebo zadání nástroj skončí s kódem 2. Úspěšný **score** znamená, že vstupy prošly kontrolou a vznikla zpráva. Chyby měřených systémů posuzuj zvlášť.

## Co kontrola překryvu odhalí

Verze 0.3.0 zahrnuje Public-500, Depots-864 a šest jeho formulací, Tables-576 a Territories-80. Doplněk přidává registrované vstupy studií [Signal-48](../experiments/signal48/README.cs.md), [Districts-576](../experiments/districts/README.cs.md), [Filters-756 a Order-1512](filters.cs.md), Beroun-576, Placement-768 a Names-240. U každého nového plánu porovná všechny čtyři vývojové sady, původní seznamy úloh i sedm studií doplňku. Depots a jeho různé formulace se překrývají. Order přebírá řádky i hledané údaje z Filters. Placement přebírá 192 přímých otázek sady Beroun. Names znovu využívá dva zdrojové řádky z Berouna. Původní registrace uchovávají tehdejší rozsah kontroly devíti sad pro Beroun a jedenácti pro Names. U nových plánů se tyto výjimky nedají zvolit. Počty nesčítej. U starší registrace ponech původní kód a zaznamenej tehdejší rozsah kontroly.

Registraci může zastavit i jediná shodná otázka nebo stejný kód a název na řádku či v požadavku. Porovnání sjednocuje rovnocenné zápisy Unicode, velikost písmen a mezery v otázkách a názvech. U kódu zůstává velikost písmen významná. Kontrola zahrnuje i údaje, které byly v minulém testu záměrně nedostupné. Při odmítnutí zůstávají původní data beze změny. Pro opakované měření na známé sadě použij veřejný postup.

Kontrola nerozpozná všechny parafráze, překlady, příbuzné zdroje, obsah trénování ani dřívější přístup k datům mimo zaznamenané studie. Shoda kontrolního součtu sama neprokazuje datum ani původ odpovědí. Tyto okolnosti ověř zvlášť. Pro dřívější měření zůstávají dostupné [původní příkazy](plans.md).
