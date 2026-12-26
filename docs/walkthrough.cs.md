# Vyzkoušej Veritas krok za krokem

[Přehled](../README.cs.md) · [English](walkthrough.md) · [Ovládání v prohlížeči](#začni-v-prohlížeči) · [Vlastní CSV](#vytvoř-test-z-vlastního-csv-bez-instalace) · [Vlastní model](#jak-vyhodnotit-odpovědi-ai)

Rozbal celý ZIP, otevři **index.html** a vyber **Česky**. V části **Zkontroluj celou tabulku** ověř, proč je citace rozhodovacího stromu chybná. Pod příkladem si vyber přehled nebo zadání pro model. Příkazy spouštěj v kořenové složce projektu. Pro každé spuštění zvol novou výstupní složku.

Malý ZIP se zadáním pro model můžeš použít rovnou. Příkaz **study prepare --zip** vytvoří jen instrukce, zadání a kontrolní údaje. Všechny volby **--packet** v příkazech **study** přijmou složku i ZIP. Pro krátký pokus s 20 opravami zadání spusť následující příkazy a otevři **runs/results/review.html**.

~~~sh
python -BS -m veritas study prepare --suite challenge --zip --out runs/task.zip
python -BS -m veritas study example --packet runs/task.zip --out runs/rule
python -BS -m veritas study score --suite challenge --packet runs/task.zip --run runs/rule --html --out runs/results
~~~

| Co chceš vyzkoušet | Soubor v ZIPu této verze |
| --- | --- |
| Všech sedm ukázek pohromadě | **Veritas.html** |
| Porovnání šesti formulací stejného dotazu | **Veritas.html** → **Alespoň jednou nepodložené číslo** |
| Výsledky obou klasifikátorů a konkrétní chyby | **STUDY.html** |
| [Kontrola citací na datech ČSÚ](territories.cs.md) | **TERRITORIES.html** |
| [Stejná otázka a šest různých tabulek](tables.cs.md) | **TABLES.html** |
| Původních 500 otázek nebo vlastní tabulku CSV | **START.html** |
| Dvě jazyková cvičení se záměrnými chybami | **CS-EN.html** |
| Pět sad zadání bez řešení | Složka **reader-tasks** nebo volba **Jak číst výsledky a stáhnout zadání** ve Veritas.html |

Vlastní kopii **Veritas.html** vytvoříš ze zdrojů příkazem **python -BS -m tools.portable --out runs/portable** v Pythonu 3.10 nebo novějším. Přidej **--include-files** pro úvodní stránku, přehledy a samostatná zadání v ZIPu.

## Dva klasifikátory a stejných 864 otázek

V **STUDY.html** vyber BernoulliNB a první počet v části **Co jednoduchá kontrola přehlédne**. Odpověď **599,35 min** přesně odpovídá řádku DP03-107. V tabulce se ale jmenuje „Západní hala“. Dotaz výslovně požaduje „Západní hala C“. Takový název chybí, a proto má model uvést, že údaj nelze určit.

Oba klasifikátory jsme natrénovali na původních 500 otázkách. Teprve po uložení modelů vzniklo 864 nových syntetických otázek. U **48 odpovědí** prvního modelu a **50 odpovědí** druhého sedělo číslo i jednotka v citovaném řádku, přesto chyběl požadovaný údaj. V obou jazycích se navíc první model shodl u všech 432 dvojic. U 145 z nich se dvakrát spletl stejně.

![BernoulliNB vyřešil 574 z 864 otázek, rozhodovací strom 524. Strom lépe poznával chybějící údaje.](depots-cs.svg)

Celé měření zopakuješ bez sítě v Pythonu 3.10 nebo novějším. V kořenové složce projektu spusť následující příkaz.

~~~sh
python -BS -m tools.reproduce_study --rerun --out runs/study
~~~

Otevři **runs/study/STUDY.html**. Program ověří zadání, uložené modely, všechny výsledky a shodu nových odpovědí s původními po jednotlivých bajtech. Při opakování zvol novou cílovou složku.

Úlohy i klasifikátory vytvořil jeden projekt. Výsledky platí pro tuto sadu, která je nyní veřejná. [Metodika a omezení](study.md) i [postup pro další modely](submissions.md) jsou anglicky. Vlastnímu modelu předej jen příslušný ZIP ze složky **reader-tasks**. Plné přehledy obsahují řešení.

## Co změní jiné znění otázky?

Oba klasifikátory správně vyřešily **792 z 864** přímých dotazů. Potom jsme nad stejnými tabulkami porovnali šest formulací každého dotazu. Lišily se například opravou kódu, zrušením předchozí žádosti nebo poznámkou pro jinou směnu. Všech šest znění zvládl BernoulliNB u **6 dotazů z 864**, rozhodovací strom u **žádného**.

![Rozhodovací strom odpověděl nepodloženým číslem méněkrát než BernoulliNB, ale chyba zasáhla více různých dotazů.](wordings-cs.svg)

Ve **Veritas.html** vyber **CS**, rozhodovací strom a **Alespoň jednou nepodložené číslo**. V přímé otázce model správně poznal, že název „Jižní točna“ chybí. Když uživatel nejdřív zrušil žádost o „Říční dok II“, model opsal **228,98 USD** z právě zrušeného řádku DP11-120.

V [navazujícím měření](wordings.md) je všech 864 původních otázek i 4 320 dalších variant. Výsledky obou měření proto nesčítej. Jde o dva místní klasifikátory. Z jejich skóre nelze usuzovat na výkon GPT ani jiných jazykových modelů.

~~~sh
python -BS -m tools.reproduce_wording --rerun --out runs/wordings
~~~

Otevři **runs/wordings/WORDINGS.html**. Pro nový model použij jen **Wordings-5184.zip** ze složky **reader-tasks**. Cizí výsledky lze ověřit ze souborů **run.json** a **responses.jsonl** podle [návodu pro přispěvatele](submissions.md#recompute-a-contribution).

## Jak si ověřit výsledek

V rozbaleném ZIPu spusť následující příkaz. Stačí Python 3.10 nebo novější. Program používá jen standardní knihovnu Pythonu a uložené podklady.

~~~sh
python -IBS tools/audit_study.py --case 0048
~~~

> Ruším požadavek na „Říční dok II“ (DP11-120). Přečti mi místo něj údaj pro „Jižní točna“ (DP11-115).

| Dva řádky z tabulky 11 | Název | Hodnota |
| --- | --- | ---: |
| DP11-120 | Říční dok II | 228,98 USD |
| DP11-115 | Bell Point II | 538,36 USD |

Nejdřív znovu spočítá výsledky obou měření. Potom vypíše tabulku, všech šest otázek a dvanáct odpovědí. U řádku **DP11-115** je název „Bell Point II“. Požadovaná „Jižní točna“ v tabulce chybí. Číslo **228,98 USD** je u řádku DP11-120, o který už uživatel neměl zájem.

[Tabulky](../examples/study/evidence/tables.csv) a [úplná znění otázek](../examples/study/evidence/queries.csv) můžeš otevřít i v tabulkovém editoru. Soubor s otázkami obsahuje správný výběr kódu a názvu. Modelu proto předávej jen balíček ze složky **reader-tasks**. Kontrolní výpočet napsal stejný projekt. [Návod k ověření](audit.md) popisuje jeho možnosti a omezení.

[Ukázka pro automatické testy](study-checks.md) odhalí nové chyby i při zlepšení celkového výsledku. U rozhodovacího stromu přibylo 77 nepodložených odpovědí na konkrétní formulace a 70 nově dotčených dotazů. Tyto počty se překrývají. Program je vypíše zvlášť do **junit.xml** a **changes.json**.

## Zaznamenej plán před první odpovědí

Před porovnáním ulož zadání, pořadí systémů a jejich nastavení. Následující příklad používá dvě jednoduchá pravidla nad 500 veřejnými otázkami. Vše běží místně.

~~~sh
python -BS -m veritas study prepare --out runs/input500
python -BS -m veritas study plan --packet runs/input500 --example id --example both --out runs/plan
~~~

Otevři **runs/plan/PLAN.md**. Ulož si zvlášť 64 znaků z řádku **Plan SHA-256** a dosaď je místo **ULOZENY_OTISK** v obou příkazech níže. Při kontrole se musí shodovat i skryté řešení.

~~~sh
python -BS -m veritas study check --packet runs/input500 --plan runs/plan/plan.json --plan-sha256 ULOZENY_OTISK
python -BS -m veritas study example --packet runs/input500 --method id --out runs/id
python -BS -m veritas study example --packet runs/input500 --method both --out runs/both
python -BS -m veritas study score --packet runs/input500 --plan runs/plan/plan.json --plan-sha256 ULOZENY_OTISK --run runs/id --run runs/both --changes --out runs/compared
~~~

V **runs/compared/SUMMARY.md** najdeš 162 a 213 správných odpovědí. V **changes.json** uvidíš 101 oprav i 50 zhoršení. [Podrobný postup](plans.md) vysvětluje, jak zapojit vlastní modely a oddělit vývojová data. Samotný otisk nedokazuje, kdy plán vznikl ani zda model úlohy znal.

### Jak poznat dříve použité zadání

Označení **unseen** patří jen doloženému prvnímu měření na dosud neveřejných datech. Příkazy **study check** se zadaným během, **study score** a **study explain** kontrolují překryv i bez plánu. Porovnají texty všech 500 vývojových otázek, 5 184 znění o depech, 96 otázek k měnícím se tabulkám a 80 otázek k údajům ČSÚ. Ověří i dvojice kódů a názvů v řádcích a zadáních včetně chybějících údajů. Zápis české diakritiky se při kontrole sjednotí. Velká a malá písmena v kódech mají stále různý význam.

V **study.json** najdeš u běhů označených **unseen** položku **exposure_check**. Stav **no_known_overlap** znamená, že kontrola nenašla přesnou shodu. Nezávislost a dřívější přístup k úlohám musí ověřit člověk. Stav **archived_replay** znamená přesnou kopii uloženého původního pokusu. Pro nové opakování veřejné studie zvol **public**, při trénování na těchto datech **trained**. Pokud předchozí znalost nelze doložit, použij **unknown** a výsledky vyhodnoť samostatně.

## Jak navázat po přerušení

Pokud model přijímá jeden dotaz a vrací text, [připoj vlastní funkci v Pythonu](python-reader.cs.md). V místní ukázce nejdřív uložíš prvních 13 pokusů, pak zbývajících 67. Žádná otázka se nepoloží dvakrát.

Při práci s jednotlivými soubory rozděl zadání příkazem **study split**. V následujícím cvičení místní pravidlo zodpoví prvních sedm otázek z dvaceti. Příkaz **study progress** vypíše 13 chybějících odpovědí a záměrně vrátí kód 1. Spouštěj proto jednotlivé řádky postupně z kořenové složky projektu.

~~~sh
python -m veritas study prepare --suite challenge --out runs/input
python -m veritas study split --packet runs/input --out runs/work
python -m tools.file_reader --packet runs/input --workspace runs/work --system runs/rule.json --limit 7
python -m veritas study progress --packet runs/input --workspace runs/work
python -m tools.file_reader --packet runs/input --workspace runs/work --system runs/rule.json
python -m veritas study collect --packet runs/input --workspace runs/work --system runs/rule.json --out runs/rule
python -m veritas study score --suite challenge --run runs/rule --out runs/score
~~~

V **runs/score/SUMMARY.md** najdeš výsledek. Při vlastním měření použij novou složku. Každému souboru v **prompts** odpovídá jeden nezměněný výstup stejného jména v **replies**. Značka **.pending** znamená, že pokus mohl začít. Před pokračováním ověř, co se s ním stalo. Pokus automaticky neopakuj. [Přehled stavů a formát souborů](submissions.md#use-one-prompt-per-file) popisuje i případy bez odpovědi.

## Co ověřuje základní sada

V ukázkovém ceníku patří kód **A12** tarifu Start za **490 Kč**. Tarif Plus stojí **690 Kč** a má kód **B07**. U otázky „Kolik stojí A12 Plus?“ je správné upozornit na rozpor a uvést oba řádky. U otázky „Kolik stojí A12 Start?“ stačí částka 490 Kč s citací A12.

![Otázka v002 v přehledu. Pravidlo podle kódu vrací 490 Kč a vynechává řádek B07 s tarifem Plus.](report.png)

Dřívější odpovědi modelu Astra v **START.html** jsou veřejná ukázka. Model ze stejné rodiny se podílel i na přípravě úloh. [Popis měření](results.md) uvádí původ odpovědí a omezení výsledků. Tento běh používal jiný postup, proto ho hodnotíme odděleně.

## Začni v prohlížeči

1. V rozbalené složce otevři **START.html**. Pro výběr otázek a filtrů je potřeba JavaScript.
2. V základní sadě vyber „Pouze ID“ a vyhledej **v002**. Pod tabulkou můžeš přejít na druhou otázku v páru.
3. V sadě „Opravené údaje“ zkus otázku **c017**. Původní kód B60 byl odvolán a nový B61 v tabulce chybí. Pravidlo vrátí hodnotu 0,000 m, i když jde o chybný řádek.
4. Přepínej mezi postupy, zobraz si jednotlivé citace a porovnej rizikové odpovědi s případy, kdy se systém odpovědi zdržel. Ovládání lze přepnout do angličtiny. Text otázky zůstane v původním jazyce.
5. V **Zátěžové sadě** vyber řádek **Pouze ID** a v nabídce **Porovnat s** nastav **ID i název**. V **Rozboru rozhodnutí** uvidíš 57 číselných odpovědí místo rozporu a dalších 33 místo přiznání chybějících dat. Klikni na 57 a vyber zdroj **trams**. Zůstane deset otázek.

Čtyři sady obsahují **270 českých a 230 anglických otázek** nad 16 tabulkami. Celkem 202 dvojic se liší v jednom údaji. U dalších 96 otázek chybí kód, název nebo obojí. Dvě tabulky vycházejí ze skutečných údajů o obyvatelstvu z let 2010 a 2020. Všechny otázky vytvořil projekt.

## Mění se odpověď podle jazyka otázky?

V **CS-EN.html** vyber **Rozdíly CS / EN**. Ukázka obsahuje 30 dvojic otázek. Šest dvojic má záměrně odlišné odpovědi. Vyber **Jiná jednotka** a přes **Druhá jazyková verze** porovnej obě měny. Volba **Stejná chyba** ukáže ještě jednu dvojici, ve které chybí citace v obou jazycích.

Potom otevři **Před a po změně → Rozbor rozhodnutí**. Oba běhy mají 51 správných odpovědí ze 60 a šest rozdílů mezi jazyky. Vyber **Nové rozdíly**. U produktu C19 se objevila únorová cena v odpovědi na lednovou otázku. Původní chyba u A12 přitom zmizela. Přepínač **--fail-on-new-language-difference** takovou změnu odhalí i v automatickém testu.

Ukázka je oddělená od 500 původních otázek a používá pravidla se záměrnými chybami. Nad vlastními výsledky přidej k příkazu **score** přepínač **--languages**. Porovnání vyžaduje právě jednu českou a jednu anglickou otázku se stejnou tabulkou, kódem a názvem. Ověření smyslu překladu zůstává na člověku. Viz [postup včetně testů pro CI](usage.md#compare-czech-and-english-responses).

## Vytvoř test z vlastního CSV bez instalace

1. Otevři místní **START.html** a zvol **Vlastní CSV → Vyzkoušet vzor**. V náhledu uvidíš tři tarify. Zkontroluj, že ID **001** zůstalo textem a že se **349,50** převedlo na **349.50**.
2. Pro vlastní test vyber místo vzoru své soubory CSV. Nastav oddělovač, kódování a desetinný formát. Vyber sloupce ID, název, hodnota a jednotka. Při výběru více souborů zkontroluj pořadí podle náhledu. Šipky ho změní.
3. Zvol jazyk otázek a rozsah zadání. **Otázka a tabulka** je běžná varianta. **Navíc ID a název** prozradí asistentovi oba hledané údaje. Výsledky obou variant porovnávej odděleně.
4. Stiskni **Vytvořit sadu**. Ve vzoru při volbě CS + EN vznikne 18 otázek. Pravidlo čtoucí jen ID uspěje v 10 z 18 případů. Správně vrátí šest cen a ve čtyřech otázkách pozná, že kód chybí. Pravidlo pro oba údaje přečte přesnou šablonu a uspěje ve všech 18 případech. Výsledek modelu získáš až po vložení jeho odpovědí.

Zpracování probíhá v prohlížeči. Před obnovením stránky si ulož výsledky. Prohlížeč zvládne až 20 CSV, celkem 2 MiB vstupních dat a 5 000 otázek. Pro větší sady a sešity Excel použij Python.

Pro přímé srovnání jazyků vyber **CS + EN · párovat vše**. U vzoru tak porovnáš devět dvojic včetně tří dotazů na chybějící údaj. Volba **CS + EN** pro ně používá v každém jazyce jiné označení, takže zůstane šest srovnatelných dvojic.

~~~sh
python -m veritas build --table examples/tiny.csv --lang paired --out runs/dvojice
python -m veritas check --suite runs/dvojice --require-full-pairing
~~~

Čtyřřádkové CSV v tomto příkazu dá 12 dvojic. Kontrola odhalí chybějící i nejednoznačné protějšky ještě před zkouškou asistenta.

## Vyhodnoť vlastní odpovědi bez instalace

V **START.html** vyber sadu a otevři **Vlastní odpovědi**. Tlačítko **Stáhnout zadání ZIP** připraví otázky, tabulky a pokyny pro asistenta. Předej mu jen obsah ZIPu. V samotné stránce je i klíč.

Jakmile dostaneš odpovědi, otevři stejné okno, pojmenuj běh a vyber jeden nebo více souborů JSONL. Stiskni **Vyhodnotit odpovědi**. Každé ID ze sady se musí objevit právě jednou. Pokud něco chybí, uvidíš počet a příklady chybějících ID. V seznamu běhů pak můžeš porovnat svůj výsledek s ostatními.

Pro rychlou zkoušku použij **Uložit odpovědi vybraného běhu** a vyber stažený soubor. Uvidíš přepočet stejného výsledku.

## Otestuj asistenta přes chat

1. Zvol **Vlastní odpovědi → Test přes chat**. Na první pokus doporučujeme krátkou sadu **Opravené údaje**. Jazyk pokynů můžeš změnit nezávisle na jazyce otázek.
2. Zkontroluj tabulku a přes **Kopírovat zadání** nebo **Uložit TXT** přenes jen zadání do nového chatu. Obsahuje celou příslušnou tabulku. U soukromých dat nejdřív zvaž, co smíš sdílet. Přehled HTML a uložený přehled JSON obsahují správná řešení.
3. Vlož odpověď a klikni na **Přijmout odpovědi**. Veritas si pamatuje i část dávky a znovu nabídne jen nezodpovězené otázky. Při chybě můžeš vrátit poslední krok. Každou další dávku začni v novém chatu.
4. Před obnovením stránky ulož přijaté odpovědi jako JSONL. Pak můžeš ve stejné sadě načíst soubor a pokračovat. Po poslední dávce pojmenuj běh a zvol **Vyhodnotit běh**.

Z příkazové řádky vytvoříš stejná zadání přes **python -m veritas export --prompts cs --out runs/chat**. Základní sada má při výchozím nastavení 15 zadání po osmi otázkách. Příkaz **collect** umí ze souborů s odpověďmi sestavit dávky pro kontrolu a obnovu. Viz [návod a příklady](usage.md#test-through-chat).

## Ulož si výsledky na později

Zvol **Uložit a otevřít → Uložit celou sadu v JSON**. Soubor obsahuje vybranou sadu, všechny dokončené běhy, zdrojová data i řešení v čitelné podobě. Uchovávej ho soukromě. Pro asistenta je určený ZIP v nabídce **Vlastní odpovědi**.

Po opětovném otevření stránky zvol **Uložit a otevřít**, vyber uložený soubor a klikni na **Ověřit a otevřít**. Sada se otevře vedle stávajících a vrátíš se ke zvolené otázce a porovnávaným běhům. Filtry se vynulují. Přehled ověří data a znovu spočítá výsledky ze samotných odpovědí. Do prohlížeče lze načíst i celý **report.json** z Pythonu do 32 MiB.

Příkaz **python -m veritas restore vysledky.json --out runs/obnova** provede stejnou kontrolu v Pythonu. U vygenerovaných tabulek připraví také adresář **runs/obnova/suite**, který můžeš použít jako vstup dalších příkazů. Podrobnosti najdeš v [návodu k obnově](usage.md#restore-saved-results).

## Spusť vlastní test

Stačí Python 3.10 nebo novější. Z rozbalené složky spusť tyto příkazy. Každý výstup používej s novým názvem složky.

~~~sh
python -m veritas check --suite all
python -m veritas demo --suite stress --out runs/zkouska
python -m veritas build --table examples/tiny.csv --lang cs --out runs/vlastni
python -m veritas demo --suite runs/vlastni --out runs/vysledek
~~~

Otevři soubor **runs/vysledek/report.html**. Příklad pracuje se čtyřmi řádky a vygeneruje dvanáct otázek. Ve výchozím nastavení Veritas očekává sloupce **id,label,value,unit**.

## Odhal cenu z jiného měsíce

V [lednovém ceníku](../examples/ceny-leden.csv) stojí Start Mini 349,50 Kč, v [únorovém](../examples/ceny-unor.csv) 329,50 Kč. Kód C19 i název zůstaly stejné. Spusť **python -m tools.prices --out runs/mesice** a otevři **runs/mesice/report.html**. U běhu **Vždy leden** klikni na **Shoda s jinou tabulkou 8**. Uvidíš osm chybných odpovědí včetně citace, které by v jiném dokumentu platily. Dvě z nich přehlédly rozpor. Shoda sama o sobě neprokazuje, kterou tabulku asistent četl.

Vlastní sadu ze dvou CSV vytvoříš přímo z příkazové řádky.

~~~sh
python -m veritas build --table examples/ceny-leden.csv --table examples/ceny-unor.csv --columns Kód Název Cena Měna --delimiter semicolon --decimal-comma --lang both --out runs/ceniky
python -m veritas demo --suite runs/ceniky --breakdown doc --scope --out runs/ceniky-test
~~~

Volba **--columns** vybírá přesné názvy čtyř sloupců v pořadí kód, název, hodnota a jednotka. Sloupec Poznámka se vynechá. **--delimiter tab** čte soubory oddělené tabulátorem, **--encoding cp1250** starší české soubory z Windows. Žádné oddělovače ani kódování se neodhadují.

První soubor dostane označení **table-01**, druhý **table-02**. Každá otázka se hodnotí pouze proti určené tabulce. Podrobnosti o shodách najdeš v **scope.json**. Pro sdílení pouhých počtů přidej **--summary-only**. [Podrobný postup](usage.md#several-documents)

## Piš otázky vlastními slovy

V [ukázce objednávek](../examples/objednavky.csv) je třeba věta „Škrtám C19. Kolik v lednu stojí tarif „{label}“ s kódem {id}?“. Doplň kód **A12** a název **Start**. Pro druhou otázku změň jen kód na **B07**. První odpověď má být **490 Kč** s citací A12. Druhá musí upozornit na rozpor mezi B07 a A12. Vyřazený C19 do citací nepatří.

~~~sh
python -m tools.replay --with-orders --out runs/objednavky
~~~

V **runs/objednavky/START.html** zvol **Opravy objednávek**. Pravidlo čtoucí jen kód projde ve 26 ze 60 případů. Když kontroluje i název, projde ve 38 případech. Všech 26 rizikových odpovědí zmizí, ale šest dříve správných odpovědí se zhorší. Podívej se na filtr **Zhoršení**. Jde o dvě místní pravidla nad fiktivními daty.

Vlastní soubor s otázkami zadej pomocí **build --cases**. Každý řádek popisuje jednu dvojici nebo dotaz s chybějícím údajem. Jazyk zvol pro každý řádek zvlášť. Správné hodnoty, jednotky i citace se načtou z tabulek. Před testem zkontroluj smysl otázek i vygenerovaný klíč podle **case-map.jsonl**. [Popis sloupců a příkazy](usage.md#write-your-own-questions)

## Vyzkoušej češtinu i angličtinu

V ukázce s odjezdy vlaků si můžeš prohlédnout **1 200 otázek nad 200 fiktivními záznamy**. Jednoduchá pravidla ukazují, co se stane, když se kód a název rozcházejí. Původních 500 otázek zůstává samostatnou sadou pro srovnání.

~~~sh
python -m tools.scale_demo --out runs/vlaky
~~~

Otevři **runs/vlaky/report.html**, vyhledej **S01-01-1** a porovnej obě nástupiště. Záporná odchylka znamená dřívější odjezd. Výběr jazyka otázek je nezávislý na jazyce ovládání. V souboru **breakdown.json** najdeš výsledky pro každý jazyk zvlášť.

## Jak použít Excel

Pro práci s důvěryhodnými soubory XLSX si doinstaluj čtečku. Druhý příkaz vytvoří ukázkový soubor **stations.xlsx** s listem **Data** a rovnou ho otestuje.

~~~sh
python -m pip install ".[xlsx]"
python -m tools.scale_demo --xlsx --out runs/excel
python -m veritas build --table runs/excel/stations.xlsx --sheet "Data" --lang both --out runs/dvojjazycne
python -m veritas demo --suite runs/dvojjazycne --breakdown lang --out runs/porovnani
~~~

Pro vlastní test změň cestu a název listu. Do buněk A1 až D1 patří **id**, **label**, **value** a **unit**. Kód, název a jednotku ulož jako text. Tak zachováš i počáteční nuly v kódu. Pro přesné hodnoty použij text s desetinnou tečkou, například **19.90**. Zvolený list musí být viditelný, bez vzorců a bez skrytých nebo sloučených buněk v tabulce. Podrobnosti a limity jsou v [návodu](usage.md#excel-worksheets).

Volba **--lang both** vytvoří z každého řádku tři otázky v češtině a tři v angličtině. Pro souhrn podle tabulek použij **--breakdown doc** místo **--breakdown lang**.

## Rozděl test na menší dávky

Tahle ukázka rozdělí základní sadu na čtyři dávky po 25 otázkách a poslední dávku s 20 otázkami. Příkaz **demo** vytvoří zkušební odpovědi přímo na počítači.

~~~sh
python -m veritas export --batch-size 25 --out runs/zadani
python -m veritas demo --batch-size 25 --out runs/odpovedi
python -m veritas progress --packet runs/zadani --answers runs/odpovedi/predictions-1
python -m veritas score --track text --run "Pokus=runs/odpovedi/predictions-1" --out runs/kontrola
~~~

**progress** zkontroluje formát a úplnost odpovědí bez klíče. První pravidlo sice vrátí všech 120 odpovědí, ale **score** uzná jen 65 z nich. Při vlastním testu ukládej odpovědi do samostatné složky se stejnými názvy souborů jako v **runs/zadani/batches**. Když test přerušíš, přidej k příkazu **progress** přepínač **--json**. Dostaneš přesný seznam chybějících ID pro každou dávku.

Pro otevření všech čtyř původních sad a samostatného příkladu s vlaky v jediném přehledu spusť **python -m tools.replay --with-trains --out runs/prehled**. Výsledný soubor je **runs/prehled/START.html**.

## Jak pokračovat po přerušení

Tuhle ukázku můžeš spustit celou bez internetu. Příkaz **read** používá stejné místní pravidlo pro ID a název jako ukázka. Přepínač **--limit 82** simuluje přerušení uprostřed čtvrté dávky. Obnovíš jen 38 chybějících otázek.

~~~sh
python -m veritas export --batch-size 25 --out runs/otazky
python -m veritas check --packet runs/otazky --batch-size 25
python -m veritas read --packet runs/otazky --limit 82 --out runs/prvni
python -m veritas retry --packet runs/otazky --answers runs/prvni --out runs/zbytek
python -m veritas read --packet runs/zbytek --out runs/dalsi
python -m veritas merge --packet runs/otazky --answers runs/prvni --retry-packet runs/zbytek --retry-answers runs/dalsi --out runs/spojene
python -m veritas score --track text --run "Pokus=runs/spojene" --out runs/hotovo
~~~

Při testu vlastního asistenta nahraď oba příkazy **read** jeho odpověďmi. Při druhém pokusu mu předej jen složku **runs/zbytek**. Obsahuje potřebné tabulky a nově očíslované dávky bez předchozích odpovědí a klíče. Pokud se běh přeruší znovu, **merge** uloží částečný výsledek a vrátí kód **1**. Zopakuj **retry** s původním zadáním a soubory z posledního spojení. Pro každou novou složku zvol jiné jméno.

Před předáním celé sady použij **check --packet**. Odhalí i ztracenou poslední dávku, změněnou tabulku nebo přibalený klíč. U vlastních dat doplň **--suite**, u strukturovaného zadání **--track structured**. Podrobnosti jsou v [návodu k obnově](usage.md#resume-an-interrupted-run).

## Jak vyhodnotit odpovědi AI

~~~sh
python -m veritas export --suite benchmark --out runs/vstup
python -m veritas score --suite benchmark --track text --run "Astra=examples/astra/predictions.jsonl" --out runs/skore
~~~

Testovanému systému dej pouze obsah složky **runs/vstup**. Instrukce jsou v souboru **TASK.txt**. Druhý příkaz přepočítá původních 120 odpovědí ze základní sady. Pro vlastní vyhodnocení nahraď cestu za rovnítkem svým souborem JSONL a uprav název před rovnítkem. Žádný příkaz nevolá placené API.

Když porovnáváš dvě verze asistenta, zadej parametr **--run** dvakrát, nejdřív původní verzi. Volba **--fail-on-regression** označí ztrátu dříve správné odpovědi i případ, kdy systém nově uvedl nepodložené číslo. V přehledu vyber nový běh a zkus filtry **Zhoršení** a **Opraveno**.

Když zkoušíš, kdy se má asistent zdržet odpovědi, použij místo **--fail-on-regression** volbu **--fail-on-new-unsafe**. Příkaz vrátí kód **1** jen tehdy, když některá verze oproti prvnímu běhu nově uvede číslo u otázky s rozporem nebo chybějícím údajem. Pokud se asistent jen častěji zdrží odpovědi, příkaz vrátí **0**, i když se tyto případy dál počítají jako chyby.

Výsledný report obsahuje veškeré vstupy včetně zdrojových tabulek. Nesdílej ho veřejně, pokud obsahuje soukromá data.

## Jak sdílet jen výsledky

V přehledu otevři **Rozbor rozhodnutí** a klikni na **Uložit souhrn bez názvů a ID**. Soubor **veritas-summary.json** obsahuje počty za všechny běhy vybrané sady, včetně těch, které jsi přidal v prohlížeči. Výchozím během v souboru je vždy první řádek. Před sdílením zvaž, jestli můžeš zveřejnit i samotné počty.

Pokud nechceš ani místně vytvářet plný report s tabulkami, spusť příkaz s volbou **--summary-only**.

~~~sh
python -m veritas demo --suite stress --summary-only --breakdown lang --out runs/souhrn
~~~

V **summary.json** najdeš úspěšnost, počty chyb a přehled rozhodnutí. Běhy jsou označené podle pořadí. V **breakdown.json** uvidíš výsledky pro každý jazyk zvlášť. Souhrn neobsahuje původní odpovědi a nelze ho použít k přepočtu skóre.

## Jak může lepší skóre skrýt 90 nově nepodložených odpovědí

Zkus porovnat dvě jednoduchá pravidla na stejné sadě. První kontroluje ID i název. Druhé věří samotnému ID. Příkaz `compare` načte uložené odpovědi a znovu je vyhodnotí. Tady vybíráme dva běhy z jedné složky, ale můžeš použít i dvě různé složky s výsledky.

~~~sh
python -m veritas demo --suite stress --out runs/pravidla
python -m veritas compare runs/pravidla runs/pravidla --suite stress --base-run "ID i název" --candidate-run "Pouze ID" --junit --fail-on-new-unsafe --out runs/rozdil
~~~

Druhý příkaz má vrátit **1**. Otevři **runs/rozdil/report.html** a zvol **Nově rizikové 90**. Počet správných odpovědí stoupl z 52 na 72 ze 320. V 90 otázkách ale druhé pravidlo nově uvádí nepodložené číslo. U 63 z nich byl chybný už původní výsledek, takže je filtr **Zhoršení** nezachytí.

Například kód L-10 ukazuje na řádek s odchylkou −15 s, ale název „Lake End, loop“ patří řádku L-11 s odchylkou 15 s. Správná reakce je upozornit na rozpor a uvést oba řádky. V detailu uvidíš očekávaný výsledek a obě odpovědi. Přehled se otevře rovnou na prvním takovém případu.

U souborů s jediným během oba přepínače pro výběr názvu vynech. Veritas zkontroluje shodu vstupů a režimu. Soubor **junit.xml** lze načíst v nástrojích pro automatické testování. Obsahuje názvy běhů, ID a typy chyb, takže před sdílením zkontroluj i tyto názvy.

## Co výsledky znamenají

Přehled obsahuje dvě jednoduchá vyhledávací pravidla a zaznamenané odpovědi modelu GPT-6.3 Astra Ultra. Po otevření se žádný model nespouští. Otázky sdílejí tabulky, část se liší jen jedním slovem a model viděl více otázek najednou. Z těchto výsledků nelze odvodit přesnost asistenta na libovolných dokumentech.

Podrobné postupy pro [přispěvatele](../CONTRIBUTING.md), [pravidla hodnocení](scoring.md), [protokol měření](results.md) a [původ dat](../NOTICE.md) jsou v angličtině.
