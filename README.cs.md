# Veritas Table Bench

[English](README.md) · [Podrobný návod](docs/walkthrough.cs.md) · [Vlastní CSV](docs/walkthrough.cs.md#vytvoř-test-z-vlastního-csv-bez-instalace) · [Přispívání](CONTRIBUTING.md)

**Odpovídá citovaný řádek na otázku?** Veritas zkouší, zda asistent zohlední opravu zadání, upozorní na rozpor a pozná, kdy údaj v tabulce chybí. Ověří rozhodnutí, číslo, jednotku i všechny citované řádky. Ukázka i vyhodnocení fungují bez internetu.

**0.3.0** · **[Stáhnout celý ZIP · 5,7 MB](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/Veritas-0.3.0.zip)** · [Samostatné HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/Veritas-0.3.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/veritas_table_bench-0.3.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0/SHA256SUMS)

Rozbal celý **Veritas-0.3.0.zip**, otevři **index.html** a vyber **Česky**. Dostaneš šest přehledů a pět zadání. Automatický archiv GitHubu **Source code (zip)** obsahuje zdrojové soubory bez hotového rozcestníku.

## Vyzkoušej si Veritas

| Co máš k dispozici | Kde začít |
| --- | --- |
| Úplný ZIP pro **0.3.0** | Rozbal ho celý, otevři **index.html** a vyber **Česky**. Pod ukázkou najdeš odkazy na přehledy i zadání. |
| Samostatný soubor HTML | Otevři staženou stránku v prohlížeči. Vyber **CS** a **Alespoň jednou nepodložené číslo**. |
| Zdrojový kód | Otevři **START.html** s 500 českými a anglickými otázkami. Celou složku pro práci bez internetu sestavíš příkazem níže. |
| Vlastní tabulku | V **START.html** nebo **Veritas.html** vyber **Vlastní CSV → Vyzkoušet vzor**. [Jak použít Excel](docs/walkthrough.cs.md#jak-použít-excel) |

~~~sh
python -BS -m tools.portable --include-files --out runs/demo
~~~

Otevři **runs/demo/index.html** a vyber **Česky**. Příkaz spusť v kořenové složce projektu v Pythonu 3.10 nebo novějším. Výstupní složka musí být nová. Nepotřebuješ účet, připojení k modelu ani další balíčky.

[Kontrola stažených souborů](docs/downloads.md#jak-ověřit-stažený-soubor) · [Sestavení úplného ZIPu](CONTRIBUTING.md#build-the-download-locally) · [Licence MIT](LICENSE)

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
