# Jak připravit a ověřit dávku Responses bez internetu

[English](batch-responses.md) · [Údaje o systému](submissions.md#describe-the-reader) · [Kontrola citací](submissions.md#check-the-cited-rows)

Pro přípravu nového textového vstupu OpenAI Batch stačí místní kopie otázek a popis systému. K ověření dřívějšího měření potřebuješ původní vstup i kompletní výsledky pro rozhraní `/v1/responses`. Oba nástroje pracují s místními soubory JSONL v UTF-8. Nevyžadují přístup k účtu ani API klíč, nic neodesílají a neopakují požadavky.

**Rozsah ověření.** Místní testy vložily skutečné odpovědi jednoduchého pravidla do zkušebních záznamů ve formátu API. Ověřily čtení, párování v jiném pořadí a zachování odmítnutých odpovědí. Tento adaptér zatím nemá ověření na živé službě ani vlastní výsledky modelů. Popis formátu najdeš v dokumentaci pro [Batch](https://developers.openai.com/api/docs/guides/batch), [objekt Responses](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) a [textový výstup](https://developers.openai.com/api/docs/guides/text).

## Místní příprava vstupů

Pokud už máš původní vstupní soubor, tento krok přeskoč. Při kontrole starší dávky vždy použij originál. Pro veřejné opakování si připrav kopii vzoru popsaného níže, vynech pole **date** a ulož ji jako **private/plan.json**. Až do konce měření zachovej požadovaný model, očekávanou revizi, předchozí přístup k datům a datové typy parametrů. Při samostatném průzkumném měření může neznámý údaj zůstat `null`.

~~~sh
python -BS -m tools.batch_input --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --system private/plan.json --out private/prepared
~~~

V nové složce vzniknou **input.jsonl** a **prepared.json**. U každé otázky je v poli **custom_id** původní ID z Veritasu a v poli **input** přesné znění zadání. Nástroj nastaví **store** na false a vynechá neznámé nebo nepoužitelné parametry. Tato volba se týká ukládání odpovědi. Pro soubory dávky platí samostatná pravidla uchovávání. Ověř, že vybraný model dané parametry podporuje. Příprava nic neodesílá a nemůže ověřit dostupnost služby ani oprávnění účtu. Skutečné použití služby může být placené.

Vypsaný součet **Preparation SHA-256** si před měřením ulož odděleně. U registrované skryté studie použij příkaz pro obsluhu s přiděleným zadáním. U balíčku ponech původní údaje o zdrojích dat. Zvlášť uchovej otisk přiděleného zadání a registraci studie. Součet přípravy pokrývá úlohy, popis modelu bez data a přesné vstupní bajty. Registrace má vlastní kontrolu.

## Kontrola dřívější přípravy

Pokud jsi dávku vytvořil tímto postupem, ve všech příkazech použij místo **private/input.jsonl** soubor **private/prepared/input.jsonl**. Plán zkopíruj do **private/system.json** a přidej skutečné datum zahájení v UTC. U příkazů **check**, **collect** a **verify** doplň **--preparation-sha256 PREPARATION** a nahraď **PREPARATION** původním součtem přípravy. Kontrola zahrne i údaje, které se v těle požadavku nevyskytují, například očekávanou revizi modelu. U starších dávek bez součtu přípravy tuto volbu vynech.

## Vlastní uložené soubory

Původní vstup, výsledky, soubor chyb a doklad o průběhu dávky uchovej v soukromí beze změny. Pracuj z důvěryhodné zdrojové složky. Pokud uloženou dávku nemáš, místní test spustíš takto.

~~~sh
python -BS -m unittest tests.test_batch_responses tests.test_batch_preparation
~~~

1. Najdi důvěryhodné zadání a [kontrolní součet jeho otázek](submissions.md#choose-a-task). V příkladu níže jde o veřejné opakování Signal-48. Vstup musí obsahovat všech 48 původních otázek. Záleží i na koncovém odřádkování.
2. Vyplň soukromou kopii [system.template.json](../examples/study/system.template.json). Jako poskytovatele uveď `OpenAI`, jako rozhraní `OpenAI Batch Responses`, jako druh `generative` a doplň skutečné datum začátku měření. Použij přesný název požadovaného modelu. Do revize patří ověřená konkrétní verze ve výsledku. Pokud ji neznáš, zadej JSON `null`. V takovém případě musí být vrácený název shodný s požadovaným a běh vyhodnoť samostatně. Samotná shoda názvu původ modelu neprokáže.
3. V **parameters** uveď přesně **temperature**, **top_p**, **max_output_tokens**, **reasoning_effort** a **seed** podle původního zadání. U neuvedeného parametru použij `null`, pokud hodnotu neznáš, nebo `"not-applicable"`, pokud se opravdu nepoužívá. Pro **seed** použij jednu z těchto dvou možností. Nástroj porovná záznam s deklarovaným nastavením. Neznámé údaje nedoplňuje odhadem. Pravdivě uveď dřívější kontakt s daty. U veřejného opakování použij `public`.

~~~sh
python -BS -m tools.batch_responses check --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json
~~~

4. Vypsaný součet SHA-256 si ulož zvlášť. Zahrnuje přesný vstupní soubor, otázky a popis systému. V příkazu níže jím nahraď `CHECK`. Máš-li samostatný soubor chyb, přidej k příkazu **collect** ještě **--results private/errors.jsonl**. Každý původní výsledek má být přítomen právě jednou. Pokud nějaký chybí nebo je nejasný, ponech rozpracovaný běh v soukromí a prověř jeho historii.

~~~sh
python -BS -m tools.batch_responses collect --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json --check-sha256 CHECK --results private/output.jsonl --out runs/imported
~~~

5. Kontrolní součet **Import SHA-256**, který vypíše příkaz **collect**, si ulož zvlášť. Nahraď jím `IMPORT` a původním součtem kontroly vstupů nahraď `CHECK`. Zopakuj všechny volby **--results** včetně případného souboru chyb. Před přijetím příspěvku nebo po obnově zálohy spusť následující příkaz.

~~~sh
python -BS -m tools.batch_responses verify --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json --check-sha256 CHECK --results private/output.jsonl --imported runs/imported --import-sha256 IMPORT
~~~

Kontrola znovu načte originály a v paměti z nich sestaví oba soubory příspěvku. Porovná každý bajt v **import.json**, **run.json** i **responses.jsonl**. Záleží na obsahu každého souboru. Pořadí souborů na příkazové řádce můžeš změnit. Návratový kód 0 potvrzuje shodu. Kód 2 značí neúspěšnou kontrolu. Zachovej originály a prověř příčinu. Příkaz do souborů nezapisuje a žádný požadavek neopakuje. Odděleně uložené součty umožňují porovnání, samy však neprokazují původ ani datum měření.

~~~sh
python -BS -m tools.review_run --task signal-48 --submission runs/imported/submission --evidence --html --out runs/inspection
~~~

Soubor **runs/imported/import.json** obsahuje kontrolní součty, počty výsledků podle druhu, kontrolu formátu odpovědí a samostatný počet nedokončených odpovědí s viditelným textem. Import neprokáže dřívější kontakt s daty, případné jiné pokusy, původ modelu, datum ani účtování. Původní dávky i doklad uchovej v soukromí. Před sdílením obou souborů **run.json** a **responses.jsonl** ze složky **submission/** ověř práva k dalšímu šíření a zkontroluj citlivé údaje i v samotných odpovědích.

U nové dosud skryté sady ponech hodnotiteli [původní registraci](fresh-study.cs.md). K příkazům **check**, **collect** a **verify** přidej **--suite data/new --registration runs/new --registration-sha256 REGISTRATION**. Zopakuj všechny volby **--disjoint-from**. Použij příslušný balíček otázek i jeho skutečný kontrolní součet. Označení `unseen` vyžaduje doloženou registraci. Import znovu prověří nastavení i překryv jednotlivých otázek a řádků. Pro vyhodnocení použij **tools.fresh_study score** se všemi systémy v původním pořadí. Součet spočítaný zpětně sám neprokazuje, že registrace proběhla před měřením.

## Podporované vstupy a výsledky

- Každé přesné zadání musí mít jedinečné **custom_id**. To propojí vstup s výsledkem bez ohledu na pořadí řádků. Identifikátor začínající `q-` musí přímo odpovídat žádosti Veritasu. Vstupem je řetězec nebo jediná uživatelská zpráva s textem či jednou položkou **input_text**. Všechny požadavky musí mít shodný model a nastavení.
- Pouze samostatná textová otázka bez doplňujících instrukcí, předchozích odpovědí, konverzace, nástrojů, automatického zkracování, průběžného přenosu a vynuceného schématu. Volitelné **store** je pravdivostní hodnota. Neznámá pole vstupního požadavku zastaví import. Nástroj podporuje jen část možností rozhraní.
- Úspěšný výsledek musí uvádět model a právě jednu zprávu asistenta s jedním řetězcem **output_text** nebo **refusal**. Položky uvažování ani provozní metadata se do příspěvku nekopírují. Nástroj zachová prázdný text, odmítnutí, poškozený JSON, mezery, chybná ID i neúplný viditelný text. Hodnotí se původní výstup. Více zpráv, chybějící text nebo volání nástrojů import zastaví.
- Při potvrzené chybě bez textu odpovídá **context_length_exceeded** stavu **context_limit**. Chyby **request_timeout** a **batch_expired** dostanou stav **timeout**, chyby **rate_limit_exceeded** a **server_error** stav **transport_error**. Zůstanou v počtu neúspěšných pokusů. Požadavek po vypršení dávky se k modelu vůbec nemusel dostat. Ve výkladu proto odděl provozní potíže od chyb modelu. Neznámá chyba převod zastaví.
- JSON nesmí obsahovat opakované názvy položek. Vstup i součet souborů výsledků mají každý limit 64 MiB. Neznámá, duplicitní a chybějící ID, smíšené verze modelů nebo změněné vstupy import zastaví. Při obnově zachovej původní pokusy. Samotný soubor výsledků nemůže doložit způsob jejich získání.
