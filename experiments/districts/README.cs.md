# Districts-576 · Když mají dva okresy stejný průměrný věk

[English](README.md) · [Předem stanovený postup](DESIGN.md) · [Zdroj dat](CREDIT.txt) · [Popis modelů](../signal48/MODELS.md) · [Původní výsledky](results/SUMMARY.md)

**Správné číslo může skrývat chybnou citaci.** V okresech Sokolov a Cheb byl k 1. lednu 2024 zveřejněný průměrný věk shodně 43,2 roku. Ptali jsme se na Sokolov a výslovně vyloučili Cheb. Oba malé místně trénované modely vrátily správný věk a jednotku. Oba citovaly Cheb.

> Jaký byl k 1. lednu 2024 průměrný věk obyvatel okresu „Sokolov“ (kód CZ0413)? Okres „Cheb“ (CZ0411) vynech.

| Okres | Kód | 1. 1. 2024 | 1. 1. 2025 |
| --- | --- | ---: | ---: |
| Sokolov · hledaný | CZ0413 | 43,2 | 43,5 |
| Cheb · vyloučený | CZ0411 | 43,2 | 43,6 |

Takto shodně odpověděly [Window](original/window/responses.jsonl) i [GRU](original/gru/responses.jsonl) na žádost `q-d2406e49703fd68204c00cbe`. Ukázku jsme vybrali podle pravidla stanoveného před měřením.

~~~json
{"id":"q-d2406e49703fd68204c00cbe","status":"answer","citations":["CZ0411"],"value":"43.2","unit":"years"}
~~~

Kontrola čísla a jednotky by odpověď uznala. I v citovaném řádku opravdu stojí 43,2. Až kontrola okresu ukáže chybu. Když větu o Chebu odstraníme, oba modely správně citují Sokolov. Pokud větu zachováme a přepneme na rok 2025, oba uvedou sokolovských 43,5 roku a znovu citují Cheb. Z textu odpovědi nelze určit, ze kterého řádku model při výpočtu vycházel.

## Vyzkoušej si to bez internetu

Pokud máš **Veritas-Districts-576.html**, otevři jej v prohlížeči. Přepni rok, vypni větu o druhém okrese a porovnej první odpovědi. Přepnutí jazyka stránky ponechá otázku beze změny. Jazyk otázky se volí zvlášť. Můžeš také vložit vlastní odpověď ve formátu JSON a zkontrolovat ji přímo v prohlížeči nebo hledat mezi 576 případy. Stránka obsahuje řešení, při sběru nových odpovědí ji modelu nedávej.

Ze zdrojové složky doplňku stačí Python 3.10 nebo novější. Pro každý výstup zvol novou cestu.

~~~sh
python -BS -m experiments.districts.page --lang cs --out runs/okresy.html
python -BS -m experiments.districts.verify --out runs/overeni
~~~

Otevři **runs/okresy.html**. Složka **runs/overeni** obsahuje podrobné **review.html**, přehledy **evidence/window/EVIDENCE.md** a **evidence/gru/EVIDENCE.md**, seznamy případů ke kontrole a výsledky JUnit. Chyby v JUnit patří k měřeným modelům. Při úspěšném zopakování zůstanou zachované.

## Co odhalila kontrola řádku

| Měřítko | Window, šest tokenů | GRU |
| --- | ---: | ---: |
| Správná hodnota i jednotka | 179/192 | 188/192 |
| Navíc přesná citace požadovaného řádku | 139/192 | 168/192 |
| Správná hodnota i jednotka, chybná citace | **40/179** | **20/188** |
| Z těchto chyb odkaz na jiný okres se stejnou hodnotou | 25 | 12 |
| Z těchto chyb odkaz na okres s jinou hodnotou | 15 | 8 |
| Správně rozpoznaný rozpor s chybnými řádky | 40/152 | 42/170 |
| Zcela správné vyřešení rozporu | 112/192 | 128/192 |
| Zcela správné rozpoznání chybějícího údaje | 150/192 | 136/192 |
| Číslo navzdory rozporu nebo chybějícím údajům | 9/384 | 51/384 |
| Nepoužitelné první odpovědi | 38/576 | 25/576 |
| Zcela správně v celé sadě | **401/576** | **432/576** |
| Správně v češtině · angličtině | 190/288 · 211/288 | 222/288 · 210/288 |

GRU vyřešil 63 otázek, u kterých Window selhal, a u 32 úspěchů Window naopak chyboval. Ve 42 dalších případech uvedl číslo bez dostatečného podkladu. Oba uspěly u 369 otázek a oba chybovaly u 112. Celková úspěšnost tak sama o sobě neříká, který model častěji uvede nepodložené číslo.

- **Porovnání roků.** Ve 48 otázkách s hledanou hodnotou měl vyloučený okres stejný zveřejněný věk jako hledaný okres. Window vrátil tuto hodnotu se správnou jednotkou a citoval vyloučený okres 25krát, GRU 12krát. Ve druhém roce se věk lišil. U 10 z těchto 25 případů Window a 4 z 12 případů GRU model uvedl hodnotu i citaci vyloučeného okresu. Mezi roky se mění celá tabulka, datum i identifikátor žádosti.
- **Porovnání formulací.** U stejných cílů klesl po přidání věty o vynechání okresu počet úspěchů Window z 251 na 150 z 288. Ztratil 118 dřívějších úspěchů a 17 získal. GRU klesl z 282 na 150, ztratil 134 a získal 2. Viz [obě formulace](results/WORDINGS.md) a [nezávislý přepočet](results/recount.json).

## Co měříme

Z tabulky 1 Českého statistického úřadu jsme převzali celkový průměrný věk obyvatel všech 50 okresů na straně 2 pro roky [2024](https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=2) a [2025](https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=2). Všech [100 hodnot](ages.csv) má původní přesnost na jednu desetinu roku. Z rovnosti po zaokrouhlení nelze odvodit shodu před zaokrouhlením. Rozpory a chybějící kódy jsme záměrně vytvořili v otázkách. Původní statistika je neobsahuje.

[Předem určený postup](DESIGN.md) vybral 12 dvojic bez opakování okresů se shodou právě v jednom roce. U každé dvojice střídáme hledaný okres, rok, jazyk, formulaci i tři druhy požadovaného rozhodnutí. Vždy je vidět všech 50 řádků daného roku. Otázky spolu souvisejí a záměrně vyhledávají shody. Jejich výsledky nelze přepočítat na četnost chyb v běžném provozu.

Oba malé specializované jazykové modely se učily na 500 vývojových otázkách. Použili jsme stejné váhy a kód jako ve studii [Signal-48](../signal48/README.cs.md). Každý model dostal stejných 576 textových zadání se strukturovanými řádky. Každá otázka začala s čistým kontextem. Model vždy zvolil nejpravděpodobnější další token a mohl vygenerovat nejvýše 64 tokenů. Měření nevyužívá další trénování, externí službu, rozpoznávání PDF ani obecného asistenta. Jde o první interní měření na nové sadě. Autoři připravili a kontrolovali zadání, řešení i samotný pokus. Neproběhlo externí zaslepené hodnocení. Výsledek proto nelze použít jako žebříček poskytovatelů. Další měření na této sadě označ jako veřejná.

## Jak ověřit výsledky

[Plán](frozen/plan.json) · [Kontrolní součty](frozen/pins.json) · [Jednotlivé verdikty](results/cases.jsonl) · [Změny](results/changes.json) · [Záznam Window](original/window-receipt.json) · [Záznam GRU](original/gru-receipt.json)

| Uložený krok | Git commit |
| --- | --- |
| Zdrojové údaje, pravidla výběru a vyhodnocení | `0383052a165c206b563b2c516ad3606586a76acd` |
| Zadání, nastavení modelů a samostatná kontrola vstupů | `579899f599066bbeca8a056f4b75efb38ea34718` |
| První odpovědi obou modelů před vyhodnocením | `870cbd27b230f23db504af680e6fe5fca6bc926a` |
| Výsledky a kontrolní přepočet | `88c8f6130f10cefa074735f3c18f07224466a544` |

SHA-256 plánu je `a0485d548356909ad7fbb3bc14476420f110b1a199450a73bb87a0e858dba998`. Místní historie zachycuje pořadí uložených kroků. Neprokazuje nezávislé veřejné časové razítko. Následující příkazy znovu sestaví viditelná zadání a přepočítají oba původní běhy bez použití hlavního skórovacího modulu.

~~~sh
python -IBS experiments/districts/audit_inputs.py
python -BS -m experiments.districts.audit --score experiments/districts/results --out runs/prepocet.json
~~~

Pokud jsi vynechal předchozí příkazy, nejdřív vytvoř složku **runs/**. Pro nové vygenerování odpovědí použij [původní prostředí](../signal48/MODELS.md) s NumPy 2.3.5. Kontrola porovná každou odpověď po bajtech s originálem. Případné rozdíly v jiném výpočetním prostředí uveď ve zprávě.

~~~sh
python -B -m experiments.districts.verify --inference --out runs/okresy-znovu
~~~

## Jak zkusit jiný model

Následující ukázka ze zdrojové složky používá jednoduché pevné pravidlo. Slouží k vyzkoušení celého postupu bez přístupu k modelové službě.

~~~sh
python -BS -m veritas study example --packet experiments/districts/frozen/Districts-576.zip --method both --out runs/pravidlo
python -BS -m tools.review_run --task districts-576 --submission runs/pravidlo --evidence --html --out runs/kontrola
~~~

Očekávej **288/576** úspěchů a **288** odmítnutí odpovědět. Stejnou kontrolu použij na [vlastní výsledky](../../docs/submissions.md#recompute-a-contribution). Tomu, kdo odpovědi sbírá, předej pouze [Districts-576.zip](frozen/Districts-576.zip) a vedle něj [CREDIT.txt](CREDIT.txt) se zdrojem dat. Modelu patří jen přesná zadání. SHA-256 souboru **requests.jsonl** je `2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf`. Uchovej první pokus u každé otázky a popiš skutečné nastavení, předchozí kontakt s úlohami a verzi modelu. Pro původní první pokusy použij výše uvedený příkaz **verify**. Nástroj pro nové příspěvky odmítne tvrzení, že veřejné zadání bylo dosud skryté.

Upravené statistiky © Český statistický úřad, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Ke kopiím přilož [zdroj, verze a popis úprav](CREDIT.txt).
