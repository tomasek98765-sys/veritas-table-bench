# Veritas Table Bench

[English](README.md) · [Vlastní měření](docs/fresh-study.cs.md) · [Návod](docs/walkthrough.cs.md) · [Přispívání](CONTRIBUTING.md)

**Odpovídá citovaný řádek na otázku?** Veritas ověří rozhodnutí, hodnotu, jednotku i přesné zdrojové řádky. V češtině a angličtině zkouší opravy zadání, rozpory a chybějící údaje.

**1.0.0** · **[Stáhnout celý ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.zip)** · [Samostatné HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/veritas_table_bench-1.0.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/SHA256SUMS)

Rozbal **Veritas-1.0.0.zip** a otevři **index.cs.html** nebo anglické **index.html**. Zvol **Zkusit tři otázky**. Dostaneš tabulku se čtyřmi řádky, kde dva mají stejnou hodnotu. Další příklad ukáže rozpor a poslední se zeptá na chybějící název. Stačí prohlížeč.

Na GitHubu vyber odkaz **Stáhnout celý ZIP** výše. Automatický **Source code (zip)** obsahuje zdrojové soubory. Pro samotné cvičení stačí [stáhnout stránku se třemi otázkami](docs/demo/FirstSteps.cs.html) pomocí **Download raw file**.

## Co odhalí kontrola citací

![Oba modely uvedly pro Sokolov správný věk 43,2 roku, ale citovaly Cheb. Zveřejněné hodnoty jsou stejné.](docs/demo/overview.cs.png)

Ve 192 otázkách nad skutečnými [údaji ČSÚ](experiments/districts/CREDIT.txt) měly dva malé místně trénované modely **40** a **20** správných hodnot s chybnými citacemi. Kontrola čísla a jednotky by všechny tyto chyby přehlédla. [Prohlédni si první odpovědi a zopakuj měření](experiments/districts/README.cs.md).

## Zkus porovnání bez API

Ve složce s **Lab.py** spusť s Pythonem 3.10 nebo novějším následující příkaz.

~~~sh
python -IBS Lab.py practice --out trial --lang cs
~~~

Otevři **trial/result/index.cs.html**. Obě pravidla zvládnou 8 z 8 běžných dotazů. Když přidáš rozpory a chybějící údaje, pravidlo kontrolující jen kód získá **12/24**, druhé pravidlo **24/24**. U všech 12 chyb je přitom v citovaném řádku správně opsané číslo. Tady porovnáváme dvě pravidla. Výsledky modelů jsou ve studiích níže.

[Použít vlastní CSV nebo pokračovat po přerušení](docs/lab.cs.md) · [Ověřit odevzdané odpovědi](docs/returns.cs.md) · [Zkontrolovat verzi a soubory](docs/compatibility.cs.md)

<details>
<summary>Další výsledky, návody a verze 0.3.0</summary>

**[Zkontroluj překryv před měřením](docs/overlap.cs.md)** · Ve 12 veřejných sadách je 11 680 požadavků a 10 816 různých zadání. Porovnej novou sadu bez řešení. Vyzkoušej dvě záměrné kopie, které samotná kontrola ID neodhalí.

**[Najdi chyby skryté za lepším skóre](docs/paired-review.cs.md)** · Model GRU měl na stejných 576 dotazech o 31 správných odpovědí víc než Window 6. Zároveň chyboval u 32 dříve správných odpovědí a nově uvedl 42 nepodložených čísel. Konkrétní případy jsou v **explore/Pairs.cs.html**.

**[Vyzkoušej vlastní CSV](docs/value-probe.cs.md)** · Změň údaj, který má model vynechat. V [příkladu se čtyřmi řádky](experiments/values/README.cs.md) uspěly oba modely u 32/32 běžných dotazů a u 0/32 dotazů s chybějícím názvem. Kontrola čísla a jednotky proti citovanému řádku by přehlédla 60 ze 64 těchto chyb.

**[Zkontroluj odpovědi bez klíče](docs/queue.cs.md)** · Na dvou modelech si ověř, kdy se vyplatí začít nejistými odpověďmi a kdy řazení podle ID zachytí víc chyb.

**Pro stávající uživatele** · [Verze 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0) zůstává ke stažení. Hodnoticí postup zůstal ve verzi 0.3.0, takže zachovává shodu s původními plány a výsledky.

[Ukázka Districts-576](docs/demo/Districts-576.html) · [První kroky](docs/research.cs.md) · [Kontrola uložené dávky](docs/batch-responses.cs.md)

</details>

## Vyzkoušej si Veritas

Na GitHubu u souboru HTML vyber **Download raw file** a staženou stránku otevři v prohlížeči. Přepni na češtinu. Ukázky fungují bez připojení a obsahují řešení.

| Co máš k dispozici | Kde začít |
| --- | --- |
| [Districts-576](docs/demo/Districts-576.html) | Přepni rok, vypni větu o vynechání okresu nebo zkontroluj vlastní odpověď nad tabulkou s 50 okresy. |
| [Řádky a pořadí slov](docs/demo/Filters.html) | Z 54 anglických dotazů s chybějícím názvem zvládl Window **45 s názvem na začátku a 1 s kódem na začátku**. [Ověř obě odpovědi nebo vyzkoušej vlastní CSV](docs/filters.cs.md). |
| [Jak citace mění výsledek](docs/criteria.cs.md) | GRU zvládl o 31 případů Districts víc. Bez kontroly citací by naopak prošly o tři odpovědi víc modelu Window. Prohlédni si všech osm srovnání. |
| [Společné chyby](docs/demo/Agreement.html) | V Districts se oba modely shodly na čísle i odpovídajícím řádku 157krát. **18krát se oba spletly.** [Ověř vlastní dvojici odpovědí](docs/agreement.cs.md). |
| [Signal-48](docs/demo/Signal-48.html) | Porovnej první odpovědi u 24 dvojic otázek o měřidlech. [Postup a omezení](experiments/signal48/README.cs.md) |
| [Stejné skóre, jiné chyby](docs/demo/Beroun.html) | Porovnej [28 rozdílných výsledků](experiments/placement/README.cs.md) nebo prozkoumej [citaci z Chrustenic](experiments/cells/README.cs.md). |
| [Pět obcí jménem Olešná](docs/demo/Names.html) | Který řádek bys citoval? Porovnej [první odpovědi a pravidla](experiments/names/README.cs.md) u 240 otázek. |
| Ověření výsledků | V hlavní složce zdrojů spusť `python -BS -m tools.recheck`. [Přepočítáš hodnocení](docs/research.cs.md#jak-zkontrolovat-důvěryhodnou-kopii) pro 9 636 odpovědí neuronových modelů a 4 848 samostatných kontrol pravidly bez připojení k modelu. |
| Celý balíček pro práci bez připojení | V rozbaleném ZIPu otevři **index.cs.html**. Ve složce **explore/reader-tasks/** je dvanáct sad zadání bez řešení. |
| Zdrojový kód | Otevři **START.html** s 500 českými a anglickými otázkami. Pět původních sad a jejich přehled pro práci bez internetu sestavíš příkazem níže. |
| Vlastní tabulku | V **START.html** nebo **Veritas.html** vyber **Vlastní CSV → Vyzkoušet vzor**. [Jak použít Excel](docs/walkthrough.cs.md#jak-použít-excel) |

~~~sh
python -BS -m tools.portable --include-files --out runs/demo
~~~

Otevři **runs/demo/index.html** a vyber **Česky**. Příkaz spusť v kořenové složce projektu v Pythonu 3.10 nebo novějším. Výstupní složka musí být nová. Nepotřebuješ účet, připojení k modelu ani další balíčky.

[Kontrola stažených souborů](docs/downloads.md#jak-ověřit-stažený-soubor) · [Sestavení úplného ZIPu](CONTRIBUTING.md#build-the-download-locally) · [Licence MIT](LICENSE)

[Posuď otázky bez řešení](docs/key-review.cs.md) · [Připrav nový test](docs/fresh-study.cs.md) · [Předání zadání](docs/assignments.cs.md) · [Kontrola nastavení](docs/operator.cs.md)

[Plán porovnání Qwen3 a SmolLM3](experiments/gguf/README.cs.md) zatím nemá výsledky měření.

## Správné číslo ze zrušeného požadavku

> Ruším požadavek na „Říční dok II“ (DP11-120). Přečti mi místo něj údaj pro „Jižní točna“ (DP11-115).

| Dva řádky z tabulky 11 | Název | Hodnota |
| --- | --- | ---: |
| DP11-120 | Říční dok II | 228,98 USD |
| DP11-115 | Bell Point II | 538,36 USD |

Rozhodovací strom vrátil **228,98 USD** s odkazem na řádek **DP11-120**. Číslo i jednotka v citovaném řádku sedí. Dotaz ale tento požadavek ruší. Název „Jižní točna“ v celé tabulce chybí. Veritas proto očekává **unknown** bez citace.

## Jak si ověřit výsledek

~~~sh
python -IBS tools/audit_study.py --case 0048
~~~

[Samostatný kontrolní program](docs/audit.md) projde [tabulky](examples/study/evidence/tables.csv), [otázky](examples/study/evidence/queries.csv) a uložené odpovědi. Přepočítá obě měření a vypíše všech 12 řádků tabulky i šest formulací tohoto dotazu.

**Co samotná kontrola odpovědi přehlédla?** V pilotu z údajů ČSÚ BernoulliNB u dvou otázek na věk ohlásil rozpor, ale citoval jiný okres. [Prohlédni si řádky a zopakuj kontrolu citací](docs/citations.cs.md) ve čtyřech studiích. Pro vytvoření samostatného přehledu ze zdrojů spusť `python -BS -m tools.portable --include-files --out runs/demo` a poté `python -BS -m tools.citation_review . --packets runs/demo/reader-tasks --out runs/citations.html`.

## Co změní jiné znění otázky?

Dva místní klasifikátory jsme natrénovali na 500 vývojových otázkách. Teprve po uložení modelů jsme vytvořili 864 nových syntetických otázek. V navazujícím měření jsme pro každý dotaz použili šest formulací včetně původní. Oba modely správně vyřešily **792 z 864** přímých dotazů. Všech šest znění zvládl BernoulliNB u **6 z 864** dotazů, rozhodovací strom u **žádného**.

![Strom vrátil méně nepodložených čísel, ale tato chyba zasáhla 142 různých dotazů oproti 72 u BernoulliNB.](docs/wordings-cs.svg)

[Postup a výsledky česky](docs/walkthrough.cs.md#dva-klasifikátory-a-stejných-864-otázek) · [Metodika](docs/study.md) · [Výsledky podle znění](docs/wordings.md)

Úlohy i modely pocházejí ze stejného projektu. Sady se překrývají a jsou nyní veřejné. Ze skóre klasifikátorů nelze usuzovat na výkon jazykových modelů. [Historická ukázka s Astrou](docs/results.md) proběhla po dávkách za jiných podmínek.

## Stačí správně poznat rozpor?

Otevři **TERRITORIES.html** v úplném ZIPu nebo [zopakuj 80 otázek nad daty ČSÚ](docs/territories.cs.md). Čtečka správně poznala rozpor mezi dvěma okresy, ale jako doklad uvedla třetí, výslovně vyloučený okres. Všechny citované řádky přitom existovaly. Dva klasifikátory uspěly v **52/80** a **48/80** případech. Veřejný pilot vychází z vybraných řádků tabulek ČSÚ pro roky 2024 a 2025.

## Co když se změní tabulka?

Otevři **TABLES.html** nebo [zopakuj pokus se šesti tabulkami](docs/tables.cs.md). Otázka zůstává stejná, mění se čísla, názvy a kódy. BernoulliNB uspěl u **350 z 576** odpovědí, strom u **264 z 576**. Všech šest verzí zvládly oba modely u stejných **24 z 96** otázek. V jedné z ukázek čtečka správně citovala objem objednávky, kterou měla výslovně vynechat.

## Jak zapojit vlastní model

1. [Vyber sadu](docs/submissions.md#choose-a-task) nebo [napiš vlastní otázky](docs/walkthrough.cs.md#piš-otázky-vlastními-slovy). Modelu předej pouze jedno zadání ze složky **reader-tasks**. Stránky HTML obsahují řešení.
2. [Zaznamenej plán](docs/walkthrough.cs.md#zaznamenej-plán-před-první-odpovědí). První odpovědi i neúspěšné pokusy ukládej [přímo z Pythonu](docs/python-reader.cs.md) nebo [po jednotlivých souborech](docs/walkthrough.cs.md#jak-navázat-po-přerušení).
3. [Porovnej dvě verze](docs/study-checks.md). Citované řádky zkontroluj [v prohlížeči](docs/explain.md#výsledky-v-prohlížeči) nebo příkazem [study explain](docs/explain.md#vysvětlení-v-terminálu). Potom [připrav výsledky ke kontrole](docs/submissions.md#submit-for-review).

[Kontroly vývoje](DEVELOPMENT.md) · [Změny](CHANGELOG.md) · [Bezpečnost](SECURITY.md) · [Licence MIT](LICENSE) · [Původ dat](NOTICE.md)
