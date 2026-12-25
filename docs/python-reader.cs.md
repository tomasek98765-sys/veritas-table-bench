# Jak zapojit čtečku v Pythonu

[English](python-reader.md) · [Spustitelná ukázka](../examples/reader.py) · [Výběr zadání](submissions.md#choose-a-task) · [Plán porovnání](plans.md)

Stačí synchronní funkce, která přijme jeden řetězec a vrátí původní odpověď z jediného pokusu. Veritas ověří zadání, uloží výsledek a pak přejde k dalšímu dotazu. Po dokončení vytvoří soubory **run.json** a **responses.jsonl**. Potřebuješ Python 3.10 nebo novější. Samotný sběr nevyžaduje připojení k internetu ani knihovnu poskytovatele modelu.

## Zkus to bez připojení

Příkazy spusť v důvěryhodné kopii zdrojů nebo v úplném ZIPu po rozbalení. Vyber nové složky. První příkaz připraví [pilot z dat ČSÚ](territories.cs.md). Místní pravidlo podle kódu a názvu zpracuje 13 otázek, při pokračování zbývajících 67. Poslední příkaz vyhodnotí výsledek.

~~~sh
python -BS -m tools.territories --out runs/input
python -BS -m examples.reader --packet runs/input/Territories-80.zip --work runs/local --limit 13
python -BS -m examples.reader --packet runs/input/Territories-80.zip --work runs/local --resume
python -BS -m tools.review_run --task territories-80 --submission runs/local/submission --html --out runs/checked
~~~

Otevři **runs/checked/review.html** a přepni na **CS**. Ukázkové pravidlo má **32/80** správně a ve 48 případech se zdrželo rozhodnutí. Slouží k předvedení sběru. Ve studii nad údaji ČSÚ byly použity dva jiné systémy.

## Připoj vlastní funkci

Nainstaluj balíček wheel nebo pracuj ve zdrojovém kódu. Zkopíruj [šablonu](../examples/study/system.template.json) do **system.json** a vyplň [skutečné nastavení](submissions.md#describe-the-reader) včetně data zahájení. Při pokračování ponech stejné hodnoty. Do souborů s výsledky nepatří přihlašovací údaje ani soukromé informace.

Pro srovnání nejdřív ulož [plán](plans.md) na straně hodnotitele. Obsluze čtečky předej ZIP, ověřený otisk **requests.jsonl** a pokyny k nastavení. Správné odpovědi, zdrojový kód se sadami a hotové přehledy ponech stranou. Následující otisk patří k Territories-80.

~~~python
import json
from pathlib import Path
from veritas.reader import inspect_run, run_reader

packet = Path("Territories-80.zip")
work = Path("runs/my-reader")
settings = json.loads(Path("system.json").read_bytes())
options = dict(system=settings,
               expected_sha256="025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4")

def collect(complete_one_prompt):
    first = run_reader(packet, work, complete_one_prompt, limit=1, **options)
    print(first.recorded, first.total)
    state = inspect_run(packet, work, **options)
    if state.pending is not None:
        raise RuntimeError(state.pending)
    return run_reader(packet, work, complete_one_prompt, resume=True, **options)
~~~

Funkci `collect` předej svou čtečku. První odpověď je součástí výsledku. Pokud pokračuješ v existujícím běhu, použij přímo `run_reader` s volbou `resume=True`. Místo ZIPu můžeš zadat složku se třemi soubory. Kontrola otisku před prvním voláním odhalí záměnu úlohy. O původu modelu sama nic nevypovídá.

- Předávej celé zadání včetně posledního odřádkování jako jedinou zprávu uživatele v novém kontextu. Vypni automatické opakování i v klientovi. Dodrž nastavení z plánu. Nepřidávej příklady, nástroje, historii ani další instrukce.
- Vrať přesné znění odpovědi včetně mezer, chybného formátu nebo prázdného řetězce. Slovní odmítnutí je také text. Jen pokud čtečka **nevrátila žádný text**, použij potvrzený stav `NoReply.TIMEOUT`, `NoReply.TRANSPORT_ERROR`, `NoReply.CONTEXT_LIMIT` nebo `NoReply.REFUSAL` z `veritas.reader`. Tyto pokusy se počítají mezi neúspěšné.
- Do jedné soukromé složky zapisuj vždy jediným procesem. Použij důvěryhodné místní úložiště i vlastní kód. Funkce běží se stejnými oprávněními jako volající program. Veritas nemůže ověřit nastavení klienta, oddělení kontextů, účtování ani případná opakování u poskytovatele.

## Po přerušení

Před každým voláním se vytvoří záznam o zahájení. Po výjimce nebo zastavení procesu vrátí `inspect_run(packet, work, **options)` v poli `pending` identifikátor nedokončeného pokusu. Při pokračování vznikne výjimka `PendingAttempt` ještě před dalším voláním. Po zastavení původního běhu ověř, co se s pokusem skutečně stalo. Nezadávej otázku znovu.

Pokud se podařilo dohledat původní odpověď nebo potvrzený stav bez textu, ověř identifikátor pokusu v záznamu svého systému a ulož výsledek.

~~~python
from veritas.reader import finish_pending

def recover(request_id, original_result):
    return finish_pending(packet, work, request_id, original_result, **options)
~~~

Když výsledek nelze zjistit, ponech běh nedokončený a vynech ho ze srovnání. Při poškození souborů zachovej originály pro kontrolu. Nemaž záznamy o zahájení a neopravuj odpovědi. Po výpadku při závěrečném ukládání můžeš z dokončených pokusů znovu vytvořit chybějící výstup bez dalších volání.

`Progress` obsahuje `total`, `recorded`, `added`, `pending`, `requests_sha256` a `submission`. Po kontrole [původu a oprávnění k šíření](submissions.md#submit-for-review) sdílej pouze dva soubory ze složky **submission/**. Pracovní složku včetně informací o zdroji ponech u obsluhy čtečky. Místní kontroly zachytí neúplné zápisy a nechtěné změny. Nedokážou vyloučit úmyslnou úpravu, obnovu starší kopie nebo opakování jinde.
