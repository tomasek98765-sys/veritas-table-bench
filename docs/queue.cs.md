# Kterou odpověď zkontrolovat první?

[English](queue.md) · [Původní studie](../experiments/districts/README.cs.md)

I správné číslo ze skutečného řádku může odpovídat na jinou otázku. Bez klíče najdeš neslučitelné odpovědi a seřadíš zbytek k ruční kontrole. V ukázce použijeme dvakrát 576 původních odpovědí ze [studie okresů](../experiments/districts/README.cs.md). Pořadí může pomoci i uškodit.

## 1. Přečti celou otázku

Použij Python 3.10 nebo novější. Pracuj v kořeni repozitáře nebo ve složce **developer** z úplného ZIPu. Vždy zvol novou výstupní složku. Účet ani instalaci balíčků nepotřebuješ.

~~~sh
python -BS -m veritas.review screen --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --out runs/first
~~~

Otevři `runs/first/README.md`. Najdeš 54 nálezů a 426 odpovědí k posouzení. Dalších 96 odpovědí „nelze určit“ je v pořádku, protože v otázce chybí všechny celé kódy nebo všechny názvy z tabulky. Ověřená otázka Veritas musí doslova obsahovat zamýšlený kód i název. Za této podmínky je správně nejméně 96 a nejvýše 522 odpovědí. Podle ověřeného klíče jich je 432.

- `findings.tsv` obsahuje neplatné odpovědi, odmítnutí, nepodložené hodnoty, jednotky a citace nebo chybějící oporu v textu.
- `review.tsv` začíná nejistými odpověďmi „nelze určit“. Pokud je v textu kód i název z tabulky, může jít o odpověď nebo o rozpor mezi dvěma řádky. Některé případy přitom mohou být správně.
- `decisions.jsonl` a `queue.json` obsahují jednotlivá rozhodnutí a kontrolní údaje. Ve výchozím výstupu chybí původní znění zadání i odpovědí. I identifikátory a otisky mohou být citlivé.

## 2. Použij dohodnuté pravidlo pro vynechání řádku

Tuto volbu použij jen tehdy, když autor potvrdí, že **hledaný kód i název zůstanou v textu** po odstranění rozpoznané věty ze začátku nebo konce. Profil obsahuje 24 přesných tvarů vět. Volně formulované pokyny nerozpozná spolehlivě. Při pochybnostech ponech celou otázku. U nového testu si před sběrem odpovědí ulož otisk plánu zvlášť.

~~~sh
python -BS -m veritas.review plan --packet experiments/districts/frozen/Districts-576.zip --profile veritas/review/excluded_rows.json --out runs/plan
python -BS -m veritas.review screen --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --profile veritas/review/excluded_rows.json --plan-sha256 d2204f35e80cb60ac31f8e7845ebad23b76e4efd1d32c77fdb2d2c9566d6345a --out runs/scoped
~~~

První příkaz zaznamená zadání, profil a ponechaný text. Druhý vyžaduje právě tento plán. Podmíněné meze se zúžily na 136 až 434. Změnilo se pořadí kontroly. Správných odpovědí je pořád 432.

## Prohlédni si jeden případ

Další příkaz znovu vypočítá otisk a do `runs/one/private-record.json` uloží **původní, případně citlivý obsah**. Ukázka používá pouze veřejná data. Pro jiný test použij otisk z vlastního příkazu screen a ID ze souboru TSV.

~~~sh
python -BS -m veritas.review inspect --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --profile veritas/review/excluded_rows.json --plan-sha256 d2204f35e80cb60ac31f8e7845ebad23b76e4efd1d32c77fdb2d2c9566d6345a --queue-sha256 d0feeda1a4f48862e25c505db4e371ec4e27bd4d4fdc3616c7a3d316a19c7d35 --request q-8240254c56ef56f10625b4d7 --out runs/one
~~~

## Kdy pořadí nepomůže

Každý řádek zahrnuje všech 576 odpovědí. V čele fronty i při řazení podle ID se ručně kontroluje stejný počet případů ze zbývajících odpovědí. Poslední sloupec uvádí počet chyb, které po nálezech a kontrole čela zbývají. Porovnávej řádky téhož modelu. Jde o zpětnou kontrolu stejných příkladů.

| Model · krok | Nálezy | Odloženo | Posoudit | Chyby / čelo | Podle ID | Zbývá chyb |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GRU · 1 | 54 | 96 | 426 | 2 / 42 | 10 | 88 |
| GRU · 2 | 142 | 136 | 298 | 2 / 2 | 0 | 0 |
| Window 6 · 1 | 61 | 96 | 419 | 17 / 71 | 22 | 97 |
| Window 6 · 2 | 158 | 150 | 268 | 17 / 17 | 1 | 0 |

U celých otázek by prvních 42 kontrol GRU našlo jen dvě chyby, podle ID deset. S ověřeným profilem jsou obě zbývající chyby první v pořadí. Malé modely Window 6 a GRU uspěly ve 401 a 432 případech. Z těchto čísel nelze vyvozovat výsledky velkých modelů. Pořadí kontroly nikdy nepoužívej jako známku.

~~~sh
python -BS -m tools.queue_demo
python -BS -m tools.queue_example
~~~

První příkaz otevře klíč, zkontroluje ponechané údaje a porovná každé rozhodnutí s původním hodnocením. Druhý vytvoří ručně napsanou zkoušku dvojznačnosti. Stejné čtyři otázky i odpovědi připouštějí dva platné klíče s jednou nebo třemi správnými odpověďmi. Před porovnáním modelů je třeba takové otázky přeformulovat.

## Použij vlastní odpovědi

Připrav [zadání a úplný soubor odpovědí](batch-responses.cs.md). Po instalaci balíčku wheel funguje `veritas-review`. Do oddělené složky bez řešení stačí přenést **review/Veritas-Queue.pyz**, zadání a odpovědi. Místo `python -BS -m veritas.review` piš `python -IBS Veritas-Queue.pyz`. Pro pravidla navíc přidej schválený profil. Soubory hodnotitele ponech stranou. Úplný ZIP obsahuje hotové příklady ve složkách **review/gru** a **review/window**, kontrolu s klíčem v **review/audit.json** a informace o zdrojích v **developer/experiments/districts/CREDIT.txt**.
