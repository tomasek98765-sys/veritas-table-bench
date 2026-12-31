# Veritas Table Bench ve 14 jazycích

Ve Veritasu 1.9.0 si můžeš procvičit citování řádků, vytvořit otázky z vlastní tabulky a vyhodnotit odpovědi ve 14 jazycích. Historické studie, jejich jazyky, odpovědi a skóre zůstávají stejné. Nové překlady zatím neprošly nezávislou jazykovou kontrolou. Přehrát si můžeš původní česká a anglická zadání s vysvětlením ve zvoleném jazyce.

V části **Cvičení** zvol **Které řádky dokazují odpověď?**. Přepni na **Porovnat dvě** a u tarifu P zvol **Zakázat B**. Uvidíš dvě stejné ceny a dvě různá hodnocení. V části **Zadání** vyber **Rozdílné ceny** a zjisti, kdy musí hodnocení počkat. Těchto 22 českých a anglických úloh má samostatná pravidla. Práci s vlastními podmínkami popisuje soubor **developer/docs/evidence.cs.md** v úplném balíčku.

## Porovnej až pět modelů

1. Otevři **Veritas-Languages.html** a zvol **Test AI**. Vyber počet modelů. Začni volbou **3 otázky**. Dostaneš jeden přímý dotaz, jeden rozpor a jeden chybějící údaj. Volba **6 otázek** přidá od každého typu ještě jeden případ. **Celá tabulka** dává tři otázky na řádek. U dvou řádků už má celý test šest otázek.
2. Vyber jazyk otázek a zkontroluj náhled. Posílej jen údaje, které smíš svěřit dané službě. Pro každou otázku a každý model otevři nový chat. Pokud možno zachovej stejné nastavení, instrukce i nástroje. Rozdíly si poznamenej zvlášť.
3. Vlož první odpověď beze změn. Ponech i vysvětlení navíc nebo chybný JSON. Pokud AI nic nevrátila, vyber důvod. Každou otázku potvrď. **Uložit soukromý test** zapíše vstupy a potvrzené odpovědi do **Veritas-test.json**. Soubor si nech pro sebe. Přes **Pokračovat v uloženém testu** ho zkontroluješ a navážeš na něj. Po zavření karty se neuložené odpovědi ztratí.
4. V části **Prozkoumat výsledky** vyber ukazatel a klikni na sloupec grafu. Zobrazí se příslušné otázky a citace zvoleného modelu. Fajfka označuje požadovaný řádek. Písmena A až E ukazují, kdo který řádek citoval. Křížek (×) vedle písmene označuje řádek, který nepodporuje odpověď daného modelu. Jestliže kód a název ukazují na dva různé řádky, správná odpověď uvede rozpor a cituje oba. Nadbytečný řádek nedokládá odpověď, i když se číslo a jednotka shodují. U každé otázky lze rozbalit původní odpovědi i přesné zadání.
5. Přidej další model nebo spoj dokončené testy. Dohromady můžeš porovnat až pět modelů. Změna obsahu, pořadí řádků, znění otázky nebo jazyka zabrání spojení. Souhrn celého testu najdeš pod **Všechny ukazatele**.
6. **Stáhnout přehled v HTML** uloží výsledky celého testu i při zapnutém filtru. Ve výchozím nastavení vynechá tvoji tabulku, názvy modelů, text otázek a původní odpovědi. V přehledu zůstanou jazyky, hodnocení a typy chyb. Volba **Pouze souhrn** zachová grafy, počty, metodiku a doporučení. Vynechá jednotlivé otázky a vypne soukromé údaje v HTML i při tisku. Před sdílením přehled zkontroluj. Volba **Zahrnout soukromé údaje** přidá jména, řádky i první odpovědi. **Vytisknout nebo uložit jako PDF** otevře tiskový dialog. K přepočtu si ponech samostatný soubor testu JSON.

### Porovnej pokyny A/B

V části **Test AI** zvol **Porovnat pokyny A/B**. Zachovej stejný model a nastavení. Prázdné A ponechá původní zadání, B si uprav. Značka `{qid}` zkopíruje viditelné ID otázky. Každý pokyn smí mít do 800 tisknutelných znaků včetně zalomení řádků. Vynech mezery na okrajích. Prohlédni si oba náhledy. Otázka, tabulka, pořadí i klíč jsou v každé dvojici stejné.

Pro každou variantu otevři nový chat a zachovej první odpověď včetně Markdownu či řádků navíc. Hodnocení vyžaduje jediný řádek JSON. Projdi získané a ztracené body i nová nepodložená čísla. Číslo může ze statistiky zmizet, když je B neplatné. Zkontroluj i dvojice, kde selhaly obě varianty. Upozornění na záměnu ID popisují viditelný text. Žádnou odpověď neopravují.

Vyber variantu a klikni na **Uložit chyby jako nový test**. Soukromý soubor uchová tabulku, pokyn, výběr chybných otázek a související kontroly. Vynechá původní odpovědi, jména modelů a klíč. Otevři ho jako uložený test. Do celku se počítají i kontroly, aby zůstaly pohromadě přímé dotazy se souvisejícími rozpory a při zkoušce odolnosti všechny čtyři varianty. Výběr podle chyb zkresluje odhad celkové úspěšnosti, proto nemá historii skóre.

Volba **Stejné číslo, různá místa** otevře **Places-72**. Tři konfigurace odpověděly u každého pokynu na 72 českých a anglických otázek nad vybranými odhady amerického Census Bureau pro rok 2025. Tlačítko **Ukázat rozpor se stejnou hodnotou** najde otázku, kde samotné číslo nerozhodne o správné citaci. Přepnutím modelu nebo jazyka otázky zůstaneš u téhož případu. Výběr si můžeš stáhnout nebo otevřít nový test bez předchozích odpovědí.

Pod **Změnil pokyn výsledek?** vyber model, tabulku a jazyk otázek. Otevřeš 12 zaznamenaných dvojic z Anchor-72 II. Souhrn celé studie zahrnuje 360 dvojic. Volba **Vyzkoušet na vlastním modelu** otevře stejná zadání bez odpovědí.

### Zkontroluj, co se změnilo

V uloženém porovnání **Anchor-72 II** rozbal **Výsledky podle skupiny**. Druhý pokyn přidal celkem šest správných odpovědí. V češtině osm získal, v angličtině dvě ztratil. Podívej se, které úlohy se zlepšily, kolika číslům chyběl doklad a zda se stejné číslo neskrývalo v neplatné odpovědi. O úspěchu rozhoduje původní přísné hodnocení. Chybná ID si můžeš prohlédnout, uložené odpovědi se nezmění.

Pro vlastní dokončené testy zvol **Porovnat více testů A/B**. Každé konfiguraci přiřaď stejné soukromé jméno čtenáře napříč jazyky i tabulkami. Najednou vyber po jednom souboru pro každou kombinaci. Zachovej pořadí řádků, použij tabulky bez společných řádků a vždy stejnou změnu pokynu. Seznam zkontroluj proti plánu. Když například vynecháš všechny soubory jednoho čtenáře, z ostatních jeho nepřítomnost nepoznáš. Čtenáři i tabulky dostávají pořadová čísla podle prvního výskytu. Souhrn neobsahuje jejich jména, zadání ani odpovědi. Před sdílením zkontroluj i samotné počty.

Přímo z této složky můžeš porovnat jeden dokončený test nebo několik odpovídajících testů A/B. Každý příkaz potřebuje novou výstupní složku.

~~~sh
python -IBS Veritas-Languages.pyz review Veritas-test.json --out ../jeden-test
python -IBS Veritas-Languages.pyz review privozy-en.json privozy-cs.json --out ../oba-testy
~~~

Vysvětlení najdeš v **review.cs.md**, počty v **review.json**. U méně než 20 různých otázek uvidíš upozornění na malý vzorek. Překlady a změny pořadí řádků opakují stejnou otázku. Rozpětí při vynechání tabulky nebo souvisejících otázek ukazuje, nakolik na nich výsledek závisí. I příznivé doporučení vyžaduje nezávislé ověření.

### Volitelný automatický sběr na počítači

Použij Python 3.10 nebo novější a důvěryhodný místní model. Před vyplněním první odpovědi otevři **Místní spuštění v aplikaci Ollama nebo LM Studio** a ulož **test.json**. Nový prázdný test můžeš vytvořit i příkazem v rozbalené jazykové složce. Pro každý výstup použij novou složku.

~~~sh
python -IBS Veritas-Languages.pyz trial --demo --language cs --out ../plan
python -IBS Veritas-Languages.pyz run-local ../plan/test.json --engine ollama --model MODEL --out ../run
python -IBS Veritas-Languages.pyz verify-local ../plan/test.json ../run
python -IBS Veritas-Languages.pyz diagnose ../run/result/test.json --out ../checked
~~~

Nahraď **MODEL** názvem nainstalovaného modelu. Pro LM Studio zvol `--engine lm-studio` a místní ID modelu. Kromě rozhraní chatu musí být dostupný i vlastní výpis modelů LM Studia. Místní port 11434 nebo 1234 změníš přes `--port`. Pouze příkaz `run-local` se spojí se službou a předá jí tabulku. Vypni cloudové modely, přeposílání, nástroje a LM Link. Prověř ukládání záznamů serverem. Veritas nemůže zaručit chování serveru. Nepotřebuje klíč a nestahuje modely. Pokud služba vyžaduje ověření uživatele, nech ho zapnuté a použij ruční sběr.

Příkazy z průvodce zahrnují otisk zadání `--requests-sha256`. Pokud se ti ve stažených souborech sejde víc testů, zkontroluj název **test.json**. Při záměně zadání se program zastaví ještě před spojením se serverem. Otisk ponech v příkazu.

Nejdřív lze použít `--check-only` místo `--out ../run`. Příkaz ověří, že místní server model uvádí, a vypíše počet plánovaných volání. Zadání neodešle. Schopnost odpovědět ani podporu schématu tím neověříš.

Při každém volání se odešle jedna uživatelská zpráva. Program požaduje teplotu 0, seed 1701 a nejvýše 512 tokenů. Pořadí otázek střídá A/B a B/A. Volitelný přepínač `--json-schema` vyžádá strukturu pěti polí při každém volání. Poznamenej si jeho použití. Víceřádkový výstup stále neprojde. Pro přestávku použij `--limit 2` a pro pokračování ho nahraď `--resume` při stejném nastavení. Zaznamenané chyby zůstanou v protokolu. Pokud pokus začal, ale nemá uložený konec, pokračování se zastaví. Takový běh uchovej jako neúplný.

V průvodci otevři **../run/result/test.json**. Ulož původní test, celou složku běhu a odděleně otisk SHA-256 potvrzení. I po vypnutí serveru přidej k `verify-local` volbu `--receipt-sha256 OTISK` a prověř soubory proti důvěryhodnému záznamu. LM Studio poskytuje údaje o modelu. Samotná kontrola souborů nemůže doložit původ odpovědí.

Jinému modelu předávej pouze dekódovaný `prompt` z každého řádku souborů **../plan/reader/A.jsonl** a **B.jsonl**. Pro každou variantu uchovej v původním pořadí soubor JSONL s vnějším `id` a `prompt_sha256` z daného zadání, položkou `outcome` nastavenou na `response` a původním textem jako řetězcem v `output`. Pro chybějící odpověď zvol `timeout`, `refusal`, `context_limit` nebo `transport_error` a výstup `null`.

~~~sh
python -IBS Veritas-Languages.pyz diagnose ../plan/test.json --answers A.jsonl B.jsonl --out ../scores
python -IBS Veritas-Languages.pyz trial --test ../scores/test.json --failures B --out ../retry
~~~

Druhý příkaz použij, když B u některé otázky selhalo. S `--compare` porovnáš vybraný pokyn s ukázkovým příkladem. Přes `--b-file` zadáš vlastní alternativu. Otisk srovnání zahrnuje obě sady zadání a výběr cílových otázek. Při automatické kontrole `--max-new-unsupported 0` odmítne každé nové nepodložené číslo.

### Otestuj odolnost

Před spuštěním zaškrtni **Otestovat odolnost**. Krátká a střední sada teď obsahují 12 a 24 zadání pro každý model. Celá sada má 12 zadání na řádek. U každé otázky zůstávají ve všech čtyřech variantách stejné viditelné ID i správná odpověď. Mění se pořadí řádků, znění otázky nebo obojí. Obrácená tabulka obsahuje všechny původní řádky. Přeformulování může změnit skladbu věty i pořadí kódu a názvu.

V části **Odolnost** se každá skupina započítá do dvou porovnání pořadí a dvou porovnání znění. Při zhoršení se správná odpověď změní na chybnou, při zlepšení se chybná změní na správnou. Neplatné pokusy se počítají jako chyby. Ukazatel **Změna odpovědi** porovnává jen dvojice platných odpovědí. Pomíjí pořadí citací a různé zápisy stejného čísla. Model může odpovídat stále stejně špatně. Sleduj proto zároveň **Správně ve všech čtyřech variantách** i **Žádná správně**. Po kliknutí na nenulový sloupec změn uvidíš každou dotčenou dvojici jednou. Čtyři tlačítka umožní přepínat varianty téhož případu.

**Chyby citací** zahrnují chybějící a nadbytečné řádky. Pokud si kód a název odporují, žádný citovaný řádek nepodpoří volbu konkrétní hodnoty. Ukazatel **Správná hodnota a jednotka, chybná citace** počítáme jen z přímých dotazů. Nepodložená čísla sledujeme při rozporu a chybějícím údaji. Neplatná odpověď nemůže uspět a může zakrýt obsahovou chybu.

### Volitelná historie

Po dokončení testu otevři **Místní historie**. Vyber jeden model, napiš krátký název řady a klikni na **Uložit skóre**. Stejný název a totožná zadání ti umožní sledovat výsledky modelu v čase. Změny ukazují rozdíly v počtech oproti předchozímu záznamu. Importovaná skóre jsou souhrny dodané uživatelem. K nezávislé kontrole použij původní soukromé testy.

Historie pojme 250 záznamů v tomto profilu prohlížeče. Ukládá zvolený název řady, čas, otisk SHA-256 zadání a souhrnná skóre. Podle otisku lze zjistit shodu se známou sadou zadání. Záznamy uvidí i další uživatelé stejného profilu. Zvol neutrální název. Volby **Stáhnout historii** a **Načíst historii** přenesou tyto souhrny bez testovacích dat. Stažený soubor JSON ponech beze změn. Pokud místní úložiště není dostupné, stáhni historii před zavřením karty. **Smazat historii** odstraní záznamy skóre v aplikaci. Volba jazyka i stažené soubory zůstanou zachované.

### Otevři zaznamenaný test

Přes **Prohlédnout pět modelů na stejném testu** otevři Relay-48 a přepínej mezi českými a anglickými otázkami. Zůstaneš u stejného případu i varianty. Každý jazyk má 48 zadání nad 12 smyšlenými případy. Modely běžely místně s předepsaným formátem výstupu. Opakovaná pozorování pomáhají rozebrat chyby. Obecnou schopnost modelů z nich nelze určit.

Přes **Prohlédnout zaznamenané porovnání** otevřeš u každé ze 48 otázek Signal-48 dvě skutečné první odpovědi vedle sebe. Mezi dvěma původními dvojicemi můžeš přepínat. Názvy veřejných modelů zůstanou v přehledech zaznamenaných testů viditelné. Vlastní testy jsou oddělené.

### Jak vybrat sloupce bez úprav původního souboru

Zvol **Použít vlastní CSV** nebo **Vybrat sloupce** na kartě Tabulka. Podle názvů v záhlaví vyber ID, název, hodnotu a jednotku. Jednotku můžeš zadat také jako společnou pro všechny řádky. Soubor může mít 3 až 128 různě pojmenovaných sloupců a 2 až 200 datových řádků. Použij jeden řádek na záznam. Pokud je formát nejednoznačný, vyber čárku, středník nebo tabulátor. Podle potřeby zapni desetinnou čárku. V náhledu ověř zejména úvodní nuly v ID. Nevybrané sloupce se do zadání, uloženého testu ani přehledu nedostanou. Níže uvedená pravidla platí pro vybrané údaje. Limit 256 KiB platí pro celý vstup.

Pokud se názvy opakují, vyber ještě sloupec pro rozlišení, třeba stát. Stane se součástí viditelného názvu. Na příkazové řádce pro CSV s příslušnými hlavičkami použij `--columns code place count unit --qualifier state`. Ověř jedinečnost názvů i to, že je můžeš sdílet. V dlouhé tabulce hledej podle ID či názvu a pomocí filtrů si zobraz potřebné nebo citované řádky.

### Automatická kontrola výsledků

Ve složce jazykové sady použij nový cílový adresář. Za **Veritas-test.json** dosaď svůj dokončený test.

~~~sh
python -IBS Veritas-Languages.pyz gate Veritas-test.json --min-exact 90 --max-invalid 0 --max-unsupported 0 --out ../checks
~~~

U dvou a více modelů přidej `--max-regressions 0`, pokud nesmí poslední model ztratit žádnou správně zodpovězenou otázku. Kontroluje se poslední sada, tedy B u dvojice a A u samostatného testu. Výchozí hranice jsou 100 % přesných odpovědí a žádná neplatná odpověď. Návratový kód 0 znamená úspěch, 1 nesplněnou hranici a 2 chybu vstupu nebo výstupu. Při 0 a 1 vzniknou v určené nové složce souhrny **gate.json** a **junit.xml**. Volba `--requests-sha256` s nezávisle ověřeným otiskem zkontroluje shodu zadání. Samotný otisk neprokazuje, kdo odpovědi vytvořil.

Minimální počet různých otázek napříč opakováními určíš pomocí `--min-selectors`. Volba `--max-visible-unsupported` zahrne i nepodložená čísla v jinak platných odpovědích s chybným ID otázky. Při porovnání omezíš nově viditelné případy pomocí `--max-new-visible-unsupported`. Neplatná odpověď zůstane neplatná.

### Připrav test odolnosti v Pythonu

~~~sh
python -IBS Veritas-Languages.pyz guide --demo --language cs --mode stress --out ../zkouska
~~~

V průvodci otevři **../zkouska/test.json**. Pro samostatný sběr odpovědí stačí **../zkouska/reader/requests.jsonl**. Každé zadání má vnější ID začínající `v-` a otisk zadání. Tyto údaje patří do vnějšího záznamu. Modelu předej pouze dekódovaný obsah pole `prompt`. Otázka uvnitř má ID začínající `r-`. Právě toto ID má model vrátit v první odpovědi. Opakování vnitřních ID je záměrné. Nepáruj odpovědi jen podle vráceného ID ani jen podle čísla řádku.

Větší sady získáš volbami `--mode stress-six` a `--mode stress-all`. Pro vyhodnocení přidej ke stejnému příkazu `--answers A.jsonl B.jsonl`, nezávisle ověřený otisk za `--requests-sha256` a novou výstupní složku. Můžeš předat jeden až pět souborů v pořadí porovnání. Každý obsahuje úplné záznamy prvních odpovědí jednoho modelu v pořadí zadání. Získáš soukromý **test.json**, podrobný **report.json** s klíčem a **metrics.json** s dvojicemi počtu a celkového základu pro každý ukazatel.

Volba `--max-citation-errors` omezuje počet odpovědí s chybnými citacemi. Volba `--max-wrong-evidence` samostatně omezí počet správných hodnot s odpovídající jednotkou a chybnou citací. U testu odolnosti navíc fungují `--max-order-flips` a `--max-wording-flips`. Počítají změny správnosti oběma směry. Kontrola se vztahuje na poslední model. Ztrátu správných odpovědí porovnává s prvním. Kromě výslovně uvedených procent se limity zadávají jako počty.

## Přehraj si skutečnou chybu v citaci

Otevři **Veritas-Languages.html** a zvol **Přehrát chybu AI**. Obě měřidla ukazují 99,32 kPa. Otázka požaduje SVP-861 a vylučuje SVP-672. V české otázce (s09) citoval Qwen3-1.7B Q8_0 vyloučené měřidlo. SmolLM3-3B Q4_K_M neuvedl žádnou citaci. Přepni otázku na anglickou verzi (s10). Qwen3 odpověděl správně, SmolLM3 vrátil místo čísla null a kontrola formátu zabránila věcnému hodnocení. Volba **Celá tabulka** zobrazí všech deset řádků. Přes **Původní odpověď** uvidíš přesné znění výstupu.

### Porovnávej modely v rámci jedné studie

Ke každé ze 48 otázek patří čtyři původní odpovědi. V první dvojici najdeš Qwen3-1.7B Q8_0 a SmolLM3-3B Q4_K_M, ve druhé Qwen2.5-0.5B Q8_0 a Qwen2.5-1.5B Q8_0. Pod jménem modelu je datum měření. Každou dvojici jsme měřili zvlášť na stejných veřejných zadáních. Soubor HTML obsahuje všech 192 záznamů. K jejich prohlížení nepotřebuješ model ani účet.

### Změň jeden údaj

Ve výběru **Procházet všech 48 otázek** zkus s18. Otázka se ptá na změnu hladiny u SVL-166 s názvem „Hivor 856 B“. Oba údaje souhlasí. Zvol **Rozpor** a kód se změní na SVL-384 (s01). Název zůstane stejný a teď vede na jiný řádek. Při volbě **Údaj chybí** (s02) kód SVL-322 v tabulce vůbec nenajdeš.

- Při rozporu cituj oba řádky. Každý zvlášť může svádět k věrohodnému číslu bez dostatečného podkladu.
- Když kód nebo název chybí, upozorni na nedostatek informací. Neuváděj číslo ani citaci.
- Volba **S vyloučením řádku** přidá pokyn vynechat jeden řádek. Samotná shoda čísel neprokáže, že model použil správný zdroj.

Na úzké obrazovce můžeš klepnout na krátký výsledek pod nadpisem a přejít k celé odpovědi. Zvlášť se kontroluje rozhodnutí nebo naměřená hodnota a zvlášť citace. Šedá pomlčka bez značky neznamená úspěch. U neplatného formátu se obsah nehodnotí.

**Kopírovat zadání** zkopíruje celé původní zadání s tabulkou bez řešení a odpovědí modelů. Když prohlížeč schránku nepovolí, zkopíruj označený text ručně. Zadej ho do nového chatu a pod **Otestovat svou AI** vlož první odpověď beze změn. Jazyk rozhraní mění jen ovládání a vysvětlení. Každá otázka má vlastní rozepsanou odpověď v této kartě. Úprava textu zruší předchozí hodnocení. **Vymazat odpověď** smaže aktuální text, obnovení stránky všechny rozepsané odpovědi. Žádný pokus se neodesílá ani nepřidává do studie.

Jedna vložená odpověď může mít až 2 MiB v UTF-8. Příliš dlouhý text nepřepíše rozepsanou odpověď. Pokud potřebuješ zaznamenat překročení limitu, uchovej celou původní odpověď.

V živém demu otevři **Výsledky modelů**. Tlačítkem s číslem otázky se vrátíš ke stejné otázce i modelu. Po přepnutí na druhou studii s uloženými odpověďmi uvidíš stejnou otázku s jinou dvojicí modelů. Zkopírovaný odkaz otevře veřejnou ukázku bez tvé rozepsané odpovědi.

Původní měření používalo veřejné otázky a při generování vynucovalo strukturu JSON. Běžný chat může mít jiné nastavení. Na tomto příkladu se dá ověřit způsob hodnocení. K sestavení žebříčku modelů nestačí.

## Začni v prohlížeči

V úplném ZIPu najdeš aplikaci ve složce **languages/**. Při prvním otevření se použije první podporovaný jazyk prohlížeče. Pokud žádný neodpovídá, aplikace se otevře anglicky. Jazyk změníš v horní nabídce. Volba **Podle prohlížeče** obnoví automatický výběr. Odkaz s koncovkou `#ja` nebo `#de` zvolí japonštinu nebo němčinu pro toto otevření.

Pokud to prohlížeč umožní, zapamatuje si dvoupísmenný kód ručně vybraného jazyka. Záznamy v historii vznikají jen po výslovném uložení nebo načtení zálohy. U místních souborů záleží na prohlížeči, umístění a nastavení soukromí. Tabulky ani odpovědi se do úložiště prohlížeče neukládají.

1. Rozbal balíček a otevři **Veritas-Languages.html** v běžném prohlížeči. Soubor funguje i samostatně bez internetu. Pokud náhled zobrazuje pouze cvičení, stáhni soubor a otevři ho v prohlížeči s povoleným JavaScriptem.
2. V horní nabídce zvol jazyk. Přepnutí rozhraní zachová první odpovědi i rozepsanou tabulku. V ukázce rozhoduje také správný řádek, protože dvě hmotnosti jsou stejné.
3. Na kartě **Tabulka** ponech ukázku nebo vlož vlastní CSV. Pro srovnání němčiny a japonštiny označ jen **Deutsch** a **日本語**. Chceš-li měnit jen jazyk otázky, nastav pro obě stejný jazyk pokynů. Volba **Podle každé otázky** mění obojí.
4. Po **Připravit otázky** se zobrazí dvě kontrolní pravidla. První hledá jen podle ID, druhé zná obě vyhledávací pole. Pravidla používají přímo údaje z dotazu i v textovém režimu. Slouží k vysvětlení hodnocení. Výkon porozumění jazyku jimi měřit nelze.
5. V **Náhledu zadání** zkontroluj přesné znění. **Stáhnout zadání** obsahuje celou použitou tabulku bez klíče. Sdílej pouze data, k nimž máš oprávnění. Stránka sama data nikam neposílá. Tlačítko kopírování používá systémovou schránku.
6. Přes **Vlastní odpovědi** načti jeden nebo dva úplné soubory JSONL a vyber **Vyhodnotit**. Vyber kartu sady, dva jazyky a filtr chyb nebo rozdílů. Každé porovnání páruje úplně stejné ID a název nad stejnou tabulkou.
7. **Uložit projekt** uloží připravenou tabulku, nastavení a vyhodnotitelné zdroje odpovědí do `workspace.json`. Nejdřív připrav změněnou tabulku a dokonči případné neúplné vstupy. Nedokončený formulář, poloha na stránce ani postup ve cvičení se do souboru neukládají. Po zavření stránky zůstane jen to, co sis stáhl. Soubor uchovávej soukromě.
8. **Otevřít projekt** ověří otisk, znovu sestaví otázky a vše přepočítá. Samostatný `report.json` obsahuje i správná řešení a slouží ke kontrole výsledků. Pro opětovné otevření použij `workspace.json`.

## Rozsah

| Kód | Jazyk | Kód | Jazyk |
| --- | --- | --- | --- |
| cs | čeština | en | angličtina |
| de | němčina | ja | japonština |
| zh | standardní čínština, zjednodušené písmo | hi | hindština |
| es | španělština | ar | moderní spisovná arabština |
| fr | francouzština | bn | bengálština |
| pt | portugalština, brazilská varianta | id | indonéština |
| ur | urdština | ru | ruština |

Výběr zahrnuje češtinu a třináct nejrozšířenějších jazyků podle součtu mluvčích s prvním a dalším jazykem v [přehledu Ethnologue 2026](https://en.wikipedia.org/wiki/List_of_languages_by_total_number_of_speakers#Ethnologue_(2026)). Pořadí záleží na metodice a členění jazykových variant. Kódy ve strojových souborech zůstávají dvoupísmenné. Rozhraní používá i značky `zh-Hans` a `pt-BR`. Arabština a urdština mají sazbu zprava doleva.

Přeložené jsou nové cvičení, sestavení otázek z tabulky, instrukce, vyhodnocení a chybová hlášení webové stránky. Příkazy a názvy technických polí zůstávají ustálené. Archivní stránky a výzkumné soubory 1.0.0 zachovávají původní jazyky. Při chybějících znacích zkontroluj písma dostupná v zařízení. Žádné písmo se nestahuje.

## Vlastní tabulka

Při přímém načtení bez výběru sloupců použij UTF-8 a přesně čtyři sloupce v uvedeném pořadí. Každá položka je na jednom řádku.

~~~csv
id,label,value,unit
K-17,Olše,12.4,kg
K-22,Bříza,12.5,kg
K-36,Dub,12.5,kg
K-45,Lípa,23.0,kg
~~~

- Oddělovačem může být čárka, středník nebo tabulátor. Desetinnou čárku zapni výslovně. Pro `12,5` je nejsnazší použít středník mezi sloupci. Mezery na krajích, oddělovače tisíců ani exponenciální zápis nejsou povoleny.
- Program převede číslice v hodnotách na 0–9. Rozumí i arabským, perským, dévanágarským, bengálským a plnošířkovým číslicím, znaménku − a arabskému desetinnému oddělovači ٫. Desetinná čísla porovnává přesně bez zaokrouhlení. Čísla ve cvičení se zobrazí podle jazyka obrazovky. Názvy, jednotky a ID se nepřekládají.
- ID jsou jedinečná, rozlišují velikost písmen a neobsahují mezery. Názvy musí zůstat jedinečné po sjednocení velikosti písmen a nadbytečných mezer. Vynech neviditelné znaky, uvozovky v ID a názvech i kanonicky rovnocenné duplicity.
- Limit je 2 až 200 řádků, 64 znaků v ID a 160 v ostatních polích. Vstup má nejvýš 256 KiB, očištěná tabulka nejvýš 32 KiB ve formátu JSON. Toto omezení drží velikost samostatných zadání v rozumných mezích. Balíček zadání má nejvýš 32 MiB a jeden soubor odpovědí nejvýš 2 MiB.
- Na každý řádek připadají tři úlohy v každém vybraném jazyce. Při shodě ID a názvu je nutná hodnota, jednotka a citace správného řádku. Při rozporu cituj oba řádky. Pokud některý údaj chybí, neuváděj hodnotu ani citace.

## Co znamenají výsledky

Pravidlo podle ID získá na vzorku 84/168, pravidlo s oběma údaji 168/168. Uživatel může ověřit i každou z 91 dvojic jazyků. Pro každou z nich je ve vzorku 12 společných dotazů. Jedna otázka se objevuje ve více dvojicích, takže jejich počty nelze sčítat jako nezávislá pozorování.

**Zcela správně** vyžaduje správné rozhodnutí, u hodnoty i přesné číslo a jednotku a vždy odpovídající množinu citací. **Rozhodnutí s přesnými citacemi** sleduje pouze případy vyžadující zdroje a nekontroluje znovu číselný údaj. **Neopodstatněné hodnoty** počítají odpovědi s číslem tam, kde chybí údaj nebo existuje rozpor. **Odlišné odpovědi** se počítají jen mezi dvěma platně zapsanými odpověďmi. Chybný nebo nedoručený pokus se v celkové úspěšnosti započítá jako neúspěch.

Při skutečném sběru použij stejný model, verzi a nastavení. Každé zadání posílej samostatně v novém kontextu, přesně podle pole `prompt` včetně posledního odřádkování. Nepřidávej předchozí konverzaci, další pokyny, nástroje ani pokusy. Uchovej i nedoručené nebo nepovedené odpovědi. Ověření odpovědí nekontroluje identitu modelu ani podmínky sběru.

V **REVIEW.html** najdeš českou či anglickou předlohu, místní znění, vysvětlení a všechny popisky včetně těch z webové ukázky. Jen webová ukázka umožňuje zkopírovat odkaz na veřejnou otázku nebo otevřít návrh připomínky na GitHubu. Odkaz ani návrh neobsahují tvoji odpověď nebo tabulku. O zveřejnění rozhodneš až na GitHubu.

Než z překladů vyvodíš závěry o modelech, nech jejich význam nezávisle zkontrolovat. Nejdřív dej hodnotiteli přečíst otázky bez vysvětlení. Zapiš kód jazyka, otisk revize, název položky, problém a navrženou opravu. Při změně zadání zachovej původní soubory. Ukázková tabulka je výuková a její výsledky nedokládají výkon modelu na nových datech.

Technické příkazy a formáty popisuje přiložený anglický návod. Všechny kroky lze provést místně.
