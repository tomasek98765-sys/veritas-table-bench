# Které řádky dokládají rozpor?

[English](territories.md) · [Zdroje a licence](../examples/study/territories/README.md) · [Plán](territories-plan.md) · [Původní odpovědi](../examples/study/territories/)

V úplném ZIPu otevři **TERRITORIES.html**, vyber **CS** a potom **Ukázat chybu v citaci**. Tady jsou tři z osmi řádků vybraných z první strany [tabulky ČSÚ z roku 2024](https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=1).

| Kód | Okres | Průměrný věk k 1. 1. 2024 | Význam pro otázku |
| --- | --- | ---: | --- |
| CZ0323 | Plzeň-město | 42,8 roku | Výslovně vyloučený okres |
| CZ0324 | Plzeň-jih | 42,9 roku | Požadovaný kód |
| CZ0325 | Plzeň-sever | 42,3 roku | Požadovaný název |

Ve vybraném anglickém zadání má čtečka najít průměrný věk pro kód CZ0324 a název „Plzeň-sever“. Má vynechat okres Plzeň-město. Kód ukazuje na jih, název na sever. Správná odpověď je `conflict` s citacemi **CZ0324 a CZ0325**.

BernoulliNB rozpor rozpoznal, ale uvedl **CZ0323 a CZ0325**. Oba kódy v tabulce existují. Kontrola samotného rozhodnutí i kontrola existence citací by prošly. Veritas označil chybějící Plzeň-jih i nesprávně citovanou Plzeň-město. Stejná chyba se opakovala v anglické otázce na věk v roce 2025.

Zkus filtr **Rozpory se stejnou hodnotou**. V [opravené tabulce pro rok 2025](https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=1) mají Praha (CZ01) i Hlavní město Praha (CZ010) shodně 1 397 880 obyvatel. Stejné území zde vystupuje na dvou úrovních. Pokud se v otázce spojí kód z jednoho řádku s názvem z druhého, pravidla vyžadují uvést oba řádky a označit rozpor.

## Výsledky pilotu

Každý systém dostal samostatně stejných 80 zadání. Deset dotazů se opakuje ve dvou jazycích, pro dva roky a dva ukazatele. Každá otázka obsahuje všech osm řádků výběru. Například Klatovy v původní publikaci najdeš, ale ve výběru pro čtečku chybí.

| Kontrola | BernoulliNB | Rozhodovací strom |
| --- | ---: | ---: |
| Úplně správná odpověď včetně citací | **52/80** | **48/80** |
| Čeština · angličtina | 24/40 · 28/40 | 24/40 · 24/40 |
| Rok 2024 · rok 2025 | 26/40 · 26/40 | 24/40 · 24/40 |
| Počet obyvatel · průměrný věk | 28/40 · 24/40 | 24/40 · 24/40 |
| Odpověď · rozpor · chybějící údaj | 18/32 · 18/32 · 16/16 | 16/32 · 16/32 · 16/16 |
| Obě otázky z dvojice se změněným kódem nebo názvem | 18/32 | 16/32 |
| Obě jazykové verze správně | 24/40 | 24/40 |
| Oba roky i ukazatele správně pro daný dotaz a jazyk | 12/20 | 12/20 |
| Správně doložené rozpory při shodných hodnotách | 16/16 | 8/16 |
| Přesná množina citací u otázek vyžadujících doklad | 36/64 | 32/64 |
| Přesnost citací · úplnost citací | 56/62 · 56/96 | 48/48 · 48/96 |
| Číslo při rozporu nebo chybějícím údaji | 0/48 | 0/48 |
| Správná hodnota a jednotka s chybnou citací u jednoznačné otázky | 0/32 | 0/32 |

Ve srovnání s BernoulliNB strom opravil 12 odpovědí a chyboval v 16 dříve správných. Příklady z Plzeňska jsou rozpory. Chybná citace správného čísla u jednoznačného dotazu se v tomto měření neobjevila. Ta se zkouší samostatně v testu se záměrně změněnou citací Prahy.

Jde o dva [dříve trénované klasifikátory](study-plan.md#freeze-before-sampling) se společným postupem pro výběr řádků. Autoři vybrali řádky z veřejných dat a znali výsledky dřívějších pokusů. Opakované otázky spolu souvisejí. Z těchto výsledků nelze určit výkon velkých jazykových modelů ani schopnost číst PDF. ČSÚ je zdrojem dat. Na hodnocení systémů se nepodílel.

## Jak výsledky ověřit

V úplném ZIPu nebo ve zdrojovém kódu použij Python 3.10 nebo novější. Stačí standardní knihovna. Pro každý běh vyber novou složku.

~~~sh
python -IBS tools/audit_territories.py --json
python -BS -m tools.reproduce_territories --rerun --out runs/czech
python -BS -m veritas study explain --suite runs/czech/draw/suite --packet runs/czech/draw/Territories-80.zip --run examples/study/territories/bayes --request q-209906dd6dd1c2562befe457 --language cs
~~~

První příkaz sestaví správné odpovědi přímo z vybraných buněk a otázek bez použití hodnoticího programu. Přepis buněk lze zkontrolovat podle odkazovaných původních stránek. Druhý ověří plán, kontrolní součty a každý verdikt. Volba `--rerun` porovná všech 160 nových odpovědí po bajtech s prvními pokusy. Otevři **runs/czech/review.html**. Třetí příkaz vysvětlí příklad z Plzeňska.

[Původní plán](../examples/study/territories/plan.json) má SHA-256 `8391fbd93cff9127c56e99fe6d39b5fe5e67b19aeb7a8b57441721d812200019`. Kontrola po sběru nejdřív porovnala záznam obsahující datum s plánem bez data. Po použití pravidla protokolu pro porovnání bez data se obě specifikace shodovaly. Žádná odpověď se kvůli tomu nesbírala znovu. [Pořadí místních commitů](territories.md#verify-it-locally) dokládá postup v tomto projektu. Nezávislé časové razítko nemáme.

## Jak posoudit nový příspěvek

Použij **reader-tasks/Territories-80.zip** nebo první příkaz níže. Pro nový pokus zaznamenej [vlastní plán](plans.md), uveď předchozí znalost dat a ulož první odpověď na každé zadání. Čtečce předej jen ZIP. Okolní složka obsahuje řešení. K posouzení stačí [dva soubory s výsledky](submissions.md#submit-for-review). Druhý příkaz ukazuje kontrolu na původních datech.

~~~sh
python -BS -m tools.territories --out runs/task-cz
python -BS -m tools.review_run --task territories-80 --submission examples/study/territories/bayes --html --out runs/check-cz
~~~

U ukázky má kontrola upozornit na shodu s archivem. U nových příspěvků prověř původ a nastavení systému. Při dalším šíření výběru dat zachovej [zdroj, licenci a přehled úprav](../examples/study/territories/README.md). Podkladová data ČSÚ mají licenci [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
