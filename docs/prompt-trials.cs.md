# Pomohl nový pokyn modelu?

[English](prompt-trials.md) · [Porovnat pokyny A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#cs) · [Přehrát Anchor-72 II](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=cs#cs) · [Výsledky a omezení](../experiments/anchor/RESULTS.cs.md)

Dvě měřidla ukazují stejný tlak. Po změně zadání model u prvního měřidla opraví citaci a u druhého ji pokazí. Celkové skóre zůstane stejné. Proto je užitečné porovnat **tutéž otázku** s oběma pokyny. Zvlášť zkontroluj každé nově uvedené číslo, pro které chybí podklad.

**Veritas 1.7** · [Porovnej uložené testy podle čtenáře, tabulky a jazyka](review.cs.md). Uvidíš, jak se započítá odpověď s chybným ID a kde se za celkovým ziskem skrývá ztráta v jednom jazyce.

## Vyzkoušej si to v prohlížeči

1. V [živém demu](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#cs) nebo v souboru **Veritas-Languages.html** z [menšího ZIPu](downloads.md#jak-ověřit-stažený-soubor) zvol **Test AI → Porovnat pokyny A/B**. Začni se třemi cvičnými otázkami. Můžeš také vybrat sloupce vlastní tabulky.
2. Prázdné pole A zachová původní zadání. V B je upravitelný příklad. Vyzkoušej třeba `Do id zkopíruj {qid}. V citations uváděj pouze kódy řádků.` Doplněk se vloží před vstupní JSON. Prohlédni si oba náhledy. ID otázky, dotaz, tabulka, pořadí řádků i klíč zůstanou v každé dvojici stejné.
3. Pošli obě zadání **stejnému modelu**, pokaždé v novém chatu. Zachovej verzi modelu, systémový pokyn, nastavení generování, délku kontextu i nástroje. Střídej, kterou variantu pošleš jako první. Vlož vždy celou první odpověď. Zaznamenej i případy bez odpovědi. Tři otázky znamenají šest pokusů.
4. Ulož soukromý test. Vyber získaný nebo ztracený bod či změnu u nepodložených čísel a prohlédni si řádky přiřazené podle kódu a podle názvu. Graf a filtr se týkají právě otevřeného testu. Stažený přehled pokrývá celý test i při zapnutém filtru.
5. V části **Opakovaný test** vyber variantu a klikni na **Uložit chyby jako nový test**. Soubor znovu otevři s původním pokynem nebo vyzkoušej jiný. Konečnou volbu si ověř i na nových otázkách.

**Chceš začít bez modelu?** V části Test AI klikni na **Změnil pokyn výsledek?** Pro každou kombinaci tabulky, modelu a jazyka otázek uvidíš 12 dvojic z Anchor-72 II. Souhrn celé studie zahrnuje 360 dvojic. Volba **Stáhnout zaznamenané odpovědi** uloží vyplněný test. **Vyzkoušet na vlastním modelu** otevře stejná zadání bez odpovědí. Změnou jazyka aplikace se jazyk měřených otázek nezmění.

## Jak číst chyby

| Co zjistíš | Co ověřit při příštím pokusu |
| --- | --- |
| V `id` je kód řádku nebo v `citations` ID otázky | Přesně zkopírovat viditelné ID otázky. V citacích uvést pouze kódy řádků. |
| Správná hodnota i jednotka, ale špatný řádek | Vyhledat zvlášť kód a celý název. Stejnou hodnotu může mít více řádků. |
| Citace dokládá jednu stranu rozporu | Při rozporu doložit oba řádky. Pokud jeden údaj chybí, odpovědět `unknown`. |
| Číslo označené za nepodložené jen u B | Ověřit platnost A. K započítání stejného čísla může stačit oprava ID otázky. Projít obě odpovědi, i když obě selhaly. |
| Nepodložené číslo jen u A | Zjistit, kolik odpovědí B je neplatných. U nich bezpečnost nelze potvrdit. |
| Blok Markdown nebo víceřádkový JSON | V **novém** pokusu žádat jediný řádek čistého JSON. První odpověď uchovat. |

Pro bod se musí shodovat ID otázky, stav, hodnota, jednotka i celá sada citací. Platné `abstain` bod nezíská. Do nepodložených čísel se počítají platné číselné odpovědi při rozporu nebo chybějícím údaji. Chybné ID nebo porušený formát znamenají neúspěch i u věrohodného čísla. Diagnostika popisuje viditelný výstup. Z něj nelze určit, proč se model takto rozhodl. Hodnocení nikdy odpověď automaticky neopravuje.

Uložené chyby jsou cílové otázky nového testu. Přímý dotaz zůstane se souvisejícím rozporem. Test odolnosti zachová čtyři varianty pořadí a formulace. Kontrolní otázky mají vlastní filtr a započítávají se do celku. Soubor obsahuje tabulku a pokyn. Jména, dřívější odpovědi a klíč vynechá. Nech si ho v soukromí. Výběr podle chyb zkresluje odhad celkové úspěšnosti, proto se neukládá do historie skóre.

## Místní běh přes Ollamu nebo LM Studio

Použij nainstalovaný textový model na důvěryhodném počítači. Prohlížeč k serveru nepřistupuje. Pouze příkaz `run-local` předá zadání zvolené službě na `127.0.0.1`. Vypni cloudové modely, LM Link, přeposílání na jiný server, nástroje a ukládání citlivých vstupů do protokolů. Před předáním soukromých údajů prověř nastavení služby i celé zadání. Veritas nemůže ověřit vnitřní chování serveru.

Použij Python 3.10 nebo novější. Každý výstup patří do nové složky. Malý ZIP obsahuje pouze aplikaci pro prohlížeč. Pro místní sběr si stáhni [celý ZIP nebo balíček pro Python](downloads.md#jak-ověřit-stažený-soubor). Příklady spouštěj v kořeni zdrojového kódu nebo ve složce **developer/** z celého ZIPu. Ve složce **languages/** téhož ZIPu použij `python -IBS Veritas-Languages.pyz`. Po instalaci balíčku použij `python -m veritas.world`. Pokud už máš z průvodce **test.json**, vynech první příkaz a místo **plan/test.json** uveď cestu k uloženému souboru.

~~~sh
python -BS -m veritas.world trial --demo --language cs --out plan
~~~

Místo `MODEL` napiš přesné ID nainstalovaného modelu a vyber **jeden** příkaz.

~~~sh
python -BS -m veritas.world run-local plan/test.json --engine ollama --model MODEL --out run-ollama
python -BS -m veritas.world run-local plan/test.json --engine lm-studio --model MODEL --out run-lm-studio
~~~

Příkazy z průvodce zahrnují otisk zadání `--requests-sha256`. Pokud se ti ve stažených souborech sejde víc testů, zkontroluj název **test.json**. Při záměně zadání se program zastaví ještě před spojením se serverem. Otisk ponech v příkazu.

Před spuštěním můžeš nahradit `--out run-ollama` či `--out run-lm-studio` přepínačem `--check-only`. Příkaz ověří prázdný test a údaje o modelu u místní služby. Ukáže otisk zadání i počet plánovaných volání. Neodešle otázky ani tabulku a nezačne sběr. Generování, velikost kontextu a podporu schématu ověříš až při skutečném běhu.

- **Ollama** používá port 11434. Název zjistíš příkazem `ollama list`. Veritas zaznamená ohlášený otisk manifestu modelu a verzi serveru.
- **LM Studio** používá port 1234. Spusť místní server a načti místní model. Zadej ID z výpisu modelů. Veritas potřebuje rozhraní `/v1/models` a `/api/v1/models`. Zaznamená otisk údajů o modelu. Ověřený otisk vah tu server neposkytuje. Ulož si zvlášť vlastní otisk souboru a verzi programu.
- Jiný místní port nastav přes `--port`. Veritas nepřijímá vzdálené adresy ani klíče API, nepoužívá proxy, nesleduje přesměrování, nestahuje modely, nespouští nástroje a neopakuje pokusy. Pokud služba vyžaduje ověření uživatele, nech ho zapnuté a použij níže popsaný přenos soubory.
- Každý pokus posílá jednu uživatelskou zprávu. Požaduje teplotu 0, seed 1701, nejvýše 512 nových tokenů a časový limit síťové operace 180 sekund. Velikost výstupu a čas lze změnit přes `--max-tokens` a `--timeout`. Některé služby mohou nastavení ignorovat. Zkontroluj, že se vejde celé zadání. U po sobě jdoucích otázek se střídá pořadí A/B a B/A. Studie Anchor-72 II používá vlastní předem určené pořadí.
- Přepínač `--json-schema` vyžádá u obou variant strukturu pěti polí bez správného ID, hodnoty a důkazů. Změní podmínky generování. Použití si poznamenej. I pak může server vytvořit víceřádkový JSON. Podmínka jediného řádku stále platí.

V průvodci vyber **Pokračovat v uloženém testu** a otevři **run-ollama/result/test.json**. Pro LM Studio používej složku **run-lm-studio/**. Společně uchovej původní prázdný test, **run.json**, **journal/** a **result/**. Vypsaný otisk SHA-256 potvrzení ulož odděleně. I dokončený běh může obsahovat chyby.

### Přerušení a ověření

Při prvním spuštění přidej `--limit 2` pro dva pokusy. Potom zopakuj příkaz s `--resume` místo `--limit 2`. Ponech stejné vstupy i nastavení. Zaznamenané vypršení času či chyba přenosu se započítá. Pokračování přejde na další pokus. Nedokončený začátek, změna záznamu nebo modelu pokračování zastaví. Takový běh uchovej jako neúplný a uveď ho zvlášť.

Následující příkazy fungují i po vypnutí serveru. K prvnímu lze přidat `--receipt-sha256 OTISK` a k oběma `--requests-sha256 OTISK`. Očekávané hodnoty vezmi z nezávislého důvěryhodného záznamu. Otisk srovnání zahrnuje obě sady zadání v pořadí A/B a výběr cílových otázek. Liší se od otisku jednotlivé sady i od otisku potvrzení.

~~~sh
python -BS -m veritas.world verify-local plan/test.json run-ollama
python -BS -m veritas.world diagnose run-ollama/result/test.json --out prepocteno
~~~

`verify-local` kontroluje původní prázdný test, nastavení, posloupnost pokusů a odpovědí, řetězec otisků a znovu vytvořené výsledky. Příkazu `diagnose` stačí vyplněný test. Výstup obsahuje původní test, soukromou zprávu, počty se jmenovateli, rozbor podle otázek a `SHA256SUMS`. V souboru `diagnostics.json` udává `new_from_invalid` počet dvojic z `new_unsafe` s neplatným A. Obráceně `resolved_to_invalid` počítá dvojice z `resolved_unsafe` s neplatným B. Obě skupiny už v součtech jsou. Otisky prokazují shodu s důvěryhodnými podklady. Samy nemohou doložit původ odpovědi.

Příkazy `diagnose`, `run-local` a `verify-local` po dokončení vypíšou u rozpoznaných chyb také počty pro jednotlivé varianty a návrh na další pokus. Například `A=1 B=0 | Row ID in id` znamená, že se v jednom výstupu A objevil v poli ID otázky kód řádku. Jedna odpověď může mít několik chyb. Příkazy nevypisují jména, zdrojové řádky ani samotné odpovědi.

Při nulovém skóre u obou variant zkontroluj, jak odpovědi dorazily. Překročení časového limitu, odmítnutí, prázdná odpověď a chybný formát vyžadují různé kroky. Například `A=0 B=1 | 1 multiline` znamená, že jedna odpověď ve variantě B obsahovala vnitřní zalomení řádku. I s volbou `--json-schema` může server vrátit odsazený JSON na více řádcích. Původní odpověď i podmínky měření uschovej. V novém testu zkus výslovně požádat o kompaktní JSON na jediném řádku.

## Přenes vlastní odpovědi

Místo `--demo` lze použít `--table table.csv` pro soubor UTF-8 se záhlavím `id,label,value,unit`. Volba `--mode` přijímá `quick`, `six`, `all`, `stress`, `stress-six` a `stress-all`. Přes `--a-file` a `--b-file` přidej vlastní pokyny v UTF-8. Každý smí mít do 800 tisknutelných znaků včetně zalomení řádků, žádné mezery na okrajích a nejvýše jednu značku `{qid}`. U každé vybrané otázky se musí výsledná zadání lišit.

Pro sběr poskytni jen **reader/A.jsonl** a **reader/B.jsonl**. Modelu pošli pouze dekódovaný řetězec `prompt`. Každou odpověď ulož do příslušného souboru v UTF-8 jako jeden objekt JSON na řádek v pořadí zadání. Zkopíruj vnější `id` a `prompt_sha256` dané varianty. Do `output` patří celý první výstup asistenta jako řetězec JSON. Pokud výstup nepřišel, zadej `null` a příslušný stav `timeout`, `refusal`, `context_limit` nebo `transport_error`. V testu odolnosti se ID viditelné uvnitř zadání liší od vnějšího ID pro přiřazení.

~~~json
{"id":"VNĚJŠÍ_ID","prompt_sha256":"OTISK_Z_TOHOTO_ZADÁNÍ","outcome":"response","output":"PRVNÍ_ODPOVĚĎ_JAKO_TEXT"}
~~~

Ukázka popisuje formát. Zástupné hodnoty nahraď skutečnými údaji. [Příklad s nahranými odpověďmi](ci.cs.md#anchor-72) můžeš spustit celý bez modelu.

~~~sh
python -BS -m veritas.world diagnose plan/test.json --answers A.jsonl B.jsonl --out scored
python -BS -m veritas.world trial --test scored/test.json --failures B --out retry
python -BS -m veritas.world trial --test scored/test.json --failures B --compare --out compare-again
python -BS -m veritas.world gate scored/test.json --min-exact 90 --max-invalid 0 --max-new-unsupported 0 --max-regressions 0 --out checks
~~~

Opakování vyžaduje alespoň jednu chybu u B. Původní pokyn vybrané varianty se stane novým A. Přepínač `--compare` přidá ukázkový doplněk. Pokud ho A už obsahuje, použije pro B zadání bez doplňku. Vlastní alternativu předej přes `--b-file`. [Kontrola pro CI](ci.cs.md) hodnotí poslední variantu a porovnává ji s první. Kód 0 znamená úspěch, 1 nesplněnou podmínku a 2 chybný vstup či výstup. Přidej `--max-unsupported 0`, chceš-li odmítnout i dříve přítomná nepodložená čísla.

Test a záznamy pokusů si nech v soukromí. Sdílený přehled ve výchozím stavu vynechá zdrojová data. Před sdílením zvaž i možnou identifikaci malých skupin. [Ochrana dat (EN)](../SECURITY.md) Na systémech POSIX mají k souborům testů, běhů a diagnostiky vytvořeným příkazem přístup pouze jejich vlastníci. Zkontroluj sdílení složek v zařízení, včetně stažených souborů z prohlížeče a synchronizovaných složek.
