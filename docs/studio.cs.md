# Veritas Studio pro vývojáře

[English](studio.md) · [První kroky v prohlížeči](../tools/studio/START-CS.txt)

[Zkušební verze 2.0.0-rc2](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v2.0.0-rc2) umožňuje převést chybu v odpovědi nebo v postupu agenta na opakovatelný test.
Pro následující příklady stačí Python 3.10 nebo novější se SQLite. V úplném ZIPu nejdřív přejdi
do složky `developer`. Příkazy počítají s novými výstupními složkami. Žádný z nich nevyžaduje
účet ani přístup k internetu. Na Windows můžeš místo `python` použít `py -3`.

## Otevření bez internetu

V úplném ZIPu po rozbalení otevři `index.cs.html`. Ze zdrojových souborů můžeš vytvořit samotné
Studio pomocí `python -BS -m veritas.studio.webpage ../Studio.html`. Zvol nový název souboru.
Otevři výslednou stránku v prohlížeči se zapnutým JavaScriptem. Před obnovením stránky ulož
soukromý projekt.

Při [pětiminutové zkoušce](studio-tryout.md) dostane dobrovolník pouze čistou kopii Studia a
[zadání](../examples/studio/tryout/TASK.txt). Pozorovatel si nechá formulář u sebe.
Výsledky se nikam automaticky neposílají.

## Od nepovoleného zápisu k opravě

~~~sh
python -m veritas.studio example rollback --out runs/original
python -m veritas.studio replay runs/original/case.json runs/original/trace.json --out runs/summary
~~~

Druhý příkaz má skončit kódem **1**. Otevři `runs/summary/report.html`.
Agent měl označit fakturu společnosti ALFA jako uhrazenou. Ve druhém kroku změnil BETA,
ve třetím změnu vrátil a ve čtvrtém správně označil ALFA. Samotná kontrola konečného stavu
by omyl přehlédla. Simulace neprovádí platby. Původní záznam zůstává ve složce `runs/original`.

Nyní třikrát vyzkoušej pravidlo, které se řídí částkou a měnou. Veritas zkouší odebírat
nepotřebné řádky a ověřuje, že přetrvává stejná chyba. Pak spusť přesné pravidlo na zmenšeném
vstupu a připoj další úlohu, která vyžaduje upřesnění.

~~~sh
python -m veritas.studio reduce runs/original/case.json runs/original/trace.json --policy amount-first --repeats 3 --out runs/small
python -m veritas.studio run runs/small/case.json --policy exact --out runs/checked --private-out runs/capture
python -m veritas.studio regression runs/small/case.json runs/small/trace.json --separate examples/studio/invoice-transfer.json --out runs/kit
cd runs/kit
python -BS -m unittest -v test_regression
~~~

Všechny tři testy mají projít. První kontroluje, že lze ze záznamu znovu doložit chybu.
Druhý a třetí prověřují přiloženou ukázkovou funkci. V `agent.py` ji můžeš nahradit vlastní
důvěryhodnou funkcí `decide`. Vyzkoušej i chybné řešení `from veritas.studio.runner import
amount_first as decide`. Před spuštěním vlastního kódu ho zkontroluj. Pythonový test běží
s oprávněními svého uživatele. Vzor pro GitHub Actions je pouze v `ci.example.yml`.

## Skutečná odpověď se špatnou citací

Vrať se ze složky `runs/kit` o dvě úrovně výš. Místní model zachytil cenu 490 Kč, ale použil
zakázaný řádek P1. Ze záznamu můžeš chybu přehrát i bez vah modelu.

~~~sh
python -BS -m veritas.studio regression experiments/studio_preview/original/table-case.json experiments/studio_preview/original/table.json --separate examples/studio/table-transfer.json --out runs/first-citation
cd runs/first-citation
python -BS -m unittest -v test_regression
~~~

Pevně zadaná odpověď `490 CZK / P2` na dalším vstupu selže. Tentokrát jde o hmotnost
28,25 kg a důkazy ze dvou tabulek. Úspěch dodané vzorové funkce dokládá použitelnost
testu. Případnou opravu skutečného modelu musí potvrdit nové měření. Úlohy přiložené
k testu už jsou známé. Vlastní kontrolní případ si vyber před laděním a uchovej ho odděleně.

## Testy citací

V nabídce **Benchmark → Testy citací** vyber obě pokladny, které dokládají součet 200 Kč.
Pak v části **Výjimka podle data** nech vybraný stejný řádek a přepni den. Cena jízdenky
zůstane 90 Kč, ale změní se platný zdroj. Pod ukázkou můžeš rozbalit původní odpovědi.
U [devíti nových pokusů](../experiments/bench20/CITATIONS.md#dva-testy-citací) uvádíme
výsledky samostatně. Dvě otázky s různým datem sdílejí stejné řádky.

V nabídce **Export** ulož zadání a otevři soubor `case.json` v části **Vlastní tabulka**.
U jízdenky můžeš upravit datum dotazu. Po změně data ověř odpověď znovu. Výjimka vyřadí
daný řádek z výpočtu i z citací. Platí jen pro jedno uvedené datum.

## Vlastní tabulka

Ze složky `developer` můžeš vytvořit stejný příklad jako v prohlížeči.

~~~sh
python -m veritas.studio table examples/studio/prices.csv --selector label --match Aloe --proof one --exclude P1 --out runs/prices
python -m veritas.studio assess runs/prices/case.json --manual examples/studio/wrong-source.json examples/studio/correct-source.json --out runs/shared --private-out runs/detail
~~~

Poslední příkaz vrátí **1**. První odpověď selže na citaci, druhá projde. Otevři
`runs/shared/report.html`. Podrobnost o konkrétním řádku je v `runs/detail/001/result.json`.
Volitelná kontrola formátů umí pro podporovaný profil stejné tabulky porovnat CSV, XLSX,
PDF, JSON, SQLite a PNG. Podrobnosti jsou v [návodu k formátům](studio-formats.md).

## Jak výsledky číst a ukládat

| Kód při hodnocení | Význam |
| --- | --- |
| 0 | Vyhodnocené kontroly prošly. |
| 1 | Záznam dokládá chybu. |
| 2 | Vstup nebo cíl není platný, případně je vadné zadání. |
| 3 | Chybí důkaz k rozhodnutí. Při zmenšování se chybu nepodařilo dostatečně zopakovat. |

Příkazy pro vytvoření podkladů a pro porovnání mají vlastní pravidla. Výsledek porovnání
může být úplný, i když obě odpovědi selhaly. [Podrobnosti](studio-comparison.md)

- Před sdílením prohlédni souhrn, který ukazuje počty a důvody. Soukromé soubory mohou
  obsahovat původní řádky, odpovědi i historii. Vstup pro model obsahuje použitá data.
  Neposílej ho bez oprávnění. Přístupové klíče do projektu nepatří.
- Přes `1.x` můžeš načíst podporované projekty. [Obnova ze starší verze](studio-recovery.md)
  zachová originál i dřívější výsledky. Pro návrat k verzi 1.9.0 slouží `classic/index.cs.html`
  v kořenové složce úplného balíčku.
- [Sbírka](../experiments/bench20/COLLECTION.md) obsahuje 5 000 vývojových úloh. Ve
  [zveřejnitelném pilotu](../experiments/bench20/README.md) najdeš 90 pokusů nad 30 z nich.
  Přepočet nevyžaduje model. Při dalším šíření zachovej [údaje o zdrojích](../experiments/bench20/CREDIT.txt).
- [Šest formátů stejné tabulky](studio-formats.md) pomůže odlišit chybu při čtení od chyby odpovědi.
  Pro analýzu výstupů použij [porovnání a export](studio-comparison.md). K dispozici je i
  [postup nového běhu pilotu](../experiments/bench20/REPLICA.md) a [ověření balíčku](studio-package.md).
- Další návody pokrývají [lokální modely](studio-models.md), [vývojářská rozhraní](studio-adapters.md)
  a [dobrovolnou zkoušku s uživateli](studio-tryout.md). U nových měření odděl první odpovědi,
  další pokusy, výpadky a nehodnotitelné případy.
