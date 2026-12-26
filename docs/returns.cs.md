# Ověření souborů při převzetí odpovědí

[English](returns.md) · [Plán porovnání](lab.cs.md) · [Pokyny pro sběr](operator.cs.md) · [Podporované verze](compatibility.cs.md)

Když někdo změní odpověď a přepočítá všechny kontrolní součty, může výsledek působit věrohodně. Proto si každý, kdo sbírá odpovědi, zaznamená otisk **ještě před předáním**. Oba otisky ulož odděleně od složek s odpověďmi. Před hodnocením pak lze ověřit každý bajt.

## Vyzkoušej kontrolu na dokončeném cvičení

Použij celý ZIP a Python 3.10 nebo novější. Jednou spusť první [cvičení Lab](lab.cs.md) s výchozí tabulkou do složky **trial**. V hlavní složce rozbaleného ZIPu ověř první pravidlo. Příkaz obsahuje známý otisk cvičného zadání.

~~~sh
python -IBS share/Veritas-Return.pyz --assignment trial/registration/reader-1 --assignment-sha256 70e42230e8aa1a6d28d2897e75689c9b8ffd4265b38b78527f88db41efbd75d3 --run trial/reader-1/collection/submission --out practice-check --lang cs
~~~

Očekávej systém 1, 24 pokusů, žádnou nepoužitelnou odpověď a žádné zdržení se odpovědi. Ulož vypsaný otisk **return SHA-256**. Opakuj příkaz bez `--out practice-check` a přidej `--sha256` následovaný uloženým otiskem. Otisk se může lišit podle data běhu. U cvičení se při hodnocení ověřují i původní záznamy pokusů. Další kroky platí pro naplánované měření s odděleným sběrem.

## Při sběru odpovědí

1. Z důvěryhodné kopie složky **share/** převezmi program **Veritas-Return.pyz**. Před spuštěním ověř jeho otisk. K tomu potřebuješ jen své zadání se soubory **Reader.zip** a **assignment.json** a samostatně zaznamenaný otisk zadání. Úplná distribuce Veritasu obsahuje i řešení.
2. Postupuj podle [návodu ke sběru](operator.cs.md). Uschovej první pokusy i soukromý záznam. Po dokončení nahraď **assigned** a **submission** vlastními cestami. Místo `ASSIGNMENT` zadej otisk svého zadání v podobě 64 malých šestnáctkových znaků.

~~~sh
python -IBS Veritas-Return.pyz --assignment assigned --assignment-sha256 ASSIGNMENT --run submission --out private-check --lang cs
~~~

3. Soubor **private-check/return.json** uchovávej v soukromí. Obsahuje počty, druhy výsledků a otisky. Zadání, text odpovědí ani název systému do něj nevstupují. I podle otisku lze rozpoznat známý běh.
4. Otisk **return SHA-256** předej oddělenou důvěryhodnou cestou. Po kontrole citlivých údajů a se svolením předej k vyhodnocení jen původní datové soubory **run.json** a **responses.jsonl**. Pokud obsah nelze sdílet, běh nepředávej. Úprava prvních odpovědí mění výsledek měření.

## Při přebírání dat

Použij vlastní důvěryhodnou kopii programu. Od každého systému přijmi mimo projekt přesně dva běžné soubory. Odmítni další soubory a odkazy. Dva otisky zadání z výstupu `Lab.py plan` dosaď za `ASSIGNMENT_A` a `ASSIGNMENT_B`. Otisky pořízené před odevzdáním dosaď za `RETURN_A` a `RETURN_B`. A je první systém v registraci, B druhý. Dodrž toto pořadí, i když druhý odevzdá odpovědi dříve.

~~~sh
python -IBS share/Veritas-Return.pyz --assignment study/registration/reader-1 --assignment-sha256 ASSIGNMENT_A --run one --sha256 RETURN_A --lang cs
python -IBS share/Veritas-Return.pyz --assignment study/registration/reader-2 --assignment-sha256 ASSIGNMENT_B --run two --sha256 RETURN_B --lang cs
~~~

Kontrola pracuje s daty bez spuštění cizího kódu. Chybný zápis, odmítnutí i překročení času zůstávají mezi pokusy. Správnost odpovědí se zatím nehodnotí. Kód 0 značí platnou strukturu souborů. S přepínačem `--fail-on-invalid` vrátí kontrola 1 při nepoužitelném pokusu. Platné zdržení se odpovědi se počítá samostatně. Kód 2 značí neshodu nebo chybu vstupu. Uschovej originály a zjisti příčinu před hodnocením.

## Jak spojit oba otisky s výsledkem

Navaž na plánované měření v [návodu Lab](lab.cs.md). Použij stejné vývojové sady ve stejném pořadí jako při registraci. Místo `STUDY` vlož uložený otisk projektu. Po vyhodnocení nahraď `SCORED` novým otiskem výsledku.

~~~sh
python -IBS Lab.py score --project study --sha256 STUDY --disjoint-from local-demo/suite --run one --run two --return-sha256 RETURN_A --return-sha256 RETURN_B --out witnessed --lang cs
python -IBS Lab.py verify --project study --sha256 STUDY --disjoint-from local-demo/suite --result witnessed --result-sha256 SCORED --return-sha256 RETURN_A --return-sha256 RETURN_B --lang cs
~~~

Hodnocení ověří oba otisky přímo na kopiích, které vyhodnotí. Doklady najdeš ve **witnessed/handoff/** a odevzdané soubory ve **witnessed/returns/**. Při kontrole výsledku se oba doklady vytvoří znovu. Když opět uvedeš nezávisle uložené otisky, ověříš i jejich shodu s uloženými záznamy. Bez svolení ke sdílení uchovej výsledky i zdrojové soubory v soukromí.

Starší porovnání bez dokladů můžeš ověřit bez obou přepínačů. Doklad vytvořený hodnotitelem až po převzetí potvrzuje jen stav právě dostupných souborů. Otisk sám o sobě nedokazuje autorství, čas sběru, totožnost modelu, nezávislost ani počet předchozích pokusů. Tyto okolnosti dolož zvlášť.
