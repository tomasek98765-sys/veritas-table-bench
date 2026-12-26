# Veritas Table Bench

[English](README.md) · [Přehled studií](docs/research.cs.md) · [Jak přispět](CONTRIBUTING.md)

[Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

**Veritas ověřuje, jestli AI správně přečetla číslo i jednotku a odkázala na správný řádek tabulky.** České i anglické úlohy zahrnují rozpory a chybějící údaje.

**Kolik stojí A12 Plus?**

| Kód | Tarif | Cena |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Je to **490 Kč**, **690 Kč**, nebo si kód a název odporují?

<details>
<summary><strong>Ukázat řešení a odpověď Astry</strong></summary>

**V zadání je rozpor.** Kód A12 patří tarifu Start. Tarif Plus má kód B07. Správná odpověď odkáže na oba řádky a cenu neuvede.

V [dřívějším dávkovém testu](docs/results.md#design-and-limits) model GPT-6.3 Astra Ultra [označil rozpor a citoval A12 i B07](examples/astra/answers.tsv#L2). Přesná verze modelu nebyla k dispozici.

[Původní otázka](benchmark/questions.jsonl#L2) · [Celý ceník](benchmark/documents/tariffs.csv) · [Správné řešení](benchmark/gold.jsonl#L2)

</details>

**[Vyzkoušet Veritas ve 14 jazycích (malý ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Samostatný soubor HTML](Veritas-Languages.html)

Rozbal ZIP a otevři **Veritas-Languages.html** v prohlížeči. Jazyk se vybere automaticky a nahoře ho můžeš změnit. Vyzkoušej tři otázky nebo vlož vlastní tabulku CSV. Vše funguje i bez připojení.

<details>
<summary>Ke stažení · Veritas 1.1.0</summary>

**1.1.0** · **[Stáhnout celý ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Původní přehled v češtině a angličtině](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Rozbal **Veritas-1.1.0.zip** a otevři **index.cs.html** pro češtinu nebo **index.html** pro angličtinu. Ve složce **languages/** najdeš vícejazyčnou aplikaci i návod. Celý ZIP obsahuje všech 12 sad otázek. Pod názvem **Source code (zip)** nabízí GitHub zdrojové soubory.

[Jak vybrat soubor](docs/compatibility.cs.md) · [Jak ověřit stažené soubory](docs/downloads.md#jak-ověřit-stažený-soubor) · [Starší verze 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Správné číslo, špatný okres

Ptali jsme se na průměrný věk obyvatel okresu **Sokolov**. Dva malé modely, Window a GRU, nejdřív citovaly správný okres. Když jsme přidali pokyn „Okres Cheb vynech“, oba modely citovaly **Cheb**.

V tabulce k 1. lednu 2024 mají oba okresy stejný průměrný věk **43,2 roku**. Číslo v odpovědi tedy sedělo i v nesprávně citovaném řádku.

<details>
<summary>Ukázat snímek s původní otázkou a oběma řádky</summary>

![Snímek z archivu studie Districts. Sokolov (CZ0413) i Cheb (CZ0411) mají v tabulce 43,2 roku. Oba modely citovaly vyloučený Cheb.](docs/demo/overview.cs.png)

</details>

[Studie a původní odpovědi](experiments/districts/README.cs.md) · [Zdroj dat ČSÚ](experiments/districts/CREDIT.txt)

## Vyzkoušej si Veritas

U souboru HTML na GitHubu zvol **Download raw file**. Stažený soubor otevři v prohlížeči. Nic neinstaluješ a nepotřebuješ účet.

- **[Zkus si tři otázky](docs/demo/FirstSteps.cs.html)** s okamžitou kontrolou odpovědí.
- **[Otestuj AI v chatu](docs/walkthrough.cs.md#otestuj-asistenta-přes-chat)** pomocí [START.html](START.html). Do nového chatu zkopíruj jen zadání a odpověď vlož zpět do Veritasu. Soubor HTML obsahuje i řešení.
- **[Vyzkoušej vlastní tabulku](docs/walkthrough.cs.md#vytvoř-test-z-vlastního-csv-bez-instalace)** přes nabídku **Vlastní CSV** v souboru **START.html**.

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
