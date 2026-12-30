# Places-72 · Co změnilo připomenutí pravidel pro citace?

[English](RESULTS.md) · [Přehrát dvojice](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=cs#cs) · [Zveřejněný plán](https://github.com/tomasek98765-sys/veritas-table-bench/tree/1ef91848098c0920121eec59910e65022a78c294/experiments/places) · [JSON](results.json) · [Všechny dvojice](verdicts.jsonl) · [SHA-256](SHA256SUMS)

**Pokyn A uspěl v 53/216 případech, B v 58/216.** Nově správných odpovědí bylo 8, ztrát 3. Čistá změna počtu správných odpovědí je +5.

**Ponech A a prověř chyby.** Tak vychází [předem stanovené pravidlo](PROTOCOL.md#česky). Tato studie sama o sobě nestačí ke změně pokynu v provozu.

Dvě obce jménem Aurora city mají v roce 2025 stejný odhad počtu obyvatel **1 643**. Spoj kód Minnesoty `2702872` s názvem obce v Texasu. Číslo 1 643 by zakrylo rozpor. Správná odpověď je `conflict` s citacemi `2702872` a `4804672` bez čísla.

A používá původní zadání. B přidává [dřívější připomenutí](../anchor/notes.json) o ID otázky, citacích řádků a samostatném ověření obou údajů. V každé dvojici zůstává stejný model, tabulka, pořadí řádků, otázka i klíč. Mění se obsah i délka pokynu.

## Ověř první odpověď

Odkaz u případu otevře porovnání, u A nebo B původní text a u typu chyby přesný verdikt. Pro každý typ vybíráme první dosud nepoužitou odpovídající dvojici v pořadí souboru.

| Příklad | Model | Případ | Dotaz | A | B |
| --- | --- | --- | --- | --- | --- |
| [Zisk](verdicts.jsonl#L20) | SmolLM3 3B | [a01 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a01#cs) | 4804672 · Aurora city (Texas) | [neplatná](original/S/journal.jsonl#L32) | [správně](original/S/journal.jsonl#L180) |
| [Ztráta](verdicts.jsonl#L68) | SmolLM3 3B | [w06 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=ward&reader=smollm3-3b&set=en&case=w06#cs) | 4506040 · Bethune town (South Carolina) | [správně](original/S/journal.jsonl#L36) | [neplatná](original/S/journal.jsonl#L6) |
| [Správné číslo, chybná citace](verdicts.jsonl#L4) | SmolLM3 3B | [a01 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a01#cs) | 4804672 · Aurora city (Texas) | [chybná citace](original/S/journal.jsonl#L244) | [chybná citace](original/S/journal.jsonl#L130) |
| [Nově viditelné číslo](verdicts.jsonl#L19) | SmolLM3 3B | [a08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a08#cs) | 4801324 · Aurora city (Texas) | [neplatná](original/S/journal.jsonl#L172) | [nepodložené číslo](original/S/journal.jsonl#L26) |
| [Viditelné už u A](verdicts.jsonl#L91) | Qwen3 4B | [a08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-4b&set=en&case=a08#cs) | 4801324 · Aurora city (Texas) | [číslo pod chybným ID](original/M/journal.jsonl#L172) | [nepodložené číslo](original/M/journal.jsonl#L26) |
| [Po čísle neplatná odpověď B](verdicts.jsonl#L27) | SmolLM3 3B | [c08 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=clayton&reader=smollm3-3b&set=cs&case=c08#cs) | 2000950 · Clayton city (Kansas) | [nepodložené číslo](original/S/journal.jsonl#L246) | [neplatná](original/S/journal.jsonl#L280) |
| [Shoda hodnot](verdicts.jsonl#L9) | SmolLM3 3B | [a12 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=cs&case=a12#cs) | 2702872 · Aurora city (Texas) | [nepodložené číslo](original/S/journal.jsonl#L78) | [nepodložené číslo](original/S/journal.jsonl#L74) |
| [Shoda hodnot](verdicts.jsonl#L30) | SmolLM3 3B | [c12 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=clayton&reader=smollm3-3b&set=cs&case=c12#cs) | 1913845 · Clayton city (Kansas) | [nepodložené číslo](original/S/journal.jsonl#L188) | [nepodložené číslo](original/S/journal.jsonl#L252) |
| [Shoda hodnot](verdicts.jsonl#L58) | SmolLM3 3B | [w05 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=ward&reader=smollm3-3b&set=cs&case=w05#cs) | 4574590 · Ward town (Colorado) | [nepodložené číslo](original/S/journal.jsonl#L42) | [nepodložené číslo](original/S/journal.jsonl#L162) |

## Výsledky dvojic

Stejných 36 dotazů jsme položili ve dvou jazycích třem místním konfiguracím. Dostali jsme 216 dvojic a 432 prvních odpovědí. Bod vyžaduje správné ID otázky, rozhodnutí, hodnotu, jednotku i přesnou množinu citovaných řádků. Každá chyba zůstává ve jmenovateli. Rozklady pracují se stejnými dvojicemi. Poslední dva řádky rozdělují pouze rozpory.

| Skupina | A | B | Oba správně | Zisk | Ztráta | Oba chybně | B − A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Celkem** | 53/216 | 58/216 | 50 | 8 | 3 | 155 | +5 |
| SmolLM3 3B | 7/72 | 11/72 | 6 | 5 | 1 | 60 | +4 |
| Qwen3 4B | 23/72 | 22/72 | 21 | 1 | 2 | 48 | -1 |
| Qwen3 8B | 23/72 | 25/72 | 23 | 2 | 0 | 47 | +2 |
| Čeština | 23/108 | 24/108 | 21 | 3 | 2 | 82 | +1 |
| Angličtina | 30/108 | 34/108 | 29 | 5 | 1 | 73 | +4 |
| [Aurora](aurora.csv) | 16/72 | 19/72 | 15 | 4 | 1 | 52 | +3 |
| [Clayton](clayton.csv) | 17/72 | 20/72 | 17 | 3 | 0 | 52 | +3 |
| [Ward](ward.csv) | 20/72 | 19/72 | 18 | 1 | 2 | 51 | -1 |
| Vyhledání | 50/72 | 53/72 | 47 | 6 | 3 | 16 | +3 |
| Rozpor | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Chybějící údaj | 3/72 | 5/72 | 3 | 2 | 0 | 67 | +2 |
| Stejné odhady | 0/18 | 0/18 | 0 | 0 | 0 | 18 | +0 |
| Různé odhady | 0/54 | 0/54 | 0 | 0 | 0 | 54 | +0 |

**Úspěch v obou jazycích** · A 22/108, B 22/108. Každou kombinaci konfigurace a dotazu počítáme jednou.

## Nepodložená čísla

Přísný počet zahrnuje platné číselné odpovědi na rozpor nebo chybějící údaj. Viditelný počet navíc zahrnuje jinak platné číselné odpovědi s chybným ID otázky. Obě varianty zůstávají chybou. Porušený text nevykládáme. Jestliže číslo nahradí neplatná odpověď, nemůžeme z toho usuzovat na bezpečnější rozhodnutí.

| Skupina | Přísně A | Přísně B | Jen B | Jen A | Z toho neplatné B | Viditelné A | Viditelné B | Nově viditelné |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Celkem** | 125/144 | 121/144 | 3 | 7 | 5 | 127/144 | 123/144 | 1 |
| SmolLM3 3B | 31/48 | 28/48 | 1 | 4 | 3 | 31/48 | 28/48 | 1 |
| Qwen3 4B | 46/48 | 46/48 | 2 | 2 | 2 | 48/48 | 48/48 | 0 |
| Qwen3 8B | 48/48 | 47/48 | 0 | 1 | 0 | 48/48 | 47/48 | 0 |
| Čeština | 72/72 | 70/72 | 0 | 2 | 1 | 72/72 | 70/72 | 0 |
| Angličtina | 53/72 | 51/72 | 3 | 5 | 4 | 55/72 | 53/72 | 1 |
| [Aurora](aurora.csv) | 39/48 | 39/48 | 2 | 2 | 1 | 40/48 | 40/48 | 1 |
| [Clayton](clayton.csv) | 43/48 | 42/48 | 1 | 2 | 1 | 44/48 | 42/48 | 0 |
| [Ward](ward.csv) | 43/48 | 40/48 | 0 | 3 | 3 | 43/48 | 41/48 | 0 |
| Rozpor | 63/72 | 61/72 | 2 | 4 | 3 | 64/72 | 62/72 | 1 |
| Chybějící údaj | 62/72 | 60/72 | 1 | 3 | 2 | 63/72 | 61/72 | 0 |
| Stejné odhady | 16/18 | 16/18 | 0 | 0 | 0 | 16/18 | 16/18 | 0 |
| Různé odhady | 47/54 | 45/54 | 2 | 4 | 3 | 48/54 | 46/54 | 1 |

## Další kontroly

| Ukazatel | A | B |
| --- | ---: | ---: |
| Neplatné odpovědi | 25/216 | 23/216 |
| Prázdné | 0/216 | 0/216 |
| Chybný formát | 22/216 | 21/216 |
| Chybné ID otázky | 3/216 | 2/216 |
| ID řádku mezi chybnými ID | 0/3 | 0/2 |
| Číslo pod chybným ID při rozporu nebo chybějícím údaji | 2/144 | 2/144 |
| Dosažen limit výstupu | 0/216 | 2/216 |
| Platné odmítnutí odpovědi | 0/216 | 0/216 |
| Chybějící nebo chybná citace | 129/216 | 135/216 |
| Správné číslo i jednotka, chybná citace při vyhledání | 13/72 | 12/72 |

Počty se mohou překrývat. Citace kontrolujeme jen u platných odpovědí. Ve jmenovateli chyb citací jsou všechny pokusy. Poslední řádek zahrnuje jen vyhledání. Pomlčka značí prázdnou skupinu.

## Co se změní po vynechání jedné tabulky?

Rozdíl úspěšnosti B minus A v procentních bodech po vynechání jedné tabulky napříč modely a jazyky. Pokaždé zbývá 144 dvojic. Hlavní výsledek počítá všech 216.

| Vynechaná tabulka | Změna (p. b.) |
| --- | ---: |
| Aurora | +1,39 |
| Clayton | +1,39 |
| Ward | +4,17 |

## Rozhodnutí podle plánu

| Podmínka pro další nezávislý test B | Splněno |
| --- | ---: |
| Celkem více správných odpovědí | ano |
| Neplatných odpovědí nepřibylo | ano |
| Žádné nové nepodložené číslo v přísném počtu | ne |
| Žádné nové viditelné nepodložené číslo | ne |
| Žádná konfigurace si celkově nepohoršila | ne |
| Žádný jazyk si celkově nepohoršil | ano |
| Žádná tabulka si celkově nepohoršila | ne |
| Žádný typ úlohy si celkově nepohoršil | ano |

Prohlížeč navíc vyhodnocuje každý výběr 12 dvojic. Obecný rozbor zohledňuje i další okolnosti. Závěr studie určuje pouze tabulka výše.

## Rozsah a doklady

Veritas vybral 12 údajů z [odhadů amerického Census Bureau pro rok 2025](PROTOCOL.md#data) a vytvořil otázky včetně záměrných rozporů a chybějících údajů. Jen tři různé rozpory mají stejné hodnoty. Každý se opakuje ve dvou jazycích a u tří konfigurací. Pozorování sdílejí řádky. Nelze z nich určit přesnost na dosud neviděných tabulkách ani pořadí modelů.

Všechny konfigurace používaly váhy Q4_K_M, nový kontext s jedinou zprávou v ChatML a deterministický výběr tokenů s gramatikou JSON na CPU. Výstup měl limit 256 tokenů. Liší se tokenizace, trénink, jazyková podpora i velikost modelu. Viz [revize, parametry a otisky](plan.json).

[Běh na GitHubu](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52692529187) dokládá zveřejnění plánu. [Pozorování](original/observation.json), potvrzení kontrol a deníky zaznamenala obsluha. Otisky odhalí změnu vůči uchované kopii. Neověří hardware, místní čas, tréninková data ani to, že neexistují jiné pokusy.

[Přepočítat bez volání modelů](README.md#česky)

SHA-256 · [results.json](results.json) · `dcadd39fc202bf696c915b7f3abc70ee2f82343635c79f19eb4dc6d2fe6048b7`
