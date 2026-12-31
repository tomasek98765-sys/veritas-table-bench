# Veritas Table Bench

Veritas ověřuje, jestli AI správně přečetla číslo i jednotku a odkázala na správný řádek tabulky.

**[Vyzkoušet Veritas online](https://tomasek98765-sys.github.io/veritas-table-bench/#cs)** · Tři otázky nebo vlastní CSV, bez stahování.

Demo a návod jsou ve 14 jazycích, původní testovací otázky v češtině a angličtině.

<details>
<summary>🌐 Čeština · Změnit jazyk</summary>

[English](README.md) · [Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

</details>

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

> **Vyzkoušej [Studio 2.0.0-rc1](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v2.0.0-rc1).** Rozbal malý ZIP se Studiem a otevři `Veritas-Studio.html`. Příklady najdeš v [českém návodu](docs/studio.cs.md). Živá ukázka a níže uvedené soubory patří ke stabilní verzi 1.9.0.

<details>
<summary>Ke stažení</summary>

Veritas **1.9.0** · Rozbal ZIP a otevři uvedený soubor.

- [Aplikace offline (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [Všech 12 sad otázek (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.cs.html** (CS) · **index.html** (EN)

Pod názvem **Source code (zip)** nabízí GitHub zdrojové soubory. [Další soubory a kontrolní součty](docs/downloads.md#jak-ověřit-stažený-soubor)

</details>

## Správné číslo, špatný okres

V okresech **Sokolov** a **Cheb** byl k 1. lednu 2024 průměrný věk obyvatel shodně **43,2 roku**. Na Sokolov jsme se zeptali dvou malých modelů. Číslo i jednotku uvedly pokaždé správně.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="docs/demo/replay/cs.svg" />
  <img src="docs/demo/replay/still/cs.svg" alt="Sokolov, vynech Cheb. Window + GRU → 43,2 roku · Cheb (CZ0411). Správné číslo, nesprávný řádek · Sokolov (CZ0413)." />
</picture>

| Zkrácené zadání | Citovaný řádek | Původní odpovědi |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](experiments/districts/original/window/responses.jsonl#L460) · [GRU](experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, vynech Cheb | **Cheb** · `CZ0411` | [Window](experiments/districts/original/window/responses.jsonl#L478) · [GRU](experiments/districts/original/gru/responses.jsonl#L478) |

Veritas obě odpovědi na druhou otázku označil za chybné. Číslo v citovaném řádku sedělo, ale zadání tento okres výslovně vyloučilo.

[Vyzkoušej otázku se dvěma platnými zdroji](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#cs). Po zákazu citace B [porovnej dvě odpovědi](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p02&view=compare#cs). Obě uvádějí 10 JPY. Obstojí jen ta, která cituje A. V [návodu](docs/evidence.cs.md) najdeš pravidla i odkaz na pokus s okresy.

<details>
<summary>Ukázat snímek s původní otázkou a oběma řádky</summary>

![Snímek z archivu studie Districts. Sokolov (CZ0413) i Cheb (CZ0411) mají v tabulce 43,2 roku. Oba modely citovaly vyloučený Cheb.](docs/demo/overview.cs.png)

</details>

[Výsledky modelů](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#cs) · [Studie a původní odpovědi](experiments/districts/README.cs.md) · [Zdroj dat ČSÚ](experiments/districts/CREDIT.txt)

> V [české otázce s09](experiments/constrained/README.cs.md) oba modely správně uvedly **99,32 kPa**. [Qwen3-1.7B](experiments/constrained/original/qwen/responses.jsonl#L25) místo požadovaného SVP-861 citoval výslovně vyloučený řádek SVP-672. [SmolLM3-3B](experiments/constrained/original/smol/responses.jsonl#L25) neuvedl žádnou citaci.

**[Přehrát chybu AI](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#cs)** · [Když název odporuje kódu](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01#cs) · [Ověřit bez internetu](docs/replay-case.cs.md) · [Čtyři správná čísla, dvě správné citace](docs/wording-pairs.cs.md)

## Jak otestovat vlastní AI

**[Vyzkoušej vlastní AI](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs)** · Začni třemi otázkami pro jeden až pět modelů. Každé zadání pošli do nového chatu a vlož první odpověď beze změn. V grafu vyber chybu a zkontroluj citované řádky. Přehled si ulož jako HTML nebo PDF.

[Porovnat pokyny A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#cs) · [Změnil pokyn výsledek?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=cs#cs) · [Anchor-72 II · EN/CS](experiments/anchor/RESULTS.cs.md)

Stejnému modelu pošli původní a upravené zadání. Uvidíš, které odpovědi se zlepšily, které se zhoršily a kdy chybné ID skrylo nepodložené číslo. Chybné případy si můžeš uložit jako soukromý test. [Místní spuštění v aplikaci Ollama nebo LM Studio](docs/prompt-trials.cs.md).

[Stejné číslo, různá místa](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=cs#cs) · [Places-72 · EN/CS](experiments/places/RESULTS.cs.md) · [Rozbor podle skupin](docs/review.cs.md)

Na otázku o obci Aurora v Minnesotě odpověděl Qwen3 8B správným číslem **1 643**, ale navíc citoval Auroru v Texasu. Obě obce mají stejný odhad počtu obyvatel. [Přehraj si českou otázku](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09#cs) a podívej se, jak se po změně pokynu změnila citace. Studie obsahuje 216 dvojic prvních odpovědí tří místních modelů.

[Prohlédnout pět modelů na stejném testu](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs#cs) · [Relay-48 · EN/CS · Q8_0](experiments/relay/RESULTS.cs.md)

[Prohlédnout zaznamenané porovnání](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#cs) · [Otestovat jednu odpověď AI](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#cs) · [Čtyři modely na stejných otázkách · Meter-24](https://tomasek98765-sys.github.io/veritas-table-bench/meters/cs.html)

[Test přes chat v offline verzi](docs/walkthrough.cs.md#otestuj-asistenta-přes-chat) · [Test z CSV](docs/walkthrough.cs.md#vytvoř-test-z-vlastního-csv-bez-instalace) · [Zdrojový kód dema](Veritas-Languages.html)

<details>
<summary>Spustit porovnání v Pythonu nebo ověřit výsledky</summary>

**Pro dávkový test všech 12 ukázkových otázek s vlastními odpověďmi ve formátu JSONL**

1. V demu zvol **Tabulka** → **Jen jazyk rozhraní** → **Připravit otázky**. Uvidíš 12 otázek z ukázkové tabulky a výsledky dvou jednoduchých pravidel.
2. Otevři **Náhled zadání**. Každé zadání včetně tabulky vlož do nového chatu. První odpověď vždy ulož beze změn.
3. V části **Vlastní odpovědi** vlož všech 12 řádků JSONL do pole **Sada A** a zvol **Vyhodnotit**.

Rozbal celý ZIP a ve složce se souborem **Lab.py** spusť následující příkaz. Použij Python 3.10 nebo novější a novou výstupní složku.

~~~sh
python -IBS Lab.py practice --out trial --lang cs
~~~

Otevři **trial/result/index.cs.html**. Pravidlo, které kontroluje jen kód, zvládne **12 z 24** otázek. Pravidlo, které ověřuje kód i název, zvládne **všech 24**. Cvičení porovnává dvě pravidla bez volání modelu.

Ve zdrojovém repozitáři použij příkaz `python -BS -m tools.lab practice --out runs/trial --lang cs` a otevři **runs/trial/result/index.cs.html**. Uložené výsledky ověříš příkazem `python -BS -m tools.recheck` v kořenové složce repozitáře.

> V [samostatném testu Qwen3-1.7B](experiments/gguf/corrections.cs.md) byla hodnota pro **B06** správná (**−0,120 m**). Kvůli uvozovce navíc nebyl JSON platný, takže Veritas citaci už nehodnotil.

[Kontroly v CI a JUnit](docs/ci.cs.md) · [Pravidla hodnocení (EN)](docs/scoring.md) · [Návod k porovnání](docs/lab.cs.md) · [Připojení modelu](docs/python-reader.cs.md) · [Příprava nové studie](docs/fresh-study.cs.md) · [Odevzdání výsledků (EN)](docs/submissions.md) · [Porovnání výsledků](docs/paired-review.cs.md) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [Zdrojový kód START.html](START.html)

</details>

[Přehled studií](docs/research.cs.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#cs) · [Jak přispět](CONTRIBUTING.md)

[Vývoj](DEVELOPMENT.md) · [Změny](CHANGELOG.md) · [Bezpečnost](SECURITY.md) · [Licence MIT](LICENSE) · [Původ dat](NOTICE.md)
