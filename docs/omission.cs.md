# Co když citovaný řádek zmizí?

[English](omission.md) · [Společné chyby](agreement.cs.md) · [Původní studie okresů](../experiments/districts/README.cs.md) · [Předání zadání](assignments.cs.md)

**Začni kontrolami, které nepotřebují další dotazy.** V tomto pokusu jsme pomocí 684 nových odpovědí nenašli žádnou původní chybu navíc oproti jednoduchému pravidlu, které vyžaduje jediný kód z tabulky shodný s citací. Náročnější kontrola ušetřila prověřování některých správných odpovědí. U měřidel ale přehlédla dvě chyby. Konečný verdikt opři o zkontrolovaný klíč.

## Dva malé modely, jedna otázka, dvě změny

Vybrali jsme všech 157 číselných shod v Districts a všech 14 v Signal, u kterých se Window a GRU shodly i na citovaném řádku obsahujícím danou hodnotu. Jejich původní chyby jsme už znali. Před získáním nových odpovědí jsme pevně stanovili postup. Obě sady vah zůstaly stejné. Jde o nové odpovědi po změnách v dříve zkoumaných veřejných tabulkách. Výsledky popisují dva malé jazykové modely trénované pro tuto úlohu na stejných datech. Výkon obecných asistentů z nich nelze určit.

1. Odeber citovaný řádek. Pokud byla původní odpověď správná, oba modely by teď měly vrátit stav **unknown**. Potřebný údaj v tabulce chybí.
2. Vrať se k původní tabulce a odeber řádek hned za citovaným. Na konci přejdi k prvnímu řádku. Oba modely mají zopakovat původní hodnotu, jednotku a citaci. Pořadí zbývajících řádků zachovej.
3. Když se kterýkoli model v některé zkoušce odchýlí od očekávání, označ původní odpověď k prověření. Započítej i neplatnou odpověď. Výběr zaznamenej před otevřením klíče. Zvlášť zkontroluj správnou odpověď na každou změněnou tabulku.

## Co jsme zjistili

- **Districts-576** · Kontrola označila 17 z 18 původních chyb i 42 ze 139 správných odpovědí. V 98 ponechaných zůstala jedna chyba. Pravidlo jediného kódu odhalilo stejné chyby se 46 falešnými poplachy. Po 628 nových odpovědích tedy stačilo prověřit o čtyři správné případy méně. U českých otázek kontrola označila pět ze šesti chyb a 14 ze 66 správných odpovědí. U anglických to bylo 12 z 12 a 28 ze 73.
- **Signal-48** · Kontrola označila 2 ze 4 původních chyb a jednu z 10 správných odpovědí. V 11 ponechaných zůstaly dvě chyby. Jediný kód odhalil všechny čtyři se čtyřmi falešnými poplachy. Jedna nová odpověď měla v poli hodnoty text **unknown** místo null. Zachovali jsme ji jako neplatnou. Celkem šlo o 56 odpovědí od dvou modelů na dvě změny každé původní shody.
- **Samotné odebrání souseda** · Ani v jedné studii nevyvolalo varování. Z toho nelze usuzovat na citlivost vůči jiným řádkům nebo rozložení tabulky.

V **docs/demo/Agreement.html** najdeš obě uložené odpovědi pro každou verzi ukázek s Jihlavou a Teplicemi. Při dotazu na Chomutov s vymyšleným kódem oba modely citovaly výslovně vyloučenou Jihlavu. Bez Jihlavy podle očekávání vrátily stav unknown. Bez sousedního řádku zopakovaly původní chybu. Kontrola ji tak přehlédla. U Teplic byla původní odpověď správná. Po odebrání Teplic GRU citoval vyloučený okres a vyvolal falešný poplach.

## Zopakuj výsledek bez připojení

V důvěryhodné kopii zdrojového kódu nebo ve složce **developer** výzkumného balíčku použij Python 3.10 nebo novější. Zvol nové výstupní cesty. Původní zadání pro okresy využívají údaje ČSÚ pod licencí CC BY 4.0. U zadání ponech **experiments/omission/CREDIT.txt** s popisem úprav na 49 řádků. Měřidla jsou smyšlená.

~~~sh
python -IBS experiments/omission/audit_inputs.py
python -BS -m experiments.omission.verify --out runs/omissions
~~~

První příkaz ověří odebrané řádky, kódy, pořadí a úplné znění nových zadání bez použití hodnoticího kódu. Druhý ověří oba balíčky, první odpovědi, záznamy o jejich získání, varování a hodnocení upravených tabulek. Zapíše **OMISSION.md**, **omission.json**, **cases.jsonl** a zdroj dat. K novému vygenerování všech odpovědí přidej **--inference** a použij přesné prostředí s NumPy z [původního pokusu](../experiments/signal48/README.cs.md).

Ve složce **experiments/omission/** najdeš odděleně návrh **DESIGN.md**, pevná zadání ve **frozen/**, první odpovědi v **original/**, varování bez klíče ve **feedback/** a ověřené výsledky v **results/**. Opakování tyto soubory nepřepisuje.

## Vyzkoušej dvě místní pravidla

Příklad používá dvě pevná pravidla a [veřejné územní statistiky](territories.cs.md). Nepotřebuje připojení. Spusť ho v důvěryhodné kopii zdrojů. V dalších příkazech nahraď **RECEIPT**, **FIRST** a **SECOND** třemi otisky SHA-256 v pořadí, v jakém se vypíšou. Otisk záznamu i obou zadání ulož odděleně.

~~~sh
python -BS -m tools.territories --out runs/rows
python -BS -m veritas study example --packet runs/rows/Territories-80.zip --method id --out runs/base-a
python -BS -m veritas study example --packet runs/rows/Territories-80.zip --method both --out runs/base-b
python -BS -m tools.omission plan --base runs/rows/Territories-80.zip runs/base-a runs/base-b --out runs/changes-plan
~~~

Každému příjemci dej jen jeho složku se zadáním, povinný zdroj údajů a samostatně uložený otisk zadání. Mapování si ponech u hodnotitele. Pravidla čtou pouze předloženou otázku a upravenou tabulku. U vlastních modelů zachovej původní nastavení a pořadí a zaznamenej první odpovědi. Navazující test dříve skrytých úloh tady označujeme jako veřejný.

~~~sh
python -BS -m tools.omission check --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT
python -BS -m tools.assigned_example --assignment runs/changes-plan/reader-1 --sha256 FIRST --method id --work runs/changes-a
python -BS -m tools.assigned_example --assignment runs/changes-plan/reader-2 --sha256 SECOND --method both --work runs/changes-b
python -BS -m tools.omission inspect --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT --runs runs/changes-a/collection/submission runs/changes-b/collection/submission --out runs/alerts
~~~

Před hodnocením si zvlášť ulož vypsaný otisk výběru a nahraď jím **FEEDBACK**. Pokud máš vlastní původní zadání, místo **--task territories-80** použij **--suite PATH** s důvěryhodnou složkou řešení.

~~~sh
python -BS -m tools.omission_review --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT --runs runs/changes-a/collection/submission runs/changes-b/collection/submission --feedback runs/alerts --feedback-sha256 FEEDBACK --task territories-80 --out runs/alerts-review
~~~

Z 80 otázek očekávej osm vyhovujících dvojic, dvě změny tabulky na dvojici, shodné odpovědi obou pravidel po změnách a žádnou původní chybu v těchto osmi případech. Upozornění na shodné odpovědi je v pořádku. Když ve výběru žádná chyba není, nelze určit podíl zachycených chyb.

## Omezení

Kontrola předpokládá, že každý řádek má jedinečný kód a jedinečný celý název podle pravidel Veritasu. Nevztahuje se na součty, srovnání nebo opakující se identifikátory. Změna tabulky může změnit správnou odpověď. Varování se týká původní odpovědi a vyžaduje ruční ověření. Pokud by nové odpovědi znamenaly náklady nebo předání citlivých údajů, zůstaň u [kontroly shod bez připojení](agreement.cs.md). Výsledky z různých úloh nesčítej.
