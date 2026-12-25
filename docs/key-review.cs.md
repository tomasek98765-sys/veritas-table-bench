# Jak zkontrolovat řešení před sběrem odpovědí

[English](key-review.md) · [Příprava nového měření](fresh-study.cs.md) · [Pokyny pro obsluhu](operator.cs.md)

I řešení, které projde kontrolou, se může řídit nesprávnou částí otázky. Představ si zadání „Vynech Západ (W42). Přečti Východ (X20).“ V tabulce je pouze Východ. Pokud autor omylem zapíše do řešení Západ, automatická kontrola potvrdí, že Západ chybí. Druhý čtenář výběrem Východu chybu odhalí. Test **tests/test_key_review.py** opakuje tento cvičný příklad i případ, kdy dvě různá čtení vedou k témuž závěru o chybějících datech.

## Zkouška v prohlížeči

V rozbaleném balíčku otevři **explore/Review.cs.html** v aktuálním prohlížeči s povoleným JavaScriptem. Cvičný formulář čerpá jen z otázek a tabulek v zadání [Signal-48](../experiments/signal48/README.cs.md). Rozhraní můžeš kdykoli přepnout. Jazyk otázky se nezmění. Jde o známé příklady. Cvičení se nepočítá jako nezávislý posudek.

1. Zvol jeden řádek, rozpor nebo chybějící údaj. Opiš platný kód a celý název přesně podle otázky. Vynech údaje, které zadání výslovně vylučuje. Klepnutím na údaj v tabulce ho zkopíruješ. Zkontroluj, že je takto zapsaný i v otázce.
2. Pokud oba údaje ukazují na jeden řádek, zaškrtni ho. Pokud ukazují na různé řádky, zaškrtni oba. Chybí-li kterýkoli údaj v tabulce, neoznačuj žádný řádek. Při nejasném zadání či podezření na chybu překladu nebo zdroje zvol výhradu. Uloží se bez kódu, názvu a citací.
3. Ulož rozhodnutí. Výběrem čísla otázky můžeš své záznamy opravit. Stránka odpovědi neznámkuje. Před zavřením stáhni JSON. V nově otevřeném stejném formuláři můžeš načíst i rozpracovaný soubor. Neměň jeho obsah ani formátování. Hlavně na mobilu zkontroluj, že se soubor opravdu uložil. Pokud stažení nefunguje, volba **Ukázat JSON** umožní text zkopírovat.

První příkaz připraví stejné cvičení z důvěryhodné kopie zdrojů. Pokud si chceš výsledek porovnat, ulož stažený soubor jako **runs/practice.json** a spusť druhý příkaz. Použij Python 3.10 nebo novější ve složce **developer** či v kořeni zdrojů. Při každém opakování zvol novou výstupní cestu.

~~~sh
python -BS -m tools.key_review prepare --packet experiments/signal48/frozen/Signal-48.zip --out runs/Practice.html
python -BS -m tools.key_review check --suite experiments/signal48/frozen/suite --review runs/practice.json --out runs/practice-check
~~~

## Nezávislé posouzení nových otázek

Připrav vlastní **local.csv** s právem použití, bez citlivých údajů, s aspoň třemi různými řádky a sloupci **id,label,value,unit**. Pokud už máš sadu pro hodnotitele, první příkaz vynech a všude nahraď **runs/questions** cestou k ní. Řešení i odpovědi modelů uchovej odděleně.

~~~sh
python -BS -m veritas build --table local.csv --lang paired --out runs/questions
python -BS -m veritas study prepare --suite runs/questions --zip --out runs/Reader.zip
python -BS -m tools.key_review prepare --packet runs/Reader.zip --out runs/Review.html
~~~

Ulož si odděleně vypsané otisky zadání a HTML. Pokud už máš ověřený otisk zadání, přidej k poslednímu příkazu **--requests-sha256** a tento otisk. Pro české rozhraní doplň **--lang cs**. Formulář obsahuje celé otázky a všechny viditelné řádky. Nezávislému odborníkovi předej jen ověřené HTML a povinné údaje o zdrojích. Umožni mu zkontrolovat i původní zdroj v souladu s licencí. Zbytek projektu zůstane oddělený. Modelu nikdy nepředávej formulář, posudek ani celý ZIP se zadáním.

Převezmi původní stažený soubor soukromou cestou. Odděleně zaznamenej nezávislost posuzovatele, rozsah, ověření zdrojů a datum. Stránka nemá přihlášení, server, automatické ukládání ani volné komentáře. Otisky spojují soubor se zadáním. Samy neprokazují totožnost ani nezávislost posuzovatele.

## Soukromé porovnání s řešením

~~~sh
python -BS -m tools.key_review check --suite runs/questions --review runs/review.json --out runs/checked
~~~

- Kód **0** znamená shodu všech kódů, názvů, rozhodnutí a citovaných řádků. Přepis údajů z původní publikace ověř zvlášť.
- Kód **1** označuje chybějící rozhodnutí, výhradu, rozdíl nebo nesoulad výběru řádků. **REVIEW.md** shrnuje zjištění. Podle identifikátorů z **issues.jsonl** vyhledej otázky v **requests.jsonl** uvnitř vlastního ZIPu se zadáním. Soubor **review.json** obsahuje počty a otisky. Příznaky se mohou překrývat.
- Kód **2** značí vadný soubor, jiné zadání nebo jinou chybu vstupu. Kontrola odmítne cizí balíček, opakované klíče i řádky mimo tabulku.

Před sběrem odpovědí vyřeš rozdíly podle původního zdroje. Zachovej předchozí verzi. Změny otázky, tabulky nebo řešení vyžadují nové uložení a samostatné posouzení. Posuzovateli nenapovídej očekávaný výsledek. Nevyřešené případy před uzavřením sady přiznej nebo vyřaď.

## Jak posudek spojit s registrací

Tento nácvik použije dvě veřejná pravidla vyhledávání na vlastní oddělené tabulce. Registrace také odmítá překryv se známými úlohami. Přibalený soubor **examples/tiny.csv** se s nimi překrývá. Použij nové řádky.

~~~sh
python -BS -m tools.fresh_study plan --suite runs/questions --key-review runs/review.json --practice --out runs/registration
~~~

Při skutečném měření přidej tutéž volbu **--key-review** k [příkazu pro registraci](fresh-study.cs.md) se skutečnými popisy systémů. Volba je nepovinná. Pokud ji použiješ, nevyřešené případy zastaví registraci před vydáním zadání. Soubor **key-review.json** a jeho kontrolní součet zůstanou jen u hodnotitele. Otisk registrace si ulož zvlášť a před sběrem i vyhodnocením ho ověř. Samotný soubor ani úspěšná kontrola nedokládají účast člověka.
