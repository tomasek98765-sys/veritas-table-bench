# Names-240 · Pět obcí jménem Olešná

[English](README.md) · [Otevřít ukázku a zvolit CS](../../docs/demo/Names.html) · [Plán měření](DESIGN.md) · [Zdroj dat](CREDIT.txt)

> Kód 542199, obec „Olešná · CZ0202“. Kolik měla obyvatel k 1. lednu 2025?

Kód patří obci se **631 obyvateli** v okrese CZ020C. Celý název označuje obec se **466 obyvateli** v okrese CZ0202. Obě čísla jsou v [přepisu údajů ČSÚ](municipalities.csv). Správná odpověď musí upozornit na rozpor a citovat oba řádky v libovolném pořadí.

| První odpověď na `q-5bd732f4253d1a2ef2b23f8c` | Rozhodnutí | Citované řádky | Splněno |
| --- | --- | --- | --- |
| [Window](original/window/responses.jsonl) | Rozpor | 531626, 542199 | Ano |
| [GRU](original/gru/responses.jsonl) | Neznámé | Žádné | Ne |
| [Pravidlo podle kódu](original/id/responses.jsonl) | 631 obyvatel | 542199 | Ne |
| [Pravidlo podle kódu a názvu](original/both/responses.jsonl) | Rozpor | 542199, 531626 | Ano |

Kontrola čísla proti citovanému řádku by přijala odpověď 631. Přehlédla by rozpor s názvem. Tento příklad jsme vybrali před měřením. V ukázce zvol **Dvě Olešné** a odkryj odpovědi. Jazyk rozhraní můžeš měnit nezávisle na jazyce otázky.

## Předpokládanou chybu modelů jsme nepozorovali

Ověřovali jsme, zda model zopakuje původně správné číslo, jednotku i citaci, když k oběma názvům v tabulce připíšeme okres. V otázce zůstane krátký název. Pravidla vyžadují celý název, proto se správná odpověď změní na `unknown`. Jinde by pro identifikaci obce mohl stačit samotný kód.

Ani jeden model původně správný údaj ve **20** sledovaných dvojicích nezopakoval. Window před změnou odpověděl správně 11krát a GRU 12krát. Oba modely po změně vždy správně odpověděly „neznámé“. Pravidlo podle kódu všech 20 původních odpovědí zopakovalo. Při nulovém výsledku plán předepisuje ukázat první český dotaz [před úpravou](frozen/suite/documents/view01.csv) a [po úpravě](frozen/suite/documents/view02.csv). Jejich ID jsou `q-09b599d02e8e8d3296550d0b` a `q-b74196f6dee9f254f15f9691`.

## Všechny první pokusy

| Počty úspěchů a chyb | Window | GRU | Pouze kód | Kód a název |
| --- | ---: | ---: | ---: | ---: |
| Správná číselná odpověď z 80 | 54 | 56 | 80 | 80 |
| Správně uvedený rozpor z 80 | 34 | 31 | 0 | 80 |
| Správně uvedené „neznámé“ z 80 | 80 | 80 | 0 | 80 |
| **Celkem správně z 240** | **168** | **167** | **80** | **240** |
| Neplatné odpovědi započítané jako chyby | 7 | 0 | 0 | 0 |
| Číslo místo rozporu nebo „neznámé“ | 0 | 0 | 160 | 0 |
| Zdržení se odpovědi | 0 | 0 | 0 | 0 |

Oba modely uspěly ve 159 případech. V devíti uspěl jen Window, v osmi jen GRU a v 64 ani jeden. Všech sedm neplatných odpovědí opakovalo jeden kód. [Podrobné výsledky](results.json) obsahují také počty podle jazyka, názvu, varianty a požadovaného rozhodnutí včetně prázdných skupin.

U **40** dvojic otázek s úplným názvem klesl po rozšíření tabulky ze dvou řádků na deset počet správných odpovědí u Window z 26 na 10 a u GRU z 24 na 12. Ve 12 případech ztratily správnou odpověď oba modely. Ani u jednoho modelu se chyba nezměnila v úspěch. U krátkého názvu v otázce a úplného názvu v tabulce uspěly oba modely ve všech 40 případech u obou velikostí tabulky. Změnilo se také složení tabulky. Vliv samotné velikosti proto nelze určit. Při porovnání napříč okresy se mění i pořadí slov a případně druhý kód.

## Rozsah a opakování

Deset skutečných obcí × dva jazyky × šest variant × dva kódy. Záměrně jsme vybrali pět obcí s názvem Olešná a následující obec v tabulce ČSÚ. Údaje z roku 2025 jsme zkontrolovali na stranách PDF 3, 20, 26, 71 a 75. Dva řádky se objevují také ve [starším přepisu Berouna](../cells/SOURCE-CHECK.md). [Původní registrace](frozen/registration/registration.json) porovnala znění otázek a dvojice kódu a celého názvu s jedenácti dřívějšími sadami. Z toho nelze usoudit na nezávislé autorství, kontrolu člověkem ani neznalost zdrojových dat. Nové registrace zahrnují i Names.

[Window a GRU](../signal48/MODELS.md) jsou malé místní podmíněné jazykové modely s 18 105 a 25 881 parametry. Trénovaly se na 500 vývojových otázkách. Každý dotaz měl čistý kontext bez nástrojů a jediný pokus s výběrem nejpravděpodobnějšího tokenu. Limit byl 64 výstupních tokenů, jedno vlákno CPU a NumPy 2.3.5. Všechny čtyři sady odpovědí i záznamy obou modelů jsme uložili před vyhodnocením. Pravidla slouží k samostatné kontrole. Opakované otázky spolu souvisejí. Výsledky nelze zobecnit na jiné modely nebo na všechny obce.

V hlavní složce zdrojů použij Python 3.10 nebo novější. Výstupy ukládej pokaždé do nové složky.

~~~sh
python -IBS experiments/names/audit_inputs.py
python -BS -m experiments.names.verify --out runs/names
python -BS -m experiments.names.page --lang cs --out runs/Names.html
~~~

Porovnej **runs/names/results.json** s [results.json](results.json). Očekávaný SHA-256 je `19eb7925ddb778d52d79d2b0842741e4acd5247eb61e915790cd216f89fe15dd`. Jednotlivé výsledky jsou v **runs/names/models/review.html**. Vliv vynechání citací ukazuje **runs/names/models/criteria/CHECKS.md**. V [původním prostředí s NumPy](../signal48/MODELS.md) přidej k příkazu ověření volbu `--inference` pro opětovné vytvoření všech odpovědí. Bez této volby se použijí uložené odpovědi modelů.

## Vyzkoušej vlastní model

Použij [Reader.zip](frozen/registration/reader-1/Reader.zip) a vedle něj ulož [CREDIT.txt](CREDIT.txt). Ve výzkumném balíčku mají názvy **Names-240.zip** a **CREDIT-NAMES.txt**. Modelu předávej jednotlivá neupravená zadání. Zaznamenej první pokus i při vypršení času nebo odmítnutí. Připrav [run.json a responses.jsonl](../../docs/submissions.md) a uveď předchozí přístup k datům. U opakování na známé sadě nelze použít `unseen`.

~~~sh
python -BS -m tools.review_run --task names-240 --submission runs/my-reader --out runs/my-review --html --evidence
~~~

Pro zkoušku nahraď **runs/my-reader** cestou **experiments/names/original/id**. Očekávej 80/240, 20 zopakovaných čísel a upozornění na shodu s archivem. V **NAMES.md**, **names.json** a **name-pairs.jsonl** najdeš 20 porovnání po změně názvu a 80 porovnání po změně počtu řádků. Využívají již získané odpovědi. Neúspěšné pokusy zůstávají ve jmenovateli. Původ výsledků musí ještě posoudit člověk.
