# Od jedné tabulky k ověřenému porovnání

[English](lab.md) · [Pokyny pro sběr odpovědí](operator.cs.md) · [Překryv vstupů](overlap.cs.md) · [Ověření předání](returns.cs.md) · [Kompatibilita](compatibility.cs.md)

Rozbal celý ZIP. Příkazy spouštěj ve složce se souborem **Lab.py** pomocí Pythonu 3.10 nebo novějšího. Ve zdrojovém repozitáři nahraď `python -IBS Lab.py` příkazem `python -BS -m tools.lab`. Při práci v repozitáři uchovávej vstupy i výstupy mimo správu verzí, například ve složce **runs/**. Podle systému může být Python dostupný pod názvem `python3` nebo `py -3`. Nepotřebuješ další balíčky, připojení ani přihlašovací údaje. Pro každý výstup zvol novou složku.

## Vyzkoušej celý postup

~~~sh
python -IBS Lab.py practice --out trial --lang cs
~~~

Otevři **trial/result/index.cs.html** a zvol **Projít původní odpovědi**. V části **Porovnat dvojice CS a EN** najdeš případy, kdy systém chyboval v obou jazycích. Obě pravidla používají pouze viditelnou tabulku a otázku. Ani jedno není model AI.

| Kontrola | A · Pouze ID | B · ID i název |
| --- | ---: | ---: |
| Běžné dotazy | 8/8 | 8/8 |
| Rozpor mezi ID a názvem | 0/8 | 8/8 |
| Chybějící údaj | 4/8 | 8/8 |
| Všechny dotazy | 12/24 | 24/24 |
| Správně v obou jazycích | 6/12 | 12/12 |

Jakmile pravidlo A najde ID, vrátí číslo i při rozporu nebo chybějícím názvu. U všech 12 chyb je číslo skutečně uvedeno v citovaném řádku. Zkus porovnat ID i název v řádku s celou otázkou. Kontrola samotného čísla na osmi běžných dotazech tyto chyby zcela přehlédne.

## Pozastavení, pokračování a ověření

Spusť nové cvičení. **Otisk projektu SHA-256** vypsaný před první odpovědí si ulož mimo složku projektu. Těmito 64 znaky nahraď každý výskyt `PROJECT` v dalších příkazech. Otisk registrace a otisky jednotlivých zadání jsou jiné.

~~~sh
python -IBS Lab.py practice --out paused --limit 7 --lang cs
python -IBS Lab.py status --project paused --sha256 PROJECT --lang cs
python -IBS Lab.py resume --project paused --sha256 PROJECT --lang cs
~~~

Každé pravidlo má nejprve sedm uložených odpovědí a po pokračování přidá dalších 17. Zvlášť si ulož **otisk výsledku SHA-256** a nahraď jím `RESULT`. Ověření zkontroluje záznamy obou pravidel, z původních odpovědí znovu sestaví všechny soubory výsledku a porovná je po bajtech. Nevyžádá další odpovědi. I při pokračování po půlnoci zůstanou v záznamech původní data zahájení.

~~~sh
python -IBS Lab.py verify --project paused --sha256 PROJECT --result-sha256 RESULT --lang cs
~~~

Do projektu zapisuj vždy jen jedním procesem. Pokud se pokus přerušil po zaznamenání jeho začátku, `status` ukáže ID dotazu a `resume` se zastaví před spuštěním kteréhokoli pravidla. Složku zachovej. U jednorázového cvičení můžeš vytvořit nové v jiné složce. Při skutečném sběru použij [postup obnovy](operator.cs.md) pouze pro známý původní výsledek. První odpověď nikdy nenahrazuj dalším pokusem.

## Použij vlastní data

Připrav malé CSV bez citlivých údajů v UTF-8 s přesně touto hlavičkou, jedinečnými kódy a názvy, desetinnou tečkou a alespoň dvěma řádky. Dvojité uvozovky jsou vyhrazeny pro znění otázek. Tato tabulka se liší od vestavěného cvičení. Ulož ji jako **local.csv**.

~~~csv
id,label,value,unit
R-11,Quartz,18.5,g
R-12,Opal,18.5,g
R-13,Beryl,6.4,g
~~~

~~~sh
python -IBS Lab.py practice --table local.csv --out local-demo --lang cs
~~~

Ke každému řádku vzniknou tři typy otázek ve dvou jazycích. Každý dotaz obsahuje celou tabulku. CSV smí mít nejvýše 1 MiB a výsledná sada dotazů 64 MiB. Všechny vyzkoušené tabulky patří do vývojových dat. Pokud už máš jiné sady pro sběr odpovědí, před registrací také [prověř překryvy](overlap.cs.md).

## Připrav dvě samostatná zadání

1. Do **fresh.csv** vlož jiné řádky, které smíš použít. Ověř původ, jednotky, překlady a právo předat každou tabulku. Pro oba systémy připrav [popis](../examples/study/system.template.json). Při plánování vynech datum. Uveď skutečného poskytovatele, model, revizi, rozhraní, nastavení a dřívější přístup k datům. Dodrž shodné podmínky hodnocení. První soubor je výchozí systém.
2. Spusť příkaz pro kontrolu řešení. Nezávislému kontrolorovi s oprávněním vidět data předej pouze **forms/Review.html**. Jeho soubor **review.json** porovnej s referenčním řešením. Záznam o kontrole uchovej soukromě. [Návod ke kontrole](key-review.cs.md) vysvětluje její meze.

~~~sh
python -IBS Lab.py review --table fresh.csv --out forms --lang cs
python -IBS Lab.py plan --table fresh.csv --system a.json --system b.json --key-review review.json --disjoint-from local-demo/suite --out study --lang cs
~~~

Při vývoji bez kontrolora vynech `--key-review review.json` a zaznamenej toto omezení. Další vývojové sady zadávej pomocí `--disjoint-from` ve stejném pořadí při každém kroku. Ukázka používá **local-demo/suite**. Registrace kontroluje dvanáct starších úloh, vestavěná vývojová data, ukázkové cvičení a Values-96. K zastavení může stačit i shoda kódu a názvu použitého v otázce. Úspěšná kontrola nedokazuje nezávislost, vlastnictví, dřívější přístup k datům ani čas registrace.

3. Před předáním zadání si ulož otisk projektu mimo **study**. Tento nový otisk použij místo `STUDY`. Každý dostane jen **study/registration/reader-1** nebo **study/registration/reader-2** a důvěryhodnou cestou odpovídající otisk zadání. Složky obsahují shodné ZIPy s dotazy a různé záznamy zadání. Celá složka **study** obsahuje zdrojovou tabulku i řešení a nesmí se předávat.
4. Postupuj podle [návodu k zadání](assignments.cs.md) se samostatně schválenou implementací. Pro každou přesnou uživatelskou zprávu použij čistý kontext. Zachovej první odpověď i při neplatném formátu a zaznamenej i chybějící odpovědi. Lab žádného poskytovatele nevolá. Od každého systému převezmi jen **run.json** a **responses.jsonl** ve složkách **one** a **two** mimo projekt. Nespouštěj cizí kód.
5. Pokud chceš výsledek propojit s nezávisle uloženými otisky, před odevzdáním postupuj podle [návodu k předání](returns.cs.md). Pro porovnání bez těchto volitelných dokladů vyhodnoť obě složky v pořadí registrace. Ulož otisk výsledku jako `SCORED` a znovu jej ověř. Výsledek zahrnuje obě původní sady odpovědí. Chraň ho stejně jako zdrojová data.

~~~sh
python -IBS Lab.py score --project study --sha256 STUDY --disjoint-from local-demo/suite --run one --run two --out scored --lang cs
python -IBS Lab.py verify --project study --sha256 STUDY --disjoint-from local-demo/suite --result scored --result-sha256 SCORED --lang cs
~~~

## Jak číst výsledek

- Přehled otevřeš v **index.cs.html**. V **audit/review.html** najdeš otázky, řešení i odpovědi. **Pairs.cs.html** ukáže zlepšení, zhoršení i změnu úspěšného jazyka. Každou dvojici počítáme jednou. Obě otázky spolu souvisejí.
- **audit/criteria/CHECKS.md** porovnává tři nároky na citace. Do výsledného skóre vstupuje pouze přesná shoda. **audit/junit.xml** obsahuje i po úspěšném ověření všechny chyby.
- K `score` nebo `verify` přidej `--fail-on regression` nebo `--fail-on new-unsupported` pro zachycení ztracené správné odpovědi či nového nepodloženého čísla u B. Kód 0 znamená úspěch požadovaného kroku včetně plánovaného pozastavení. Kód 1 znamená, že platné porovnání odhalilo sledovanou chybu. Kód 2 značí neplatný vstup nebo neúspěšný krok. První uložený výsledek zachovej.
- Pro jiné typy otázek použij [návod k registraci](fresh-study.cs.md). Před sdílením schválených podkladů si přečti [pravidla pro příspěvky](submissions.md#submit-for-review). Žádný z těchto příkazů data nenahrává.
