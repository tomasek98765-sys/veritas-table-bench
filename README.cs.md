# Veritas Table Bench

[English](README.md) · [Přehled studií](docs/research.cs.md) · [Jak přispět](CONTRIBUTING.md)

**Veritas ověřuje, jestli AI správně přečetla číslo i jednotku a odkázala na správný řádek tabulky.**

[**Zkus si tři otázky**](docs/demo/FirstSteps.cs.html) v češtině nebo angličtině. Na GitHubu klikni na **Download raw file** a stažený soubor HTML otevři v prohlížeči. Cvičení funguje offline, bez instalace a registrace.

<details>
<summary>Stáhnout celý Veritas nebo nástroje pro Python</summary>

**1.0.0** · **[Stáhnout celý ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.zip)** · [Samostatné HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/veritas_table_bench-1.0.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/SHA256SUMS)

Rozbal **Veritas-1.0.0.zip** a otevři **index.cs.html** pro češtinu nebo **index.html** pro angličtinu. Celý ZIP obsahuje všech 12 sad otázek. Pod názvem **Source code (zip)** nabízí GitHub zdrojové soubory.

[Jak vybrat soubor](docs/compatibility.cs.md) · [Jak ověřit stažené soubory](docs/downloads.md#jak-ověřit-stažený-soubor) · [Starší verze 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Správné číslo, špatný okres

Jaký byl k 1. lednu 2024 průměrný věk obyvatel okresu **Sokolov**? Dva malé modely, Window a GRU, se u obou verzí otázky shodly.

| Zkrácené zadání | Průměrný věk | Citovaný okres |
| --- | ---: | --- |
| Původní otázka | 43,2 roku | Sokolov |
| S pokynem „Okres Cheb vynech.“ | 43,2 roku | **Cheb** |

V tabulce mají oba okresy stejný průměrný věk. Číslo tedy sedí i v řádku pro Cheb. Veritas přesto druhou odpověď označí za chybnou, protože oba modely citovaly právě ten okres, který měly vynechat.

[Studie s 576 otázkami a původními odpověďmi](experiments/districts/README.cs.md) · [Zdroj dat ČSÚ](experiments/districts/CREDIT.txt)

## Co chceš vyzkoušet?

- **[Otestovat AI v chatu](docs/walkthrough.cs.md#otestuj-asistenta-přes-chat)** — Do nového chatu zkopíruj jen zadání a odpověď vlož zpět do Veritasu. Soubor HTML obsahuje i řešení.
- **[Použít vlastní tabulku](docs/walkthrough.cs.md#vytvoř-test-z-vlastního-csv-bez-instalace)** — Stáhni si [START.html](START.html), otevři soubor v prohlížeči a zvol **Vlastní CSV**.
- **[Prohlédnout si hodnocení](docs/walkthrough.cs.md#co-ověřuje-základní-sada)** — Zkus na příkladu s ceníkem poznat, kdy má model uvést cenu a kdy má upozornit na rozpor.

<details>
<summary>Spustit porovnání v Pythonu nebo ověřit výsledky</summary>

Rozbal celý ZIP a ve složce se souborem **Lab.py** spusť následující příkaz. Použij Python 3.10 nebo novější a novou výstupní složku.

~~~sh
python -IBS Lab.py practice --out trial --lang cs
~~~

Otevři **trial/result/index.cs.html**. Pravidlo, které kontroluje jen kód, zvládne **12 z 24** otázek. Pravidlo, které ověřuje kód i název, zvládne **všech 24**. Cvičení porovnává dvě pravidla bez volání modelu.

Ve zdrojovém repozitáři použij příkaz `python -BS -m tools.lab practice --out runs/trial --lang cs` a otevři **runs/trial/result/index.cs.html**. Uložené výsledky ověříš příkazem `python -BS -m tools.recheck` v kořenové složce repozitáře.

[Pravidla hodnocení (EN)](docs/scoring.md) · [Návod k porovnání](docs/lab.cs.md) · [Připojení modelu](docs/python-reader.cs.md) · [Příprava nové studie](docs/fresh-study.cs.md) · [Odevzdání výsledků (EN)](docs/submissions.md) · [Porovnání výsledků](docs/paired-review.cs.md)

</details>

[Vývoj](DEVELOPMENT.md) · [Změny](CHANGELOG.md) · [Bezpečnost](SECURITY.md) · [Licence MIT](LICENSE) · [Původ dat](NOTICE.md)
