# Veritas Table Bench

[English](README.md) · [Jak funguje hodnocení](docs/scoring.md) · [Výsledky](docs/results.md) · [Licence MIT](LICENSE)

**Umí asistent poznat, že si otázka protiřečí?** Veritas kontroluje, zda odpověď odpovídá zdrojové tabulce. Ověřuje číslo, znaménko, jednotku i citované řádky.

V ukázkovém ceníku patří kód **A12** tarifu Start za **490 Kč**. Tarif Plus stojí **690 Kč** a má kód **B07**. U otázky „Kolik stojí A12 Plus?“ je správné upozornit na rozpor a uvést oba řádky. U otázky „Kolik stojí A12 Start?“ stačí částka 490 Kč s citací A12.

## Začni v prohlížeči

1. Stáhni si [START.html](START.html) a otevři ho v prohlížeči. Přehled funguje i bez internetu. Pro výběr otázek a filtrů je potřeba JavaScript.
2. V základní sadě vyber „Pouze ID“ a vyhledej **v002**. Pod tabulkou můžeš přejít na druhou otázku v páru.
3. V sadě „Opravené údaje“ zkus otázku **c017**. Původní kód B60 byl odvolán a nový B61 v tabulce chybí. Pravidlo vrátí hodnotu 0,000 m, i když jde o chybný řádek.
4. Přepínej mezi postupy, zobraz si jednotlivé citace a porovnej rizikové odpovědi s případy, kdy se systém odpovědi zdržel. Ovládání lze přepnout do angličtiny. Text otázky zůstane v původním jazyce.

Čtyři sady obsahují **270 českých a 230 anglických otázek** nad 16 tabulkami. Celkem 202 dvojic se liší v jednom údaji. U dalších 96 otázek chybí kód, název nebo obojí. Dvě tabulky vycházejí ze skutečných údajů o obyvatelstvu z let 2010 a 2020. Všechny otázky vytvořil projekt.

## Spusť vlastní test

Stačí Python 3.10 nebo novější. Z rozbalené složky spusť tyto příkazy. Každý výstup používej s novým názvem složky.

~~~sh
python -m veritas check --suite all
python -m veritas demo --suite stress --out runs/zkouska
python -m veritas build --table examples/tiny.csv --lang cs --out runs/vlastni
python -m veritas demo --suite runs/vlastni --out runs/vysledek
~~~

Otevři soubor **runs/vysledek/report.html**. Příklad pracuje se čtyřmi řádky a vygeneruje dvanáct otázek. Vlastní tabulka musí mít přesně sloupce **id,label,value,unit**. Podrobnosti najdeš v [návodu](docs/usage.md).

## Jak vyhodnotit odpovědi AI

~~~sh
python -m veritas export --suite benchmark --out runs/vstup
python -m veritas score --suite benchmark --track text --run "Astra=examples/astra/predictions.jsonl" --out runs/skore
~~~

Testovanému systému dej pouze obsah složky **runs/vstup**. Instrukce jsou v souboru **TASK.txt**. Druhý příkaz přepočítá původních 120 odpovědí ze základní sady. Pro vlastní vyhodnocení nahraď cestu za rovnítkem svým souborem JSONL a uprav název před rovnítkem. Žádný příkaz nevolá placené API.

Když porovnáváš dvě verze asistenta, zadej parametr **--run** dvakrát, nejdřív původní verzi. Volba **--fail-on-regression** označí ztrátu dříve správné odpovědi i případ, kdy systém nově uvedl nepodložené číslo. V přehledu vyber nový běh a zkus filtry **Zhoršení** a **Opraveno**. Výsledný report obsahuje veškeré vstupy včetně zdrojových tabulek. Nesdílej ho veřejně, pokud obsahuje soukromá data.

## Co výsledky znamenají

Přehled obsahuje dvě jednoduchá vyhledávací pravidla a zaznamenané odpovědi modelu GPT-6.3 Astra Ultra. Po otevření se žádný model nespouští. Otázky sdílejí tabulky, část se liší jen jedním slovem a model viděl více otázek najednou. Z těchto výsledků nelze odvodit přesnost asistenta na libovolných dokumentech.

Podrobné postupy pro [přispěvatele](CONTRIBUTING.md), [pravidla hodnocení](docs/scoring.md), [protokol měření](docs/results.md) a [původ dat](NOTICE.md) jsou v angličtině.
