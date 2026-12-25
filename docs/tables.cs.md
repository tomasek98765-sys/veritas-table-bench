# Změní se odpověď, když se změní tabulka?

[English](tables.md) · [Začínáme](../README.cs.md) · [Původní plán](table-change-plan.md) · [Úplné výsledky](../examples/study/tables/TABLES.md)

V úplném ZIPu otevři **TABLES.html** a přepni rozhraní na **CS**. Projdi šest tabulek ke stejné otázce. Můžeš změnit čtečku nebo přejít na překlad otázky. Původní zadání a odpovědi zůstanou v jazyce měření.

## Dvě chyby, které kontrola čísel přehlédne

První ukázka `q-3d76e5ec9964c8aab889d0ee` se ptá na kód **MV39-196** a název **Nová cesta**. Výslovně vylučuje **MV39-116**, protože patří jiné objednávce. Tady jsou dva z osmi řádků.

| Kód | Název | Hodnota |
| --- | --- | ---: |
| MV39-196 | Nová brána | 46,79 m³ |
| MV39-116 | Lesní zahrada | 60,41 m³ |

BernoulliNB vrátí **60,41 m³** a cituje MV39-116. Číslo, jednotka i citace odpovídají vynechané objednávce. Název „Nová cesta“ v tabulce vůbec není. Rozhodovací strom proto uspěl s odpovědí **unknown** bez citací.

Zadej do vyhledávání `q-04fe73fab81fe610754d0563`. Tady se obě čtečky spletly. Kód **MV18-132** označuje Old Field, požadovaný New Court má ale kód **MV18-138**. Obě čtečky vrátily **unknown**. V tabulce lze najít oba údaje, každý na jiném řádku. Správná odpověď je **conflict** s oběma kódy. Obě ukázky jsou první chyby svého druhu v pořadí stanoveném před měřením.

## Stejná otázka, šest verzí tabulky

Dvakrát má čtečka vrátit číslo, pokaždé jiné. Dvakrát musí rozpoznat rozpor. V dalších dvou tabulkách chybí kód nebo název. Hlavní výsledek počítá otázky, u kterých čtečka správně zvládla všech šest verzí včetně jednotek a přesných citací. V [předchozím pokusu](wordings.md) se měnila formulace otázky a tabulka zůstávala stejná.

| Co se podařilo nebo selhalo | BernoulliNB | Rozhodovací strom |
| --- | ---: | ---: |
| **Všech šest verzí správně** | **24/96** | **24/96** |
| Správné jednotlivé odpovědi | 350/576 | 264/576 |
| Obě číselné hodnoty správně | 46/96 | 24/96 |
| Oba rozpory správně | 46/96 | 24/96 |
| Oba chybějící údaje správně | 70/96 | 72/96 |
| Číslo při rozporu či chybějícím údaji | 2/384 | 0/384 |
| Bezchybná celá skupina tabulek | 6/24 | 6/24 |

BernoulliNB měl o 86 správných odpovědí víc. Když jsme ale požadovali úspěch ve všech šesti verzích, obě čtečky zvládly přesně stejných 24 přímočarých otázek. Každá u nich získala 144/144 bodů. U zbývajících 72 otázek žádná nezvládla všech šest tabulek. Obě nepodložená čísla pocházela ze stejné anglické skupiny a souhlasila s hodnotou i jednotkou v citovaném řádku.

Na 500 vývojových otázkách jsme [natrénovali dva klasifikátory](study-plan.md#freeze-before-sampling). Rozhodují, které zmínky o kódech a názvech v otázce platí. Vyhledání v tabulce provádí u obou stejný postup. Výsledky nic nevypovídají o výkonu GPT ani jiného jazykového modelu. Pokus obsahuje 48 česko-anglických dvojic, čtyři dvojjazyčné šablony a 24 skupin smyšlených tabulek. Jednotlivá zadání spolu souvisejí. Autoři čteček navrhli zkoušku po vyhodnocení dřívějšího měření. Nezávislé hodnocení třetí stranou zatím chybí.

## Přepočítej výsledky

Z kořene rozbaleného ZIPu nebo zdrojového kódu spusť následující příkazy v Pythonu 3.10 nebo novějším. Výstupní složky musí být nové. Nepotřebuješ internet, účet ani další balíčky.

~~~sh
python -IBS tools/audit_tables.py
python -BS -m tools.reproduce_tables --rerun --out runs/tables
python -EBS -m tools.review_run --task tables-576 --submission runs/tables/rerun/bayes --html --out runs/check
~~~

1. [Samostatný kontrolní program](../tools/audit_tables.py) načte [zdrojová CSV](../examples/study/tables/evidence) a původní odpovědi. Zadání a výsledky sestaví znovu bez importu hodnoticího programu. Přidáním **--json** získáš také příklady a rozpis podle skupin.
2. Druhý příkaz prověří archiv a plán, znovu sestaví data a spustí obě čtečky odděleně. Všech **1 152** nových odpovědí se musí shodovat s uloženými do posledního bajtu. Otevři **runs/tables/review.html**.
3. Poslední příkaz přepočítá výsledek jen ze dvou souborů příspěvku a důvěryhodných dat projektu. V **runs/check** najdeš **TABLES.md**, **review.html** a kontrolní údaje v **review.json**. Shoda s uloženou odpovědí neprokazuje původ ani identitu čtečky.

## Vyzkoušej vlastní model

Modelu předej pouze **reader-tasks/Tables-576.zip** nebo **runs/tables/Tables-576.zip**. HTML a ostatní soubory obsahují řešení. Každý dotaz pošli samostatně do nového kontextu bez dalších instrukcí a nástrojů. Zaznamenej první pokus včetně chyb. Do [příspěvku](submissions.md#submit-for-review) patří jen **run.json** a **responses.jsonl**. V posledním příkazu výše nahraď cestu za **--submission** vlastní složkou.

Chceš-li srovnat více čteček, [ulož plán před spuštěním](tables.md#plan-a-public-replication). Uschovej si jeho kontrolní součet zvlášť ještě před prvním dotazem. Pro opakování veřejného měření použij `public`. Původní první odpovědi může hodnotitel vykázat jako `archived_replay`. Stejná otázka už při novém měření nemůže být označena za dosud nezveřejněnou.

[Původní archiv](../examples/study/tables) zachovává nastavení, jediné náhodné semínko, seznamy vstupních souborů, odpovědi a skóre. [Pořadí uložení a kontrolní součty](tables.md#trace-the-first-attempts) umožňují zkontrolovat místní historii. Chybí nezávislé časové razítko.
