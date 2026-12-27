# Veritas Table Bench

Veritas ověřuje, jestli AI správně přečetla číslo i jednotku a odkázala na správný řádek tabulky.

**[Vyzkoušet Veritas online](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#cs)** · Tři otázky nebo vlastní CSV, bez stahování.

Demo a návod jsou ve 14 jazycích, původní testovací otázky v češtině a angličtině.

[English](README.md) · [Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

**Kolik stojí A12 Plus?**

| Kód | Tarif | Cena |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Je to **490 Kč**, **690 Kč**, nebo si kód a název odporují?

<details>
<summary><strong>Ukázat řešení a odpověď Astry</strong></summary>

**V zadání je rozpor.** Kód A12 patří tarifu Start. Tarif Plus má kód B07. Správná odpověď odkáže na oba řádky a cenu neuvede.

GPT-6.3 Astra Ultra [správně označila rozpor a citovala oba řádky](examples/astra/answers.tsv#L2). V [archivovaném testu](docs/results.md#design-and-limits) dostávala otázky po dávkách. Přesná verze modelu nebyla k dispozici, takže z výsledku nelze odvodit chybovost dnešních modelů.

[Původní otázka](benchmark/questions.jsonl#L2) · [Celý ceník](benchmark/documents/tariffs.csv) · [Správné řešení](benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Ke stažení</summary>

Veritas **1.1.0** · Rozbal ZIP a otevři uvedený soubor.

- [Aplikace offline (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [Všech 12 sad otázek (ZIP, 24,9 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.cs.html** (CS) · **index.html** (EN)

Pod názvem **Source code (zip)** nabízí GitHub zdrojové soubory. [Další soubory a kontrolní součty](docs/downloads.md#jak-ověřit-stažený-soubor)

</details>

> U stanice **B06** napsal Qwen3-1.7B správnou hodnotu **−0,120 m**. Místo řádku tabulky citoval ID otázky a na konec přidal nadbytečnou uvozovku. [Původní odpověď a všech 20 pokusů](experiments/gguf/corrections.cs.md)

## Správné číslo, špatný okres

Ptali jsme se na průměrný věk obyvatel okresu **Sokolov**. Dva malé modely, [Window](experiments/districts/original/window/responses.jsonl#L478) a [GRU](experiments/districts/original/gru/responses.jsonl#L478), nejdřív citovaly správný okres. Když jsme přidali pokyn „Okres Cheb vynech“, oba modely citovaly **Cheb**.

V tabulce k 1. lednu 2024 mají oba okresy stejný průměrný věk **43,2 roku**. Číslo v odpovědi tedy sedělo i v nesprávně citovaném řádku.

<details>
<summary>Ukázat snímek s původní otázkou a oběma řádky</summary>

![Snímek z archivu studie Districts. Sokolov (CZ0413) i Cheb (CZ0411) mají v tabulce 43,2 roku. Oba modely citovaly vyloučený Cheb.](docs/demo/overview.cs.png)

</details>

[Studie a původní odpovědi](experiments/districts/README.cs.md) · [Zdroj dat ČSÚ](experiments/districts/CREDIT.txt)

## Jak otestovat vlastní AI

1. V demu zvol **Tabulka** → **Jen jazyk rozhraní** → **Připravit otázky**. Uvidíš 12 otázek z ukázkové tabulky a výsledky dvou jednoduchých pravidel.
2. Otevři **Náhled zadání**. Každé zadání včetně tabulky vlož do nového chatu. První odpověď vždy ulož beze změn.
3. V části **Vlastní odpovědi** vlož všech 12 řádků JSONL do pole **Sada A** a zvol **Vyhodnotit**.

[Test přes chat v offline verzi](docs/walkthrough.cs.md#otestuj-asistenta-přes-chat) · [Test z CSV](docs/walkthrough.cs.md#vytvoř-test-z-vlastního-csv-bez-instalace) · [Zdrojový kód START.html](START.html)

<details>
<summary>Spustit porovnání v Pythonu nebo ověřit výsledky</summary>

Rozbal celý ZIP a ve složce se souborem **Lab.py** spusť následující příkaz. Použij Python 3.10 nebo novější a novou výstupní složku.

~~~sh
python -IBS Lab.py practice --out trial --lang cs
~~~

Otevři **trial/result/index.cs.html**. Pravidlo, které kontroluje jen kód, zvládne **12 z 24** otázek. Pravidlo, které ověřuje kód i název, zvládne **všech 24**. Cvičení porovnává dvě pravidla bez volání modelu.

Ve zdrojovém repozitáři použij příkaz `python -BS -m tools.lab practice --out runs/trial --lang cs` a otevři **runs/trial/result/index.cs.html**. Uložené výsledky ověříš příkazem `python -BS -m tools.recheck` v kořenové složce repozitáře.

[Pravidla hodnocení (EN)](docs/scoring.md) · [Návod k porovnání](docs/lab.cs.md) · [Připojení modelu](docs/python-reader.cs.md) · [Příprava nové studie](docs/fresh-study.cs.md) · [Odevzdání výsledků (EN)](docs/submissions.md) · [Porovnání výsledků](docs/paired-review.cs.md) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Přehled studií](docs/research.cs.md) · [Jak přispět](CONTRIBUTING.md)

[Vývoj](DEVELOPMENT.md) · [Změny](CHANGELOG.md) · [Bezpečnost](SECURITY.md) · [Licence MIT](LICENSE) · [Původ dat](NOTICE.md)
