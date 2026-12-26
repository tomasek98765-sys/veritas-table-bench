# Přebírá odpověď číslo z řádku, který má vynechat?

[English](value-probe.md) · [Kontrola klíče](key-review.cs.md) · [Zadání pro systémy](assignments.cs.md)

Spouštějte příkazy z kořene repozitáře nebo ze složky **developer** z úplného ZIPu v Pythonu 3.10 nebo novějším. Každý parametr `--out` musí ukazovat na novou složku. Ukázka a ověření dříve uložených výsledků fungují bez instalace doplňků, účtu, modelové služby i připojení k internetu.

Na [stejných 96 otázkách](../experiments/values/README.cs.md) jsme vedle dvou pravidel spustili také dva malé jazykové modely. V rozbaleném ZIPu otevřete **explore/Practice.cs.html** pro dvě pravidla nebo **explore/Values-96.cs.html** pro skutečné odpovědi. Měření je veřejný vývojový příklad.

## Začněte příkladem se známou chybou

~~~sh
python -BS -m tools.value_probe demo --out runs/values --inspect cs
~~~

Otevřete **runs/values/report/Inspect.html**. První pravidlo projde ve všech 96 případech. Druhé projde v 80. U každé z osmi čtveřic běžných dotazů cituje správný řádek, ale přebírá číslo z řádku, který mělo vynechat. Rozpory a chybějící názvy vyřeší obě pravidla správně. Tato ukázka testuje software.

Přepněte z **A1** na **B1**. Zvýrazněný řádek otázka v obou případech vylučuje. V A obsahuje stejné číslo jako řádek určený pro porovnání, v B jiné. A2 a B2 opakují příslušnou tabulku pod novými identifikátory dokumentu a požadavku. Každý pokus začíná s čistým kontextem. Správná odpověď se nemění.

## Použijte vlastní tabulku

Uložte CSV v UTF-8 s přesnou hlavičkou podle následujícího [fiktivního vzoru](../examples/value-exercise.csv).

~~~csv
id,label,value,unit
M-11,Alder,12.4,kg
M-22,Birch,12.5,kg
M-33,Cedar,19.1,kg
M-44,Pine,23.0,kg
~~~

- Zvolte aspoň čtyři různé kódy a čtyři různé názvy. U kódů záleží na velikosti písmen. U názvů se nerozlišuje velikost písmen a nadbytečné mezery. Použijte tisknutelné znaky bez mezer na začátku a na konci. Typografické dvojité uvozovky jsou vyhrazené zadání.
- Zapište čísla bez oddělovačů tisíců a exponentů. U záporných čísel použijte znak minus `-`, u desetinných tečku. Ke každému řádku musí existovat jiný se stejnou jednotkou a odlišnou číselnou hodnotou. Pole s čárkou patří v CSV do rovných dvojitých uvozovek.
- Každý zdrojový řádek přidá 24 požadavků na jeden systém. V každém zadání jsou vidět tři řádky. Otázka obsahuje souhlasný kód a název, protichůdné údaje nebo název, který chybí. Výslovně vyloučí další řádek, ve kterém se mění číslo. Obě jazykové verze zachovávají původní názvy. Vzniklé tabulky jsou simulace. Uložte si zdroj, oprávnění k použití, autora a omezení práce s daty.
- Zvolte malou tabulku bez citlivých údajů. Systémy uvidí i upravené hodnoty. Výstupy mohou obsahovat celé CSV, odpovědi, nastavení i klíč. Pracujte v důvěryhodných složkách. Nevkládejte přihlašovací údaje a nevyvážejte chráněná data.

~~~sh
python -BS -m tools.value_probe demo --table local.csv --out runs/practice --inspect cs
~~~

V cíli vznikne kopie CSV a složka **practice-suite** pro budoucí kontrolu překryvů. Každou zkoušku nanečisto počítejte do vývoje. Pro nové měření zvolte odlišné zdrojové údaje ve **fresh.csv**. V dalších krocích používejte **--disjoint-from runs/practice/practice-suite**. Další vývojové sady přidávejte opakováním parametru ve stejném pořadí. Příklady níže předpokládají předchozí zkoušku na **local.csv**.

## Uložte plán ještě před první odpovědí

1. Připravte [kontrolní formulář](key-review.cs.md). Oprávněný kontrolující obdrží pouze **Review.html**. Složka **suite** obsahuje řešení. Zkontrolujte všechny kódy, názvy a překlady. Z hotového formuláře lze uložit **review.json**. Uschovejte si datovaný záznam kontroly. Při vývoji je tato část volitelná.

~~~sh
python -BS -m tools.value_probe prepare --table fresh.csv --lang cs --out runs/review
python -BS -m tools.key_review check --suite runs/review/suite --review review.json --out runs/checked
~~~

2. Pro každý systém vyplňte [vzor nastavení](../examples/study/system.template.json). Při plánování vynechte pole s datem. Popište skutečného poskytovatele, model, verzi, rozhraní, předchozí přístup k datům, nastavení generování a podmínky jediného pokusu. Použijte známé revize i parametry. Pro společné porovnání potřebujete stejný typ systému, rozhraní a předchozí přístup. U generativních modelů také shodné parametry generování. Různé podmínky vyhodnoťte samostatně. Vzorová, trénovací i dříve použitá vývojová data nesmějí být označena jako dosud neviděná.

~~~sh
python -BS -m tools.value_probe plan --table fresh.csv --system a.json --system b.json --key-review review.json --disjoint-from runs/practice/practice-suite --out runs/locked
python -BS -m tools.value_probe check --table fresh.csv --plan runs/locked --sha256 VALUE_DIGEST --disjoint-from runs/practice/practice-suite
~~~

Místo **VALUE_DIGEST** vložte samostatně uložený otisk z řádku **Private value-plan SHA-256**, který vypsal příkaz `plan`. Uschovejte nezměněné CSV i složku hodnotitele. Před sběrem vše ověřte. Bez kontrolujícího vynechte `--key-review review.json` a tuto skutečnost zaznamenejte. Kontrola překryvu zahrnuje známé sady projektu, soukromou studii Decimals a přidané vývojové sady. Při deklaraci `unseen` se ověřuje i překryv s fiktivní ukázkou. Shoda přesných údajů nemůže doložit nezávislé autorství, nepřítomnost v tréninku ani první použití.

3. Obsluha každého systému potřebuje jen příslušný adresář **registration/reader-N/** ze složky **runs/locked**. Uvnitř jsou **Reader.zip** a **assignment.json**. Otisk přidělení předejte zvlášť z důvěryhodného záznamu. Zbytek projektu i výstupy hodnotitele udržujte mimo dosah systémů. Použijte oddělené [prostředí obsluhy](operator.cs.md) a do nastavení doplňte skutečné datum zahájení.

~~~sh
python -BS -m tools.assigned_reader --assignment reader-1 --system a-dated.json --sha256 ASSIGNMENT_DIGEST
~~~

Tato kontrola nevolá žádný model. Za **ASSIGNMENT_DIGEST** dosaďte otisk souboru **assignment.json** daného systému. Soukromý plán a registrace mají jiné otisky. [Sběr odpovědí](assignments.cs.md) propojte s povolenou funkcí pro jediný pokus. Pro každou otázku použijte nový kontext. Uložte první odpovědi doslova, včetně odmítnutí, vypršení času a chybného formátu. Při přerušení nejprve ověřte naposledy zaznamenaný pokus. Nejisté volání neopakujte. Příkazy `plan`, `check` a `score` model nestahují ani nespouštějí.

4. V každém adresáři s výstupem očekávejte **run.json** a **responses.jsonl**. Od obsluhy zpracovávejte jen datové soubory. Cizí kód nespouštějte. Všechny výsledky předejte v plánovaném pořadí.

~~~sh
python -BS -m tools.value_probe score --table fresh.csv --plan runs/locked --sha256 VALUE_DIGEST --disjoint-from runs/practice/practice-suite --run returns/one --run returns/two --inspect cs --out runs/scored
~~~

V **Inspect.html** jsou otázky, obě verze tabulky, první odpovědi a klíč. **observations.json** obsahuje doplňkové součty. Vynecháním `--inspect cs` přeskočíte oba soubory. **VALUES.md** a **value-check.json** obsahují plánované kontroly. **reader-N.jsonl** zachovává všechny čtveřice. V adresáři **standard/** je hlavní výsledek, JUnit XML, seznam případů, kontrola citací a porovnání jazyků.

## Nastavte podmínky pro automatické testy

Ve výchozím stavu program skončí úspěchem, jakmile sestaví platnou zprávu, i když některé odpovědi obsahují chyby. K `demo` nebo `score` lze přidat následující volby. Jakmile nastane zvolená podmínka, program po uložení výsledků vrátí kód 1. Chybný příkaz nebo odmítnutý vstup vrací 2.

| Volba | Kdy test neprojde |
| --- | --- |
| `--require-exact` | Jakákoli nesprávná nebo neplatná odpověď |
| `--fail-on-unsupported` | Platná číselná odpověď při očekávaném rozporu nebo chybějícím názvu |
| `--fail-on-loss` | Obě A projdou a obě B selžou u běžného dotazu, včetně neplatných pokusů |
| `--fail-on-follow` | Navíc ve všech čtyřech odpovědích souhlasí citace požadovaného řádku a číslo přesně odpovídá vynechanému řádku včetně jednotky |
| `--require-stable` | Některý pokus je nepoužitelný nebo se dvě platná opakování uvnitř A či B liší |

Sledování vynechaného čísla je úzká kontrola. Systém může projít všemi běžnými dotazy a současně chybovat u každého chybějícího názvu. Prohlédněte si také přesné skóre a jednotlivé případy. Ze samotného výstupu nelze odvodit vnitřní postup modelu.

## Volitelné místní modely na vývojových datech

Součástí jsou oba původní malé modely a jejich váhy. Pro sběr použijte Python s NumPy 2.3.5. Následující příkazy označují data jako vývojová s předchozím přístupem `public`. Volba `--check` ověří obě prostředí před spuštěním. Za **LOCAL_DIGEST** dosaďte otisk soukromého plánu z prvního příkazu. Cílové složky musí být nové.

~~~sh
python -BS -m tools.value_local plan --table local.csv --out runs/local-plan
python -B -m tools.value_local collect --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --out runs/preflight --check
python -B -m tools.value_local collect --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --out runs/local-returns
python -BS -m tools.value_probe score --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --run runs/local-returns/original/window --run runs/local-returns/original/gru --out runs/local-scores --inspect cs
~~~

Před hodnocením uložte celý záznam pokusů i **first.json**. Tento vývojový postup spouští jen nové běhy. Po nejasném přerušení zastavte práci a zkontrolujte uložené pokusy pomocí [nástroje pro obsluhu](assignments.cs.md).
