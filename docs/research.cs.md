# Veritas Table Bench 1.7.0 · Studie bez připojení

[English](research.md) · [Districts-576](../experiments/districts/README.cs.md) · [Signal-48](../experiments/signal48/README.cs.md) · [Dvojice Qwen2.5](../experiments/matched/README.cs.md)

## Places-72

[Přehrát rozpor](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a12#cs) · [Výsledky a původní odpovědi](../experiments/places/RESULTS.cs.md) · [Ověřit archiv](../experiments/places/README.md#česky) · [Rozbor podle skupin](review.cs.md)

Pro obě obce jménem Aurora udává americký Census Bureau stejný odhad počtu obyvatel pro rok 2025. Citace přesto musí rozlišit Minnesotu a Texas. Tři místní modely dostaly stejných 72 českých a anglických otázek s původním pokynem a s připomenutím pravidel. Připomenutí zvýšilo počet správných odpovědí z **53/216 na 58/216**. Osm dvojic se zlepšilo a tři se zhoršily. Qwen3 4B i tabulka Ward ztratily v součtu po jednom bodu. U tří dvojic se nově započítalo nepodložené číslo. Ve dvou z nich se číslo objevilo už u A pod chybným ID otázky. Podle předem stanoveného pravidla ponecháváme A. U 72 případů s rozporem nezískal v těchto konfiguracích ani jeden pokyn jediný bod.

[Přehraj si český příklad](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09#cs), ve kterém se výsledek zlepšil. Qwen3 8B v obou případech odpověděl 1 643 obyvatel. U [pokynu A](../experiments/places/original/L/journal.jsonl#L82) citoval Minnesotu i Texas. U [pokynu B](../experiments/places/original/L/journal.jsonl#L142) citoval pouze [požadovaný řádek pro Minnesotu](../experiments/places/reference.jsonl#L41). Při kontrole samotného čísla by prošly obě odpovědi.

## Anchor-72 II

[Přehrát porovnání](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=cs#cs) · [Výsledky a kontrola](../experiments/anchor/RESULTS.cs.md) · [Vlastní pokyny A/B](prompt-trials.cs.md)

Porovnej původní pokyn s připomínkou ID a pravidel pro citace. Pět místních modelů odpovídalo na dotazy ke třem novým smyšleným tabulkám v češtině a angličtině. V přehledu odliš 360 dvojic celé studie od 12 dvojic vybraných podle modelu, tabulky a jazyka.

[Přerušená první série](../experiments/anchor/interrupted/README.md) má vlastní záznam. Žádné její odpovědi se do druhé série nezapočítaly.

## Relay-48

[Otevři pět zaznamenaných modelů](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs#cs) · [Doklady a přepočet](../experiments/relay/RESULTS.cs.md)

Čtyři smyšlené řádky stačí na 12 otázek. Otoč pořadí řádků, změň znění otázky nebo použij obě změny. U stejného případu můžeš přepínat mezi češtinou a angličtinou. Pět konfigurací poskytlo 480 prvních odpovědí. Varianty sdílejí zdrojové řádky, proto jde o opakovaná pozorování.

## Otevři si ukázku

Zkus [tři otázky](demo/FirstSteps.cs.html) bez instalace. Každá nabízí tři odpovědi. Ověř si správný řádek, rozpor a chybějící údaj. Když nemáš JavaScript, otevři vysvětlení pod otázkou. Pokračuj [vlastní tabulkou](lab.cs.md), [kontrolou odevzdaných souborů](returns.cs.md) nebo [ověřením balíčku](compatibility.cs.md).

Stáhni [Districts-576.html](demo/Districts-576.html) a otevři soubor v prohlížeči. Na GitHubu vyber **Download raw file**. Přepni na češtinu. Změň rok z 2024 na 2025, ponech větu o vynechání Chebu a porovnej kódy řádků. Hledaný a citovaný okres teď mají rozdílný věk. Do stránky můžeš vložit také vlastní odpověď v JSON a rovnou ji ověřit.

[Signal-48.html](demo/Signal-48.html) ukazuje, jak na změny formulace reagovaly dva místně trénované jazykové modely. [Agreement.html](demo/Agreement.html) ukazuje, kolik správných odpovědí vyřadí filtry společných chyb v šesti studiích. [Ověř vlastní odpovědi](agreement.cs.md) nebo prozkoumej [684 odpovědí po odebrání řádku](omission.cs.md). [Filters.html](demo/Filters.html) porovná znění otázky s názvem nebo kódem na začátku nad stejnými 54 řádky. [Vyzkoušej měření na CSV](filters.cs.md). [Beroun.html](demo/Beroun.html) ukáže 28 rozdílů mezi modely se stejným skóre. Můžeš také vybrat správný rok a sloupec pro 153 obyvatel. [Names.html](demo/Names.html) ti dá vyřešit rozpor mezi dvěma z pěti obcí jménem Olešná. Pak si můžeš prohlédnout původní odpovědi. Všech šest stránek funguje bez připojení a obsahuje řešení. K ovládání Districts, Filters, Beroun a Names potřebuješ běžný prohlížeč se zapnutým JavaScriptem. Některé mobilní prohlížeče dokumentů ukážou jen náhled. Úvodní nabídka a návody fungují i s vypnutými skripty.

## Jediný soubor ke stažení

Stáhni [**Veritas-1.7.0.zip**](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) a rozbal celou složku. Otevři **index.cs.html** pro češtinu nebo **index.html** pro angličtinu. Automatický archiv zdrojů z GitHubu má ukázky ve složce **docs/demo/**. Hotový balíček navíc obsahuje oba rozcestníky, interaktivní přehledy a [původní verzi](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0).

| Co chceš udělat | Co otevřít ve výzkumném ZIPu |
| --- | --- |
| Cvičení nebo vlastní CSV ve 14 jazycích | **languages/Veritas-Languages.html** · Otázky a výsledky původních studií zůstávají v jazycích měření. |
| Prověřit citaci ve skutečné tabulce | **languages/Veritas-Languages.html** → **Test AI** → **Places-72**. Zvol **Ukázat rozpor se stejnou hodnotou**. |
| Porovnat pět místních modelů | **languages/Veritas-Languages.html** → **Test AI** → **Relay-48**. Vyber ukazatel, klikni na sloupec grafu a porovnej různé varianty stejné otázky. |
| Přehrát chybu v citaci u hodnoty 99,32 kPa | **languages/Veritas-Languages.html** → **Přehrát chybu AI** · Začni u s09 nebo s10 a pak porovnej s18, s01 a s02. K dispozici je všech 48 otázek. Příkazy najdeš v **developer/docs/replay-case.cs.md**. |
| Tři cvičné otázky | **explore/FirstSteps.cs.html** |
| [Porovnat dvě pravidla nebo systémy](lab.cs.md) | **Lab.py** · **guides/lab.cs.html** |
| [Ověřit předání](returns.cs.md) | **share/Veritas-Return.pyz** · **guides/returns.cs.html** |
| [Zkontrolovat překryv nové sady](overlap.cs.md) | **overlap/Veritas-Overlap.pyz** · **overlap/comparisons.tsv** |
| [Porovnat dva běhy na stejných dvojicích](paired-review.cs.md) | **explore/Pairs.cs.html** · **pairs/paired.json** |
| [Vyzkoušet vlastní CSV](value-probe.cs.md) | **guides/value-probe.cs.html** · **explore/Practice.cs.html** pro dvě naprogramovaná pravidla |
| [Prohlédnout měření na vývojových datech](../experiments/values/README.cs.md) | **explore/Values-96.cs.html** · **values/audit.json** · Spusť `python -BS -m experiments.values.verify --out runs/values-replay` odděleně od devíti původních přehledů. |
| Prohlédnout původní odpovědi | **index.cs.html** → **Prohlédnout obě odpovědi** |
| [Rozlišit dvě stejnojmenné obce](../experiments/names/README.cs.md) | **explore/Names.cs.html** · **evidence/names/** |
| [Ověřit citovaný rok](../experiments/cells/README.cs.md) nebo [porovnat pořadí vět](../experiments/placement/README.cs.md) | **explore/Beroun.cs.html** · **evidence/beroun/** · **evidence/placement/** |
| [Porovnat nároky na citace](criteria.cs.md) | **audit/criteria/SUMMARY.md** a **developer/docs/demo/criteria.cs.svg** |
| Prověřit společné chyby | **explore/Agreement.cs.html** · **evidence/agreement/** |
| Ověřit přínos odebrání řádku | **guides/omission.cs.html** · **evidence/omission/** |
| Otevřít čtyři studie klasifikátorů | **classifiers.cs.html** |
| Vyzkoušet vlastní tabulku | **explore/START.html** → **Vlastní CSV** |
| [Posoudit otázky bez řešení](key-review.cs.md) | **explore/Review.cs.html** · **guides/key-review.cs.html** |
| Vybrat veřejné zadání | **explore/reader-tasks/REQUESTS.txt** a jeden z dvanácti ZIPů |
| Najít jednotlivé verdikty | **evidence/districts/** nebo **evidence/signal48/** → **review.html** |
| Připravit nový test | **guides/fresh-study.cs.html** |
| Porovnat pořadí slov nebo vynechat jednu obec | **explore/Filters.cs.html** · **guides/filters.cs.html** |
| Načíst uložené odpovědi bez odesílání požadavků | **guides/batch-responses.cs.html** |
| Nainstalovat 1.7.0 nebo ověřit původní verzi | Pro aktuální příkazový řádek použij **share/veritas_table_bench-1.7.0-py3-none-any.whl**. Vedle najdeš wheel 0.3.0 a v **audit/** původní ZIP. |

U souboru **Names-240.zip** uchovej [**CREDIT-NAMES.txt**](../experiments/names/CREDIT.txt). U souborů **Beroun-576.zip** a **Placement-768.zip** uchovej [**CREDIT-BEROUN.txt**](../experiments/cells/CREDIT.txt). Obě studie pracují se stejnými 12 obcemi. U souborů **Filters-756.zip** a **Order-1512.zip** ponech [**CREDIT-MUNICIPALITIES.txt**](../experiments/filters/CREDIT.txt). Obě studie pracují se stejnými 55 řádky. U balíčku **Districts-576.zip** ponech **CREDIT.txt**. [Popis dat](../experiments/districts/CREDIT.txt) uvádí obě vydání statistik ČSÚ, výběr 100 hodnot a provedené úpravy. Pilot Territories má [vlastní popis zdroje](../examples/study/territories/README.md). Modelu nepředávej celý balíček, zdrojový kód, výsledné zprávy ani řešení.

## Jak zkontrolovat důvěryhodnou kopii

Nejdřív porovnej SHA-256 archivu s odděleně uloženým záznamem. Samotná shoda kontrolního součtu neprokazuje původ. Zvol krátkou cestu k rozbalené složce, zejména ve Windows. Následující příkazy začínají v hlavní složce a vystačí s Pythonem 3.10 nebo novějším. Pro každý běh použij nové výstupní cesty.

~~~sh
cd developer
python -BS -m tools.recheck --collection --report check.json
~~~

Příkaz zkontroluje všechny soubory ze seznamu. V dočasné složce obnoví 188 souborů výsledků a dvanáct souborů s ukázkami v češtině a angličtině. Všech 200 porovná s balíčkem včetně rozboru společných chyb v šesti překrývajících se studiích. Odhalí i upravený výsledek se stejně upraveným seznamem kontrolních součtů. Pokud máš samostatně uložený otisk souboru **SHA256SUMS**, přidej `--manifest-sha256 HEX`. K rychlé kontrole souborů stačí v hlavní složce spustit `python -IBS verify.py`. Soubory mimo seznam se nekontrolují.

V důvěryhodné **kopii zdrojového kódu** stačí `python -BS -m tools.recheck`. Ověří se původní vstupy, první odpovědi, verdikty a šest samostatných ukázek. Volbou `--report check.json` po úspěšné kontrole uložíš záznam do nového souboru. Pokaždé použij volný název. Shodný údaj **reconstruction_sha256** znamená, že vzniklo stejných 200 souborů bez ohledu na kompresi ZIPu. Počítá se ze seřazeného seznamu kontrolních součtů a relativních cest. Samotný ZIP má vlastní otisk.

Při úspěšné kontrole zůstanou zachované chyby modelů včetně selhání zapsaných v JUnit. Záznam uvádí celkem 9 636 odpovědí neuronových modelů v Signal (96), Districts (1 152), po odebrání řádku (684), ve Filters (1 512), Order (3 024), Beroun (1 152), Placement (1 536) a Names (480). Zvlášť uvádí 4 848 kontrol deterministickými pravidly. Rozbor společných chyb používá dřívější odpovědi. Ve výchozím nastavení je proto **regenerated_replies** nula. K opětovnému spuštění obou malých místních modelů použij `python -B -m tools.recheck --inference` v [původním výpočetním prostředí](../experiments/signal48/MODELS.md). Zopakování slouží ke kontrole existujících výsledků. Nezávislé hodnocení vykazuj zvlášť.

[Dodatečný rozbor citací](criteria.cs.md) je samostatný. Přepočítej ho příkazem `python -BS -m experiments.criteria --out runs/criteria` a porovnej vzniklý soubor **SHA256SUMS** s **audit/criteria/SHA256SUMS**. Rozbor využívá původní první pokusy.

V [ukázce Signal-48](replay-case.cs.md) můžeš procházet další dvě měření na stejných veřejných otázkách. Jejich první odpovědi se ukládají zvlášť a nezapočítávají se do výše uvedených 9 636 odpovědí. Obě měření ověříš bez stahování modelů. Příkazy spusť ve složce **developer/** nebo v hlavní složce zdrojového kódu.

~~~sh
python -BS -m experiments.constrained.verify
python -BS -m experiments.matched.verify
~~~

Zvlášť lze příkazem `python -BS -m experiments.size_pair.verify` ověřit [93 dochovaných odpovědí Qwen3](../experiments/size_pair/README.cs.md). Měření se přerušilo u jednoho pokusu a jeho výsledek neznáme. Tato dvojice nemá skóre a do přehrávače nevstupuje.

## Jak sestavit balíček ze zdrojů

Použij čistou kopii repozitáře Git a oba [původní soubory 0.3.0](collection.md#rebuild-from-the-companion-git-checkout) vlož do **../frozen/**. Oba jsou v úplném balíčku pod **audit/** a **share/**. V prostředí pro sestavení předem nainstaluj pip, setuptools 77.0.3 nebo novější a wheel. Nástroj pracuje bez připojení, kontroluje původní soubory a sestaví všech devět přehledů. Tato kopie zdrojového kódu sestavuje aplikaci i panel ve verzi 1.7.0. Údaj o verzi v plánech, záznamech sběru a výsledcích označuje původní hodnoticí postup 0.3.0.

~~~sh
python -B -m tools.public_release --baseline ../frozen --out runs/release
~~~

Ve výstupu najdeš celý ZIP, malý vícejazyčný ZIP, samostatný panel HTML, wheel a **SHA256SUMS**. Nástroj ZIP znovu otevře, porovná obsah každého souboru se zdrojem a ověří čerstvě rozbalenou kopii. **BUILD.txt** uvádí revizi zdrojů. **STUDIES.txt** uvádí původní soubory a kontrolní součty plánů. Při různých verzích kompresní knihovny se mohou ZIPy lišit. Porovnej také jednotlivé soubory a použité prostředí.

Pro obnovu samostatných ukázek a porovnání s **docs/demo/** spusť ze zdrojové složky následující příkazy. Další testy najdeš ve [vývojářském návodu](../DEVELOPMENT.md).

~~~sh
python -BS -m experiments.districts.page --lang en --out runs/Districts-576.html
python -BS -m experiments.signal48.page --language en --out runs/Signal-48.html
python -BS -m experiments.agreement.verify --out runs/paired
python -BS -m experiments.agreement.page --replay runs/paired --lang en --out runs/Agreement.html
python -BS -m experiments.omission.verify --out runs/omissions
python -BS -m experiments.filters.page --lang en --out runs/Filters.html
python -BS -m experiments.filters.verify --out runs/check-filters
python -BS -m experiments.order.verify --out runs/check-order
python -BS -m experiments.cells.verify --out runs/check-beroun
python -BS -m experiments.placement.verify --out runs/check-placement
python -BS -m experiments.placement.page --lang en --out runs/Beroun.html
python -BS -m experiments.names.verify --out runs/check-names
python -BS -m experiments.names.page --lang cs --out runs/Names.cs.html
python -BS -m unittest tests.test_research tests.test_agreement tests.test_omission tests.test_filtered_tables experiments.filters.test_page
~~~

Volitelná kontrola rozložení vyžaduje nainstalovaný Playwright a Chromium. Příkazu **python -B -m tools.research_layout --root CESTA** předej rozbalenou složku. Kontrola ověřuje rozložení nabídek, návodů, společných chyb a prohlížeče dvojic v paměti. Způsob, jakým dané zařízení otevírá místní soubory, je potřeba ověřit zvlášť. Kontrola nepoužívá účet ani webový server.
