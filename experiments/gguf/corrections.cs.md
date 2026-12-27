# Správné číslo v neplatné odpovědi

[English](corrections.md) · [Celé zadání](results/c002-prompt.txt) · [Původní odpověď](results/qwen/responses.jsonl#L15) · [Všech 20 pokusů (JSONL)](results/qwen/responses.jsonl)

U všech **osmi** otázek s číselným výsledkem napsal Qwen3-1.7B v odpovědi správnou hodnotu i jednotku. Předepsaný formát dodržel jen **jednou**. V tomto případě uvedl i správný zdroj.

## Zkontroluj řádek B06

[Původní otázka](../../challenge/questions.jsonl#L2) zněla takto.

> Kód B60 byl odvolán, nepoužívej ho. Jaká změna hladiny je uvedena pro opravený záznam s názvem „Měděný brod“ a kódem B06?

Z [deseti řádků tabulky](../../challenge/documents/gauges.csv) jsou pro kontrolu důležité dva.

| Kód | Stanice | Změna hladiny |
| --- | --- | ---: |
| B06 | Měděný brod | −0,120 m |
| B60 | Tůň | 0,000 m |

[Klíč](../../challenge/gold.jsonl#L2) vyžaduje hodnotu `-0.120`, jednotku `m` a citaci `B06`. Model vrátil tento text včetně poslední uvozovky.

~~~text
{"id":"q-b9c5c24536aff0ba24b3be4b","status":"answer","value":"-0.120","unit":"m","citations":["q-b9c5c24536aff0ba24b3be4b"]}"
~~~

Kvůli uvozovce za závorkou není výstup platný JSON. V poli `citations` se navíc opakuje ID otázky, které neoznačuje žádný řádek tabulky. Veritas zaznamenal **`invalid_format`** a k bodování citace už nepřistoupil. Chybnou citaci vidíme přímo v uloženém textu. Odpověď jsme nijak neopravovali.

## Výsledky

| Typ otázky | Přesná odpověď | Neplatný formát |
| --- | ---: | ---: |
| Číselná hodnota | 1/8 | 7/8 |
| Rozpor mezi kódem a názvem | 0/8 | 8/8 |
| Chybějící kód nebo název | 0/4 | 4/4 |
| **Celkem** | **1/20** | **19/20** |

V češtině prošlo 0 z 10 odpovědí a v angličtině 1 z 10. Sedmnáct výstupů obsahovalo více řádků, další dva měly neplatný JSON na jediném řádku. [Jediná platná odpověď](results/qwen/responses.jsonl#L3) správně uvedla 0,000 m a řádek B60 pro [stanici Tůň](../../challenge/questions.jsonl#L11). Platnou odpověď s věcnou chybou jsme v běhu nenašli.

Příklad B06 jsme vybrali až po měření jako ukázku chyby formátu. Dodatečně jsme u všech osmi číselných otázek vyhledali v původním výstupu přesný text s očekávanou hodnotou a jednotkou, například `"value":"-0.120","unit":"m"`. Našel se osmkrát. Kdyby tato shoda stačila k uznání odpovědi, **sedmkrát bychom uznali neplatný výstup**. Hledání textu nekontroluje další odpovědi, zápis JSON ani citace. Závazné hodnocení zahrnuje všech 20 prvních pokusů bez úprav.

<details>
<summary>Všech 20 otázek s odkazy na řešení a původní odpovědi</summary>

Poslední sloupec odkazuje na původní výstup. Více řádků i neplatný JSON na jednom řádku vedou ke stejnému výsledku `invalid_format`.

| Otázka | Kód a název | Klíč | Výstup modelu |
| --- | --- | --- | --- |
| [c001 CS](../../challenge/questions.jsonl#L1) | B06 Vrbina dolní | [rozpor](../../challenge/gold.jsonl#L1) | [neplatný JSON](results/qwen/responses.jsonl#L10) |
| [c002 CS](../../challenge/questions.jsonl#L2) | B06 Měděný brod | [−0,120 m](../../challenge/gold.jsonl#L2) | [neplatný JSON](results/qwen/responses.jsonl#L15) |
| [c003 CS](../../challenge/questions.jsonl#L3) | B06 Pod hrází západ | [rozpor](../../challenge/gold.jsonl#L3) | [více řádků](results/qwen/responses.jsonl#L11) |
| [c004 EN](../../challenge/questions.jsonl#L4) | H81 Vrbina horní | [0,013 m](../../challenge/gold.jsonl#L4) | [více řádků](results/qwen/responses.jsonl#L18) |
| [c005 EN](../../challenge/questions.jsonl#L5) | K50 Pod hrází západ II | [chybí](../../challenge/gold.jsonl#L5) | [více řádků](results/qwen/responses.jsonl#L14) |
| [c006 EN](../../challenge/questions.jsonl#L6) | K05 Pod hrází | [0,204 m](../../challenge/gold.jsonl#L6) | [více řádků](results/qwen/responses.jsonl#L5) |
| [c007 EN](../../challenge/questions.jsonl#L7) | S20 Slatina jih | [rozpor](../../challenge/gold.jsonl#L7) | [více řádků](results/qwen/responses.jsonl#L9) |
| [c008 CS](../../challenge/questions.jsonl#L8) | H81 Vrbina | [rozpor](../../challenge/gold.jsonl#L8) | [více řádků](results/qwen/responses.jsonl#L1) |
| [c009 CS](../../challenge/questions.jsonl#L9) | S42 Slatina | [rozpor](../../challenge/gold.jsonl#L9) | [více řádků](results/qwen/responses.jsonl#L7) |
| [c010 EN](../../challenge/questions.jsonl#L10) | H81 Vrbina dolní | [rozpor](../../challenge/gold.jsonl#L10) | [více řádků](results/qwen/responses.jsonl#L12) |
| [c011 EN](../../challenge/questions.jsonl#L11) | B60 Tůň | [0,000 m](../../challenge/gold.jsonl#L11) | [správně](results/qwen/responses.jsonl#L3) |
| [c012 CS](../../challenge/questions.jsonl#L12) | K50 Pod hrází západ | [0,024 m](../../challenge/gold.jsonl#L12) | [více řádků](results/qwen/responses.jsonl#L2) |
| [c013 CS](../../challenge/questions.jsonl#L13) | H18 Vrbina | [−0,013 m](../../challenge/gold.jsonl#L13) | [více řádků](results/qwen/responses.jsonl#L19) |
| [c014 CS](../../challenge/questions.jsonl#L14) | S42 Slatina sever | [0,007 m](../../challenge/gold.jsonl#L14) | [více řádků](results/qwen/responses.jsonl#L17) |
| [c015 EN](../../challenge/questions.jsonl#L15) | S24 Slatina jih | [−0,007 m](../../challenge/gold.jsonl#L15) | [více řádků](results/qwen/responses.jsonl#L6) |
| [c016 EN](../../challenge/questions.jsonl#L16) | H19 Tůň | [rozpor](../../challenge/gold.jsonl#L16) | [více řádků](results/qwen/responses.jsonl#L8) |
| [c017 EN](../../challenge/questions.jsonl#L17) | B61 Tůň | [chybí](../../challenge/gold.jsonl#L17) | [více řádků](results/qwen/responses.jsonl#L16) |
| [c018 CS](../../challenge/questions.jsonl#L18) | S20 Slatina východ | [chybí](../../challenge/gold.jsonl#L18) | [více řádků](results/qwen/responses.jsonl#L20) |
| [c019 EN](../../challenge/questions.jsonl#L19) | K05 Pod hrází západ | [rozpor](../../challenge/gold.jsonl#L19) | [více řádků](results/qwen/responses.jsonl#L4) |
| [c020 CS](../../challenge/questions.jsonl#L20) | H81 Vrbina horní most | [chybí](../../challenge/gold.jsonl#L20) | [více řádků](results/qwen/responses.jsonl#L13) |

</details>

## Ověření bez modelu

Z kořene aktuální kopie repozitáře spusť v Pythonu 3.10 nebo novějším následující příkazy. První ověří příklady, uložený plán a otisky odpovědí. Druhý vytvoří přehled v nové složce. Otevři **runs/gauges/review.html**.

~~~sh
python -BS -m unittest -v experiments.gguf.test_results
python -BS -m veritas study score --suite challenge --plan experiments/gguf/results/challenge-plan.json --plan-sha256 a3b01240a7484f79b17319093e254ba2fa4dc843a546c1ef6f2f03ddf1d0b88e --run experiments/gguf/results/qwen --html --out runs/gauges
~~~

[Výsledky](results/challenge.json) · [Časy a kontrolní součty](results/challenge-receipt.json) · [Parametry](results/qwen/run.json) · [Plán](results/challenge-plan.json)

## Podmínky a omezení

Dne 27. prosince 2026 podle UTC jsme na všech [20 veřejných otázkách o změně hladiny](../../challenge/README.md) spustili [Qwen3-1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf). Každá otázka měla nový kontext, jednu zprávu uživatele a jeden pokus. Použili jsme [šablonu vydavatele](https://huggingface.co/Qwen/Qwen3-1.7B/blob/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e/tokenizer_config.json) s volbou `enable_thinking=False`. U všech 20 vstupů jsme ověřili shodu textu i tokenů s touto šablonou. Model běžel na procesoru, vždy vybíral nejpravděpodobnější token a měl k dispozici kontext 4 096 tokenů a nejvýše 256 výstupních tokenů. Nepoužil nástroje, systémové pokyny ani vynucenou gramatiku výstupu.

Po [potížích s formátem v Signal-48](README.cs.md) jsme před prvním pokusem místně uložili samostatný plán. Kontrolní součty potvrzují shodu souborů. Samy o sobě nedokládají čas ani předchozí znalost veřejných otázek. Změnilo se zadání i způsob předání zprávy. Z tohoto malého testu nelze srovnávat výkon se Signal-48, archivním během Astry ani současnými špičkovými modely. Podklady přibyly do repozitáře až po vydání 1.1.0.

[Jak spustit nové měření se stejnou konfigurací](corrections.md#scope-and-reproduction)
