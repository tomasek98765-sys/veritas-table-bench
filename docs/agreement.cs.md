# Když se oba modely shodnou a oba se mýlí

[English](agreement.md) · [Zkouška bez citovaného řádku](omission.cs.md) · [Připrav nový test](fresh-study.cs.md) · [Ověř odevzdané odpovědi](submissions.md#recompute-a-contribution)

Z 576 otázek o průměrném věku v okresech vrátily Window a GRU 157krát stejné číslo, jednotku i řádek, kde hodnota skutečně byla. Oba modely se 18krát spletly. Dvanáctkrát měly správné číslo a jednotku s chybným zdrojem. Čtyřikrát uvedly jinou hodnotu a dvakrát odpověděly číslem i při chybějícím kódu. Jedna otázka se ptá na Šumperk v roce 2025 a výslovně vylučuje Semily. Oba okresy měly podle zveřejněných údajů průměrný věk 44,2 roku. Oba modely citovaly Semily.

Jde o dva malé jazykové modely trénované na stejných datech. Znovu jsme vyhodnotili uložené první pokusy. Jednotlivé příklady jsme znali už při přípravě rozboru. Ve čtyřech studiích klasifikátorů pracujeme s jinou dvojicí. Výkon obecných asistentů jsme tu neměřili. Tabulkové hodnoty v [Districts](../experiments/districts/README.cs.md) pocházejí od Českého statistického úřadu. Otázky včetně záměrně chybných kódů vytvořil Veritas.

## Zopakuj měření z archivu

Použij důvěryhodnou kopii zdrojového kódu nebo složku **developer** z výzkumného balíčku. Stačí Python 3.10 nebo novější. Každý příkaz potřebuje nový výstup.

~~~sh
python -BS -m experiments.agreement.verify --out runs/paired
python -BS -m experiments.agreement.page --replay runs/paired --lang en --out runs/Agreement.html
~~~

V **runs/Agreement.html** najdeš všechny společné chyby u čísel. Nahoře přepni na češtinu. Otázky i první odpovědi zůstanou v původním jazyce. Soubor **experiments/agreement/DESIGN.md** popisuje pravidla výběru. Vedle něj najdeš **screens.json** s otisky prvního výběru bez klíče. Studie využívá šest z devíti zadání v balíčku. Pro zopakování této fáze spusť ve složce **developer** příkaz **python -BS -m experiments.agreement.screen --packets ../explore/reader-tasks --out runs/keyless**. K příkazu pro ověření přidej **--saved runs/keyless** a zvol novou výstupní složku.

Každá studie má svůj jmenovatel. Všech 24 společných chyb u čísel v sadě Depots se opakuje mezi 72 chybami ve Wordings. V šesti seznamech je 94 různých zadání s takovou chybou. Opakované tabulky, překlady i společný trénink také omezují zobecnění. Výsledky nesčítej. Žádné původní odpovědi jsme neopakovali, neopravovali ani nevyřadili.

## Vyzkoušej dvě veřejná odevzdání

Příklad používá uložené odpovědi klasifikátorů Bayes a Tree ze [studie Territories](territories.cs.md). Žádný model přitom nevolá.

~~~sh
python -BS -m tools.territories --out runs/pilot
python -BS -m tools.agreement --packet runs/pilot/Territories-80.zip --first examples/study/territories/bayes --second examples/study/territories/tree --out runs/screen
python -BS -m tools.agreement_review --task territories-80 --first examples/study/territories/bayes --second examples/study/territories/tree --screen runs/screen --out runs/review
~~~

První krok obnoví zadání pro tuto ukázku. Druhý čte jen balíček zadání a dvě složky s výsledky. Každá obsahuje právě **run.json** a **responses.jsonl**. První výběr ulož odděleně a ještě před odhalením řešení si zvlášť poznamenej otisk souboru **screen.json**. Poslední krok obnoví výběr po bajtech a vyhodnotí oba běhy proti důvěryhodnému klíči. Uložený otisk porovnej s položkou **screen_sha256** v **agreement.json**. Samotný otisk neprokazuje, kdy kdo viděl řešení.

Otevři **runs/review/AGREEMENT.md**. Oba klasifikátory se shodly v 52 rozhodnutích se stejnými citacemi, které prošly kontrolou řádků. V 16 se oba spletly. Všech 10 shod na číslech podložených řádkem bylo správně. Hodnocení omezené na čísla by ostatní chyby přehlédlo. Soubor **agreement.json** uvádí počty podle jazyka a očekávaného rozhodnutí. V **checks.jsonl** jsou kontroly a oba verdikty spojené pomocí veřejného ID otázky bez textu odpovědí.

## Jak číst kontroly

1. **decision_value** vyžaduje stejná platná rozhodnutí. U čísel musí souhlasit přesná desetinná hodnota a jednotka po odstranění okolních mezer. Zdržení se odpovědi ani neplatný pokus neprojdou.
2. **same_citations** navíc vyžaduje stejné množiny citovaných kódů. Teprve tady můžeme mluvit o společné chybě se stejnými důkazy.
3. **row_check** dále požaduje u čísla jediný existující řádek s uvedenou hodnotou a jednotkou, u rozporu dva různé skutečné řádky a u chybějícího údaje žádný. Samo o sobě to nedokládá, že otázka žádala právě tento řádek nebo že údaj chybí.
4. **numeric_row** omezí předchozí výběr na číselné odpovědi. Počet společných chyb vyděl počtem vybraných odpovědí a zvlášť uveď velikost výběru vůči celku. Prázdný výběr nemá určenou chybovost.
5. **one_id** navíc požaduje v otázce jediný odlišný kód z tabulky, který odpovídá citaci. U Districts zůstane 1 chyba v 94 odpovědích. K prověření míří 17 chyb a 46 správných čísel. U Depots zbude všech 24 chyb ve 120 odpovědích. Jediný skutečný kód v otázce může označovat vyloučený řádek.

Pro automatickou kontrolu veřejných běhů přidej k poslednímu příkazu **--fail-on-shared-error row_check**. Další možné hodnoty jsou **same_citations**, **numeric_row** a **one_id**. Příkaz uloží výsledky a vrátí 1 při jakékoli společné chybě podle vybrané kontroly nebo při prázdném výběru. Chybný vstup vrací 2. Úspěch se vztahuje pouze na vybrané otázky. Zvlášť zkontroluj velikost výběru, výkon každého modelu, důkazy a odmítnuté odpovědi.

## Ověř vlastní dvojici

Nejdřív projdi [cvičnou registraci](fresh-study.cs.md) a použij stejný otisk místo **REGISTRATION**. V ukázce odpovídají dvě pevná pravidla. U skutečných běhů zachovej původní pořadí podle plánu a všechny dodatečné kontroly vývojových dat.

~~~sh
python -BS -m tools.agreement --packet runs/registration/reader-1/Reader.zip --first runs/id --second runs/both --out runs/practice-screen
python -BS -m tools.fresh_study score --suite runs/questions --registration runs/registration --sha256 REGISTRATION --run runs/id --run runs/both --agreement-screen runs/practice-screen --out runs/practice-checked
~~~

Otevři **runs/practice-checked/agreement/AGREEMENT.md**. První krok kontroluje stejné podmínky, dvě odlišné deklarované identity, známá nastavení a úplnost souborů. Na zcela shodné odpovědi upozorní. Tyto kontroly nedokážou prokázat nezávislost ani vyloučit nepřiznané další pokusy. Pro neveřejný test je nutné ověřit původní plán. Kontrola veřejných výsledků odmítne nový běh označený jako dosud neviděné zadání.
