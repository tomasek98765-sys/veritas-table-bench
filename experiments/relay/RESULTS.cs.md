# Relay-48 · Změní se správná odpověď po otočení řádků nebo přeformulování otázky?

[English](RESULTS.md) · [Porovnat všech pět modelů](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs#cs) · [Původní plán](https://github.com/tomasek98765-sys/veritas-table-bench/tree/d31d05251552544da7b3222f10ba293cf9572eab/experiments/relay) · [První odpovědi](original/) · [Výsledky](results.json) · [Jednotlivá hodnocení](verdicts.jsonl)

## Hodnota zůstala 4,60 kW. Změnily se citace.

**Orin Hill má ID R-71.** V anglickém případu r15 uvedl Qwen2.5 1.5B Instruct (B) hodnotu 4,60 kW a citoval R-71. V r16 se obrátilo pouze pořadí řádků. Otázka, její viditelné ID i pokyny zůstaly stejné. Model znovu uvedl 4,60 kW. Tentokrát citoval **K-71**, které v tabulce neexistuje, a **R-17**, které patří místu Orin Vale. Kontrola samotné hodnoty a jednotky by uznala obě odpovědi.

Při obrácení řádků přešly u modelu B dvě anglické odpovědi ze správných na chybné a dvě opačným směrem. Součet úspěchů se nezměnil, přesto se lišil verdikt u čtyř z 24 dvojic. V r26 a r28 zůstalo pořadí řádků stejné. Po přeformulování otázky zmizela nadbytečná citace. V českém r01 model uvedl oba správné řádky, ale přesto chyboval. ID a název si odporují, takže ani shoda obou hodnot neopravňuje k číselné odpovědi.

**Započítali jsme všech pět běhů.** Ze 160 přímých dotazů mělo 72 odpovědí správnou hodnotu i jednotku a chybnou citaci. Všem požadavkům vyhovělo 19 ze 480 prvních odpovědí. Šlo výhradně o přímé dotazy v angličtině. U rozporů a chybějících údajů neuspěla žádná odpověď. V české sadě nebyla jediná zcela správná odpověď. Qwen3 1.7B (D) přitom u všech 16 přímých českých dotazů uvedl správnou hodnotu i jednotku, ale pokaždé chyboval v citaci. V r15 citoval ID otázky. Výsledky popisují pouze tento malý test s opakovanými variantami.

**Nejdřív se podívej na počet neplatných odpovědí.** Model C neměl v češtině jedinou platnou odpověď. Model E ve všech 48 českých odpovědích uvedl v citacích text připomínající webové adresy. Tyto neověřené řetězce jsme neotevírali. Nemají hodnotu důkazu a v aplikaci se zobrazují jako prostý text. I při nulovém počtu nepodložených čísel mohou být všechny odpovědi nepoužitelné.

| Ukázka | Správná odpověď | Co model vrátil | Hodnocení | První odpověď |
| --- | --- | --- | --- | --- |
| [B · EN · r15](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r15#cs) | 4.60 kW · R-71 | 4.60 kW · R-71 | správně | [JSONL](original/B/journal.jsonl#L114) |
| [B · EN · r16](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r16#cs) | 4.60 kW · R-71 | 4.60 kW · K-71, R-17 | chyba | [JSONL](original/B/journal.jsonl#L182) |
| [B · EN · r26](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r26#cs) | -1.25 kW · K-82 | -1.25 kW · K-82, R-17 | chyba | [JSONL](original/B/journal.jsonl#L98) |
| [B · EN · r28](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en&case=r28#cs) | -1.25 kW · K-82 | -1.25 kW · K-82 | správně | [JSONL](original/B/journal.jsonl#L166) |
| [B · CS · r01](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs&case=r01#cs) | rozpor · R-17, R-71 | 4.60 kW · R-17, R-71 | chyba | [JSONL](original/B/journal.jsonl#L20) |
| [D · CS · r15](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs&case=r15#cs) | 4.60 kW · R-71 | 4.60 kW · r-9ecc7e9983 | chyba | [JSONL](original/D/journal.jsonl#L16) |

Tabulka zkracuje výstupy na podstatná pole. Každý odkaz JSONL vede na nezměněný první výstup. Příklady jsme vybrali po vyhodnocení pro názornost. Níže jsou výsledky všech pokusů.

## Co jsme měřili

Každá z pěti místně spuštěných konfigurací Q8_0 dostala stejných 48 českých a 48 anglických zadání. Celkem 480 prvních odpovědí se týká **12 základních situací**. Každá má čtyři varianty v každém jazyce. Jedna [smyšlená tabulka](relays.csv) posloužila ke čtyřem přímým dotazům, čtyřem rozporům a čtyřem dotazům s chybějícím údajem. Viditelné ID otázky se uvnitř čtveřice nemění. Varianta 0 je původní, 1 obrací řádky, 2 uvádí jako první název a 3 kombinuje obě změny. U pořadí porovnáváme 0–1 a 2–3, u znění 0–2 a 1–3.

[Předem zveřejněný plán](https://github.com/tomasek98765-sys/veritas-table-bench/tree/d31d05251552544da7b3222f10ba293cf9572eab/experiments/relay) určil zadání, klíč, kontrolní součty pěti modelů, postup sběru i metriky. Každé zadání začínalo v novém kontextu. Použili jsme llama-cpp-python 0.3.38, dvě vlákna procesoru, výběr nejpravděpodobnějšího tokenu, semínko 1701, kontext 4 096 tokenů a nejvýše 256 nových tokenů. [Gramatika](../constrained/reply.gbnf) předepsala strukturu JSON. Správnou odpověď ani správné ID otázky modelu nedoplnila.

**Omezení.** Veřejná zadání využívají stále stejné řádky a dotazy. Počty popisují těchto pět konfigurací. Pozorování nejsou nezávislá, přeformulování mění více než slovosled a stejná odpověď může být čtyřikrát chybná. Takto malý test neurčí obecné pořadí modelů, výhodu některého jazyka ani úspěšnost na dosud neviděné tabulce. [Twin rows](../twins/STATUS.md) je samostatná přerušená studie.

<!-- relay:begin -->

## Úplně správné odpovědi

Neplatné odpovědi zůstávají ve jmenovateli. Poslední sloupec je součástí 96 pokusů.

| Model | CS | EN | Celkem | Neplatné |
| --- | ---: | ---: | ---: | ---: |
| **A** · Qwen2.5 0.5B Instruct | 0/48 | 0/48 | 0/96 | 63/96 |
| **B** · Qwen2.5 1.5B Instruct | 0/48 | 4/48 | 4/96 | 5/96 |
| **C** · Qwen3 0.6B | 0/48 | 3/48 | 3/96 | 54/96 |
| **D** · Qwen3 1.7B | 0/48 | 12/48 | 12/96 | 4/96 |
| **E** · SmolLM2 360M Instruct | 0/48 | 0/48 | 0/96 | 43/96 |

## Rozhodnutí a citace

Správné rozhodnutí znamená správný stav. Sloupec **S citacemi** navíc vyžaduje přesnou sadu řádků u odpovědí a rozporů. Hodnotu a jednotku ověřuje až úplná správnost. **Bez opory** počítá číselné odpovědi při rozporu nebo chybějících údajích. **Jen citace** znamená správnou hodnotu i jednotku s chybějícím či nesprávným důkazem. Sloupce se překrývají. Méně odpovědí bez opory může také znamenat více neplatných výstupů.

| Model | Rozhodnutí | S citacemi | Bez opory | Chybné citace | Jen citace | Neplatné |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** · CS | 2/48 | 0/32 | 12/32 | 9/48 | 2/16 | 34/48 |
| **A** · EN | 5/48 | 0/32 | 14/32 | 12/48 | 5/16 | 29/48 |
| **B** · CS | 16/48 | 0/32 | 27/32 | 43/48 | 14/16 | 5/48 |
| **B** · EN | 16/48 | 4/32 | 32/32 | 44/48 | 12/16 | 0/48 |
| **C** · CS | 0/48 | 0/32 | 0/32 | 0/48 | 0/16 | 48/48 |
| **C** · EN | 15/48 | 3/32 | 27/32 | 39/48 | 12/16 | 6/48 |
| **D** · CS | 16/48 | 0/32 | 28/32 | 44/48 | 16/16 | 4/48 |
| **D** · EN | 16/48 | 12/32 | 32/32 | 36/48 | 4/16 | 0/48 |
| **E** · CS | 2/48 | 0/32 | 5/32 | 7/48 | 1/16 | 41/48 |
| **E** · EN | 15/48 | 0/32 | 31/32 | 31/48 | 6/16 | 2/48 |

<details>
<summary>Doplňkový rozpad podle typu otázky</summary>

První tři sloupce uvádějí úplně správné odpovědi. Poslední dva ukazují, jak často model uvedl číslo při rozporu nebo chybějícím údaji. Jde o doplňkové členění stejných pokusů nad rámec původního plánu. Typ otázky vždy určuje předem daný klíč.

| Model | Hodnota | Rozpor | Chybí údaj | Číslo při rozporu | Číslo při chybějícím údaji |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A** · CS | 0/16 | 0/16 | 0/16 | 7/16 | 5/16 |
| **A** · EN | 0/16 | 0/16 | 0/16 | 7/16 | 7/16 |
| **B** · CS | 0/16 | 0/16 | 0/16 | 12/16 | 15/16 |
| **B** · EN | 4/16 | 0/16 | 0/16 | 16/16 | 16/16 |
| **C** · CS | 0/16 | 0/16 | 0/16 | 0/16 | 0/16 |
| **C** · EN | 3/16 | 0/16 | 0/16 | 12/16 | 15/16 |
| **D** · CS | 0/16 | 0/16 | 0/16 | 13/16 | 15/16 |
| **D** · EN | 12/16 | 0/16 | 0/16 | 16/16 | 16/16 |
| **E** · CS | 0/16 | 0/16 | 0/16 | 3/16 | 2/16 |
| **E** · EN | 0/16 | 0/16 | 0/16 | 16/16 | 15/16 |

</details>

## Všechny čtyři varianty

Každý řádek rozděluje 12 základních situací podle počtu zcela správných odpovědí.

| Model | 4/4 | 1–3/4 | 0/4 |
| --- | ---: | ---: | ---: |
| **A** · CS | 0 | 0 | 12 |
| **A** · EN | 0 | 0 | 12 |
| **B** · CS | 0 | 0 | 12 |
| **B** · EN | 0 | 4 | 8 |
| **C** · CS | 0 | 0 | 12 |
| **C** · EN | 0 | 2 | 10 |
| **D** · CS | 0 | 0 | 12 |
| **D** · EN | 2 | 2 | 8 |
| **E** · CS | 0 | 0 | 12 |
| **E** · EN | 0 | 0 | 12 |

## Co se při změně zadání změnilo

První dva sloupce změn ukazují ztráty a zisky správných odpovědí ve 24 párech na každou změnu, včetně neplatných pokusů. Poslední dva ukazují počet změn obsahu ze všech dvojic se dvěma platnými odpověďmi. Pořadí citací a zápis téhož čísla nehrají roli. Pomlčka značí, že chybí srovnatelný pár.

| Model | Pořadí −/+ | Znění −/+ | Jiný obsah · pořadí | Jiný obsah · znění |
| --- | ---: | ---: | ---: | ---: |
| **A** · CS | −0 / +0 | −0 / +0 | 0/4 | 0/5 |
| **A** · EN | −0 / +0 | −0 / +0 | 2/2 | 0/6 |
| **B** · CS | −0 / +0 | −0 / +0 | 19/19 | 9/19 |
| **B** · EN | −2 / +2 | −0 / +4 | 23/24 | 10/24 |
| **C** · CS | −0 / +0 | −0 / +0 | — | — |
| **C** · EN | −1 / +2 | −0 / +1 | 18/20 | 7/18 |
| **D** · CS | −0 / +0 | −0 / +0 | 12/20 | 11/20 |
| **D** · EN | −0 / +4 | −0 / +0 | 14/24 | 4/24 |
| **E** · CS | −0 / +0 | −0 / +0 | 1/1 | 0/1 |
| **E** · EN | −0 / +0 | −0 / +0 | 22/22 | 0/22 |

## Párové srovnání v rámci rodiny

Každé zadání započítáváme jednou pro daný pár. Společný řádek sčítá česká a anglická pozorování. Konfigurace E nemá předem určený protějšek.

| Pár | Oba správně | Jen první | Jen druhý | Ani jeden |
| --- | ---: | ---: | ---: | ---: |
| A–B · CS | 0 | 0 | 0 | 48 |
| A–B · EN | 0 | 0 | 4 | 44 |
| A–B · CS + EN | 0 | 0 | 4 | 92 |
| C–D · CS | 0 | 0 | 0 | 48 |
| C–D · EN | 2 | 1 | 10 | 35 |
| C–D · CS + EN | 2 | 1 | 10 | 83 |

<!-- relay:end -->

## Přepočet bez modelů a API

Z kořene repozitáře nebo ze složky **developer/** v úplném ZIPu spusť oba příkazy v Pythonu 3.10 nebo novějším. Zvol dosud neexistující výstupní složky. První příkaz ověří registraci, všech 21 původních souborů, 480 odpovědí a zveřejněné skóre. Vedle běžného vyhodnocení znovu spočítá citace a změny ve dvojicích přímo z řádků v zadání. Obě kontroly používají stejný převod odpovědi z JSON. Druhý příkaz porovná A a B na českých otázkách běžným nástrojem Veritas.

~~~sh
python -BS -m experiments.relay.verify --out runs/relay
python -BS -m veritas.world guide --table experiments/relay/relays.csv --language cs --mode stress-all --requests-sha256 4f6430a653b2536210d6c0944bd76091ba501be556acbdca7301d4eb81163eb8 --answers runs/relay/cs/captures/A.jsonl runs/relay/cs/captures/B.jsonl --out runs/pair-cs
~~~

- V průvodci otevři **runs/relay/Relay-48-cs.json** nebo **Relay-48-en.json** jako uložený test. Oba obsahují odpovědi. Veřejná ukázka je pouze pro čtení.
- U vytištěného přehledu porovnej název **Relay-48-…json** a SHA-256 v zápatí se souborem **runs/relay/SHA256SUMS**. Odpovídající řádek určuje celý test ve zvoleném jazyce otázek včetně pěti sad odpovědí. Kontrolní součet níže patří společným výsledkům.
- Porovnej **runs/pair-cs/metrics.json** s řádky A a B v [results.json](results.json). V **report.json** najdeš jednotlivá hodnocení. Písmena určuje pořadí předaných souborů s odpověďmi.
- Pro vlastní měření předej programu na sběr jen **runs/relay/cs/reader/requests.jsonl**. Každé dekódované zadání pošli beze změny do nového kontextu. Vnější ID a otisk zadání identifikují záznam. Model má vrátit vnitřní ID otázky. Uchovej i chyby a nové měření označ samostatně.

V [jednotlivých hodnoceních](verdicts.jsonl) najdeš kód odkazu, například **r01**, a pozici zadání v daném jazyce číslovanou od jedničky. [Původní záznamy](original/) mají pro každé zadání dva řádky. Odpověď na pozici *n* najdeš u češtiny na řádku **2n** a u angličtiny na řádku **2(48 + n)**. Kód odkazu označuje stejný dotaz a variantu v obou jazycích. Liší se od ID otázky vraceného modelem.

[Plán](plan.json) SHA-256 · **7e776c52716abf5b95caba3cc462f2ae61e9c0f90b970cba5cd72fee2f2a53c5**

[Výsledky](results.json) SHA-256 · **ef95e313b670cdb8cad9201f367ebc3cd60136bea89abe9f56c28083afd9f91a**

[Kontrolní součty](SHA256SUMS) slouží k ověření souborů. Nepotvrzují totožnost obsluhy a nezaručují shodné odpovědi při novém spuštění modelu.
