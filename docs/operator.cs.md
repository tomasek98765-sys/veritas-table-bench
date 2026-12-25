# Jak zaznamenat první odpovědi podle plánu

**Python 3.10 nebo novější · bez dalších balíčků** · [English](operator.md)

Pro vyzkoušení místního pravidla v balíčku **reader-demo** otevři **OPEN-ME.txt**. Pro vlastní sběr použij samostatný ZIP **operator**. Obsahuje zdrojový kód pro sběr, licenční podmínky a návody. Neobsahuje otázky, řešení, plán hodnotitele ani předchozí odpovědi. Pracuj jen s důvěryhodným kódem. Kontrolní součet uvnitř balíčku ověří shodu souborů. Očekávaný otisk samotného balíčku si ověř nezávisle.

## Než spustíš čtečku

1. Rozbal ZIP **operator**. Příkazy níže spouštěj v rozbalené složce. Zadání a soukromý běh ukládej odděleně mimo složku s kódem. Hodnotitel předá **assignment.json** a **Reader.zip** společně. Očekávaný otisk SHA-256 souboru **assignment.json** získáš zvlášť. ZIP **Reader.zip** ponech zabalený. Do složky se zadáním patří jen tyto dva soubory.
2. Zjisti skutečné nastavení čtečky. Do vlastního **system.json** v UTF-8 ulož stejná pole, jaká má objekt `system` v zadání, a přidej `date` se skutečným datem zahájení v UTC ve formátu `YYYY-MM-DD`. Porovnej poskytovatele, model, revizi, rozhraní, předchozí přístup k datům, podmínky i parametry se skutečným nastavením. Zachovej typy JSON. Celé číslo `0` a desetinné `0.0` jsou dvě různá prohlášení. Do záznamů nevkládej přihlašovací údaje, osobní informace ani soukromé adresy.
3. Nahraď `EXPECTED_DIGEST` samostatně získaným otiskem. Kontrola nevolá model ani nevytvoří soubory běhu. S hodnotitelem ověř vypsaný otisk plánu. Při neshodě zjisti příčinu dřív, než začneš. Neupravuj plán nebo popis nastavení jen proto, aby kontrola prošla.

~~~sh
python -BS -m tools.assigned_reader --assignment ../task --sha256 EXPECTED_DIGEST --system ../system.json
~~~

U generativního systému uveď přesné hodnoty `temperature`, `top_p`, `seed`, `max_output_tokens` a `reasoning_effort`. Řetězec `"not-applicable"` použij jen pro parametr, který se opravdu neuplatňuje. Pro plánované porovnání je nutná známá revize, nastavení i předchozí přístup k datům. Neznámé údaje uveď mimo toto porovnání.

## Připojení schválené místní čtečky

Ukázka pouze definuje funkce. Ulož ji jako **collect.py** vedle složky **tools**. Vlastní synchronní funkci předej až po ověření oprávnění a nákladů a vypnutí automatického opakování. Sběr nemění nastavení klienta a nedokáže ověřit, zda se skutečně použilo. Pokud potřebuješ vlastní závislosti, použij prostředí, které je obsahuje.

~~~python
from pathlib import Path
from tools import assigned_reader
from veritas.protocol import object_from, read_file

task = Path("../task")
work = Path("../private-run")
settings = object_from(read_file(Path("../system.json"), 16384).decode(), "system")
options = dict(system=settings, expected_sha256="EXPECTED_DIGEST")

def first(complete_once):
    assigned_reader.preflight(task, **options)
    return assigned_reader.run(task, work, complete_once, limit=1, **options)

def continue_run(complete_once):
    progress = assigned_reader.inspect(task, work, **options)
    if progress.pending is not None:
        raise RuntimeError(progress.pending)
    return assigned_reader.run(task, work, complete_once, resume=True, **options)
~~~

Otisk nahraď i v ukázce. Zavolej jednou `first(complete_once)`. Pro zbytek zadání pak použij `continue_run(complete_once)`. První pokus se počítá. Při pokračování zachovej původní datum zahájení. V jedné pracovní složce smí zapisovat vždy jen jeden proces.

- Každé zadání včetně posledního odřádkování odešli jako jedinou uživatelskou zprávu v novém kontextu. Nepřidávej pokyny, nástroje, příklady, historii, vyhledávání ani omezení formátu. Pokus neopakuj. Modelu nikdy neposílej soubor s nastavením, celý ZIP ani pokyny pro obsluhu.
- Vrať přesné původní znění, včetně prázdného textu, vysvětlení, odmítnutí nebo neplatného JSON. Pouze pokud první pokus nevrátil žádný text, uveď potvrzený výsledek pomocí `NoReply.TIMEOUT`, `NoReply.TRANSPORT_ERROR`, `NoReply.REFUSAL` nebo `NoReply.CONTEXT_LIMIT` z `veritas.reader`.
- Přerušené volání zůstane nevyřízené. Ke kontrolnímu příkazu přidej `--inspect ../private-run`. Pokud získáš přesný původní výsledek, použij `assigned_reader.finish_pending(task, work, request_id, original_result, **options)` a potom pokračuj. Když výsledek neznáš, soukromý záznam uchovej a zastav. Neopakuj volání, neodhaduj důvod, neupravuj odpověď a nemaž značku pokusu.

## Co předat hodnotiteli

Po dokončení ukazuje `submission` na složku **../private-run/collection/submission/**. Obsahuje **run.json** a **responses.jsonl**. Před schváleným předáním ověř, že neobsahují citlivé údaje. Pokud se v odpovědi objeví soukromé informace, předání zastav a domluv se s hodnotitelem. Odpověď potají neupravuj. Ostatní soubory ponech soukromé.

Hodnotitel znovu ověří plán i pořadí čteček a vyhodnotí všechny pokusy. Úspěšná kontrola neumí potvrdit identitu modelu, skutečné podmínky běhu, úplnost informací o předchozím přístupu nebo nezávislost. Tyto údaje vyžadují další ověření. Balíček pro obsluhu používá několik společných modulů pro kontrolu záznamů. Podporované jsou v něm pouze zde popsané funkce pro sběr.
