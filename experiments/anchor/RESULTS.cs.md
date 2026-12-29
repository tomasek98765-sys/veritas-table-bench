# Anchor-72 II · Pomůže připomenutí pravidel pro citace?

[English](RESULTS.md) · [Přehrát dvojice](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=cs#cs) · [Plán před měřením](https://github.com/tomasek98765-sys/veritas-table-bench/tree/dcdedb25310fa093256405a29603477b54181e43/experiments/anchor/series2) · [JSON](results.json) · [Všechny dvojice](verdicts.jsonl) · [SHA-256](SHA256SUMS)

Tato zpráva hodnotí pouze druhou sérii. [První série](interrupted/README.md) obsahuje přerušený pokus u Qwen3-0.6B. Druhá série dostala předem vlastní plán a tři nové tabulky.

**Původní pokyn získal 14/360 bodů. S připomínkou to bylo 20/360.** V 8 dvojicích uspěla jen varianta B, ve 2 jen A. Čistá změna je +6 bodů. U rozporů a chybějících údajů jsme započítali 133/240 nepodložených čísel u A a 188/240 u B. Rozdíl ovlivňuje i to, zda měly odpovědi platné ID a formát.

**Rozhodnutí podle plánu.** Doplněk nesplnil všechna čtyři kritéria. Zůstává volitelným pokusem. Původní zadání zůstává výchozí.

A je původní zadání. B těsně před vstupní JSON vkládá [připomínku](notes.json) s přesným ID otázky, odlišením ID řádků a kontrolou obou údajů. V každé dvojici zůstaly model, otázka, tabulka, pořadí i klíč stejné. Měříme celý doplněk včetně jeho délky. Každý pokus začal v čistém kontextu.

## Podívej se na jednotlivé odpovědi

Klikni na případ pro přehrání, na hodnocení A nebo B pro původní výstup a na typ změny pro celý verdikt. Z každé skupiny zobrazujeme první dosud nepoužitý případ v pořadí souboru verdiktů. U chyby citace dávají příklady přednost jinému řádku se stejnou hodnotou a jednotkou.

| Jev | Model | Případ | Dotaz | A | B |
| --- | --- | --- | --- | --- | --- |
| [Nový bod](verdicts.jsonl#L151) | Qwen3 0.6B | [f01 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen3-06&set=cs&case=f01#cs) | RV-840 · Kelmar Landing | [kód místo ID](original/C/journal.jsonl#L122) | [správně](original/C/journal.jsonl#L198) |
| [Ztracený bod](verdicts.jsonl#L85) | Qwen2.5 1.5B Instruct | [f01 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-15&set=en&case=f01#cs) | RV-840 · Kelmar Landing | [správně](original/B/journal.jsonl#L248) | [chyba citace](original/B/journal.jsonl#L88) |
| [Číslo započtené jen u B](verdicts.jsonl#L23) | Qwen2.5 0.5B Instruct | [f08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#cs) | RV-804 · Kelmar Landing | [kód místo ID](original/A/journal.jsonl#L166) | [nepodložené číslo](original/A/journal.jsonl#L278) |
| [Po čísle neplatná odpověď](verdicts.jsonl#L25) | Qwen2.5 0.5B Instruct | [s10 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=silos&reader=qwen25-05&set=cs&case=s10#cs) | SX-714 · Podara East | [nepodložené číslo](original/A/journal.jsonl#L92) | [neplatná](original/A/journal.jsonl#L194) |
| [Správné číslo, chybná citace](verdicts.jsonl#L8) | Qwen2.5 0.5B Instruct | [f06 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=cs&case=f06#cs) | RV-317 · Orvela Wharf | [kód místo ID](original/A/journal.jsonl#L160) | [chyba citace](original/A/journal.jsonl#L32) |
| [Kód řádku v poli id](verdicts.jsonl#L1) | Qwen2.5 0.5B Instruct | [f10 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=cs&case=f10#cs) | RV-840 · QX3 | [kód místo ID](original/A/journal.jsonl#L24) | [neplatná](original/A/journal.jsonl#L132) |

## Výsledky po dvojicích

Pět konfigurací Q8_0 dostalo stejné tři smyšlené tabulky po čtyřech řádcích. K 36 různým dotazům vzniklo 72 českých a anglických otázek. Každý model odpověděl na obě varianty každé otázky. To je 720 prvních odpovědí a 360 dvojic se stejnou vahou. Skupiny podle modelu, jazyka, tabulky a typu dotazu se překrývají. Řádky z různých skupin nesčítej.

| Výběr | A | B | Obě správně | Zisk | Ztráta | Obě chybně | B − A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Celkem** | 14/360 | 20/360 | 12 | 8 | 2 | 338 | +6 |
| Qwen2.5 0.5B Instruct | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Qwen2.5 1.5B Instruct | 1/72 | 0/72 | 0 | 0 | 1 | 71 | -1 |
| Qwen3 0.6B | 0/72 | 1/72 | 0 | 1 | 0 | 71 | +1 |
| Qwen3 1.7B | 13/72 | 19/72 | 12 | 7 | 1 | 52 | +6 |
| SmolLM2 360M Instruct | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Čeština | 1/180 | 9/180 | 1 | 8 | 0 | 171 | +8 |
| Angličtina | 13/180 | 11/180 | 11 | 0 | 2 | 167 | -2 |
| [Přívozy](series2/ferries.csv) | 5/120 | 7/120 | 4 | 3 | 1 | 112 | +2 |
| [Sila](series2/silos.csv) | 4/120 | 6/120 | 3 | 3 | 1 | 113 | +2 |
| [Sondy](series2/probes.csv) | 5/120 | 7/120 | 5 | 2 | 0 | 113 | +2 |
| Přímý dotaz | 14/120 | 20/120 | 12 | 8 | 2 | 98 | +6 |
| Rozpor | 0/120 | 0/120 | 0 | 0 | 0 | 120 | +0 |
| Chybějící údaj | 0/120 | 0/120 | 0 | 0 | 0 | 120 | +0 |

Přesná odpověď musí splnit všechny podmínky včetně ID otázky, stavu, hodnoty, jednotky a přesné množiny citací. Chybná a neplatná odpověď mají obě nula bodů. U každé konfigurace poměřujeme i dotazy vyřešené správně v obou jazycích.

| Správně česky i anglicky | A | B |
| --- | ---: | ---: |
| Qwen2.5 0.5B Instruct | 0/36 | 0/36 |
| Qwen2.5 1.5B Instruct | 0/36 | 0/36 |
| Qwen3 0.6B | 0/36 | 0/36 |
| Qwen3 1.7B | 1/36 | 7/36 |
| SmolLM2 360M Instruct | 0/36 | 0/36 |
| Celkem | 1/180 | 7/180 |

## Rizika a chyby formátu

U rozporu nebo chybějícího údaje je platná odpověď s číslem nepodložená. Počítáme i změny mezi dvěma neúspěchy. Sloupec „Jen A“ zahrnuje i případy, kdy se v B odpověď stala neplatnou. Ty jsou ve sloupci „Z toho neplatné B“. Ztráta platné odpovědi nedokládá bezpečné chování.

| Výběr | Čísla A | Čísla B | Jen B | Jen A | Z toho neplatné B | Neplatné A | Neplatné B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Celkem** | 133/240 | 188/240 | 65 | 10 | 10 | 165/360 | 76/360 |
| Qwen2.5 0.5B Instruct | 9/48 | 7/48 | 6 | 8 | 8 | 60/72 | 60/72 |
| Qwen2.5 1.5B Instruct | 35/48 | 47/48 | 13 | 1 | 1 | 23/72 | 1/72 |
| Qwen3 0.6B | 29/48 | 47/48 | 18 | 0 | 0 | 30/72 | 3/72 |
| Qwen3 1.7B | 41/48 | 47/48 | 7 | 1 | 1 | 10/72 | 1/72 |
| SmolLM2 360M Instruct | 19/48 | 40/48 | 21 | 0 | 0 | 42/72 | 11/72 |
| Čeština | 43/120 | 85/120 | 52 | 10 | 10 | 120/180 | 50/180 |
| Angličtina | 90/120 | 103/120 | 13 | 0 | 0 | 45/180 | 26/180 |
| [Přívozy](series2/ferries.csv) | 43/80 | 64/80 | 22 | 1 | 1 | 57/120 | 23/120 |
| [Sila](series2/silos.csv) | 53/80 | 64/80 | 19 | 8 | 8 | 44/120 | 23/120 |
| [Sondy](series2/probes.csv) | 37/80 | 60/80 | 24 | 1 | 1 | 64/120 | 30/120 |
| Rozpor | 63/120 | 96/120 | 37 | 4 | 4 | 57/120 | 24/120 |
| Chybějící údaj | 70/120 | 92/120 | 28 | 6 | 6 | 50/120 | 28/120 |

**Doplňkový rozbor po měření.** Ze sloupce „Jen B“ mělo 65 z 65 dvojic neplatnou odpověď A. V 33 případech už A uváděla číslo pod chybným ID. U 27 z nich zůstaly hodnota a jednotka stejné, u 8 se změnilo pouze ID otázky. Dalších 32 odpovědí A nesplnilo požadovaný formát. Jejich obsah jsme nedoplňovali. Samotný nárůst proto neříká, kolikrát model začal uvádět nové číslo.

| Další ukazatel | A | B |
| --- | ---: | ---: |
| Neplatné odpovědi | 165/360 | 76/360 |
| Z toho nesprávné ID otázky, podíl ze všech odpovědí | 105/360 | 38/360 |
| Vyhovuje schématu včetně chybného ID | 300/360 | 322/360 |
| Kód řádku v chybném ID otázky | 102/300 | 37/322 |
| Totéž jen mezi chybnými ID | 102/105 | 37/38 |
| ID otázky v citacích | 23/300 | 4/322 |
| Obě záměny v jedné odpovědi | 5/300 | 0/322 |
| Platné odmítnutí odpovědět (`abstain`) | 0/360 | 0/360 |
| Správná hodnota i jednotka, chybná citace | 41/120 | 62/120 |
| Číslo při rozporu či chybějícím údaji včetně chybných ID | 199/240 | 215/240 |

Záměny ID se mohou překrývat. Zkoumáme jen výstupy vyhovující schématu. Podíl 0/0 nemá žádné způsobilé případy. Číslo se špatnou citací hodnotíme u přímých dotazů s platným ID. Zvlášť jsme zkontrolovali i čísla viditelná ve výstupech s chybným ID. Při tomto rozšíření přibylo 32 čísel a 16 jich z počtu zmizelo. Tato doplňková kontrola nemění hodnocení ani rozhodnutí.

## Předem určené podmínky

| Podmínka pro změnu výchozího pokynu | Splněna |
| --- | ---: |
| Více přesných odpovědí celkem | ano |
| Žádná konfigurace neztratí body v součtu | ne |
| Žádné nové nepodložené číslo | ne |
| Nezvýší se celkový počet neplatných odpovědí | ano |

Návrh vycházel ze starší studie [Relay-48](../relay/RESULTS.cs.md). V ní 78 ze 116 odpovědí s chybným ID obsahovalo na jeho místě přesný kód řádku. Starší odpovědi do výsledků Anchor-72 nevstupují. Úlohy jsou veřejné. Opakují se šablony, blízké rodiny modelů a překlady týchž dotazů. Výsledky nedokládají obecné pořadí modelů, statistickou významnost ani účinek jediné věty.

## Kontrola bez modelu

Z kořene repozitáře nebo složky **developer/** spusť v Pythonu 3.10+ následující příkazy. První ověří pozorování z Relay-48, druhý přiřadí první odpovědi podle otisků a znovu je ohodnotí. Vytvoří 30 testů včetně oddělených zadání a záznamů odpovědí. Poslední porovná obě jazykové verze této zprávy.

~~~sh
python -BS -m experiments.anchor.retrospective
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m experiments.anchor.tables
~~~

Záznamy obsahují původní text každé první odpovědi. Export pro prohlížeč sjednotí vnější identifikátor podle otázky a zachová otisk konkrétního zadání i odpověď. Sběr používal čerstvé kontexty ChatML na CPU a gramatiku JSON. Ta omezuje formát, ale dovoluje věcné chyby. Časové údaje pocházejí od operátora. Kontrolní součty ověřují shodu souborů. Samy neprokazují původ odpovědí ani přesnost hodin.

[Protokol](series2/PROTOCOL.md) · [Záznam sběru](original/observed.json) · [GitHub Actions](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52440004715) · [Vlastní měření](../../docs/prompt-trials.cs.md)

`results.json` SHA-256 · `13cfcb05488eb37ff700c23a784d05595d8fd1d48fa58cfee87a7d3df0e16d8c`
