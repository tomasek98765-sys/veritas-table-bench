# Pomohla změna pokynu?

[English](review.md) · [Porovnání A/B](prompt-trials.cs.md) · [Kontroly pro CI](ci.cs.md) · [Uložené výsledky](../experiments/anchor/RESULTS.cs.md)

Otevři místní soubor `Veritas-Languages.html`, vyber **Test AI** a načti uložené porovnání **Anchor-72 II**. Rozbal **Výsledky podle skupiny**. Připojení není potřeba. Čísla pocházejí z prvních odpovědí uložených ve verzi 1.6.

| Stejné otázky | Pokyn A | Pokyn B | Nově správně | Ztráty | Změna |
| --- | ---: | ---: | ---: | ---: | ---: |
| Čeština | 1/180 | 9/180 | 8 | 0 | +8 |
| Angličtina | 13/180 | 11/180 | 0 | 2 | −2 |
| Celkem | 14/360 | 20/360 | 8 | 2 | +6 |

Pokyn B přidal připomínku k ID otázky a citacím. Všech šest bodů navíc pochází z vyhledávání hodnot. Ani jeden pokyn neuspěl v žádném ze 120 pokusů s rozporem ani 120 pokusů s chybějícím údajem. Před změnou pokynu je proto potřeba prohlédnout i konkrétní zhoršení.

## Sleduj jedno číslo

V [uložené ukázce](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#cs) vyber anglickou tabulku přívozů, Qwen2.5 0.5B Instruct a otázku **f08**. Obě odpovědi uvádějí `0 km` bez dokladu. U A je navíc chybné ID otázky. Do přísného počtu nepodložených čísel proto vstupuje jen B. Obě odpovědi selhaly.

Ze **65** čísel nově započtených v B jako nepodložená jich **33** bylo vidět už v A pod chybným ID. Zbývajících **32** následovalo po nečitelném výstupu. Samostatná kontrola, která zahrne i jinak platné odpovědi s chybným ID, našla **32** nově viditelných nepodložených čísel. Co chtěl model sdělit nečitelnou odpovědí, nelze určit. Deset dříve započtených nepodložených čísel vystřídala neplatná odpověď. I tyto případy vyžadují kontrolu.

## Jak zopakovat rozbor bez spuštění modelů

Ve zdrojové složce použij Python 3.10 nebo novější. V úplném ZIPu ji najdeš pod názvem `developer`. Výstupní složky musejí být nové.

~~~sh
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m veritas.world review runs/anchor/A/ferries/en/test.json --out runs/one
python -BS -m veritas.world review runs/anchor/A/ferries/en/test.json runs/anchor/A/ferries/cs/test.json --out runs/two
~~~

Tímto příkazem zpracuješ všech 30 souborů i na počítači, kde příkazová řádka sama nerozbalí hvězdičky.

~~~sh
python -BS -c "from pathlib import Path; from veritas.world.cli import main; raise SystemExit(main(['review', *sorted(map(str, Path('runs/anchor').glob('*/*/*/test.json'))), '--out', 'runs/whole']))"
~~~

Ve složce jsou `review.json`, `review.md`, `review.cs.md` a `SHA256SUMS`. Z jednoho dokončeného běžného testu lze porovnat až pět čtenářů podle úlohy. Doporučení ke změně dostaneš jen u porovnání dvou pokynů. Při nesplnění zadaných mezí vrací `gate` kód 1. Úspěšný `review` vrací 0 i při doporučení prověřit chyby. Chybějící či neslučitelné vstupy vrátí 2 bez neúplného přehledu.

## Jak použít vlastní tabulky

- Při shodných názvech vyber výslovně doplňující sloupec. U polí `code,place,state,count,unit` použij `place` pro název a `state` pro rozlišení. Vznikne například `Aurora city (Minnesota)`. Doplněk vidí i model. V náhledu ověř oba údaje. Pokud se názvy opakují i po doplnění, import se zastaví.
- Pro jednu konfiguraci používej napříč tabulkami a jazyky **stejné jméno čtenáře**. Přesnou verzi, parametry, obal zadání a podmínky sběru zaznamenej zvlášť. Samotné jméno nic z toho nedokládá. Začínej vždy s prázdným kontextem a zachovej první pokus včetně chyb.
- V části **Porovnat více testů A/B** zvol všechny dokončené soukromé soubory testů JSON najednou. V prohlížeči platí limit 12 MiB na soubor a celkem 64 MiB. Na příkazové řádce předej jednotlivé cesty. Zachovej stejný režim i oba pokyny. Aplikace pozná vestavěný překlad připomínky, ostatní instrukce se musí doslova shodovat.
- Každá kombinace čtenáře, tabulky a jazyka má být zastoupena jednou. Záznamy stejné tabulky mají obsahovat totožné řádky ve stejném pořadí. Různé tabulky nesmějí opakovat dvojici ID a názvu. Opakování dřívějších chyb vyhodnocuj zvlášť. V souborech může oproti plánu chybět celý čtenář nebo tabulka, i když všechny přítomné skupiny mají stejné počty. Zkontroluj seznam.
- Čtenáři R1, R2 a tabulky T1, T2 jsou číslováni podle prvního výskytu ve vybraných souborech. Souhrnné HTML bez skriptů a JSON obsahují jen počty a označení skupin. U malých skupin mohou být citlivé i součty. Před sdílením přehled zkontroluj. Originály ulož zvlášť.

Vyzkoušej [čtyřřádkové CSV](../examples/review/places.csv) z [odhadů počtu obyvatel amerického statistického úřadu pro rok 2025](../experiments/places/PROTOCOL.md). Obě města jménem Aurora mají stejný odhad 1 643 obyvatel. O správné citaci rozhoduje stát a ID řádku. Příkaz připraví obě sady zadání a prázdný soukromý test. Nic neodesílá.

~~~sh
python -BS -m veritas.world trial --table examples/review/places.csv --columns code place count unit --qualifier state --language en --mode all --reader local-01 --out runs/prepared
~~~

## Jak výsledek číst

- **Úspěšnost podle úlohy** uvádí počet přesných odpovědí ze všech pokusů daného druhu. Neplatný výstup i výslovné zdržení se odpovědi znamenají neúspěch a mají samostatné počty. Kliknutím na podtržený výsledek otevřeš chyby daného čtenáře. Pomlčka znamená, že daná úloha chyběla.
- **Správně ve všech podobách** vyžaduje úspěch v každé zaznamenané variantě a překladu. Čtyři varianty ve dvou jazycích mohou tvořit osm pokusů pro jedinou otázku. Tady ji počítáme jednou na tabulku. Hlavní součet započítá všechny pokusy, větší tabulky proto mají větší váhu.
- **Malý vzorek** se ukáže při méně než 20 různých otázkách. Při stejných vahách připadá na jednu otázku přes pět procentních bodů. Orientační 95% Wilsonovo pásmo se týká úspěchu ve všech podobách a předpokládá nezávislé otázky. Sdílené řádky, účelový výběr i překlady mohou tento předpoklad porušit. Pásmo slouží pro představu o nejistotě. Neurčuje doporučení ani rozdíl A/B.
- **Citlivost** ukazuje rozpětí změn v procentních bodech po vynechání vždy jedné tabulky u všech čtenářů a jazyků. U jediné tabulky se postupně vynechá celá dvojice vyhledání a rozporu, případně jedna otázka na chybějící údaj včetně všech opakování. U jediné skupiny rozpětí nelze určit. Ve skutečném skóre zůstávají všechny pokusy.
- **Doporučení** upozorňuje hlavně na nová nepodložená čísla, nové chybné citace u správné hodnoty, zhoršení platnosti nebo ztráty uvnitř skupin. Při shodě celkového skóre se mohou změnit jednotlivé chyby. Zisk pouze po neplatných výstupech, cílený výběr, zbývající rizika, malý vzorek, ztráty či nestálé zlepšení vyžadují další ověření. Nejsilnějším doporučením je zkouška na nezávislých datech. Vlastní meze nastavíš přes [kontroly pro CI](ci.cs.md).

Hodnoty s příponou `_bp` jsou v setinách procentního bodu. Poloviny zaokrouhlujeme od nuly.

## Porovnej skutečné obce

Otevři **Places-72** a zvol **Ukázat rozpor se stejnou hodnotou**. V tabulce Aurora je u obou stejnojmenných obcí 1 643 obyvatel. U otázky **a12** se kód Minnesoty neshoduje s názvem obce v Texasu. Odpověď musí citovat oba řádky a neuvádět číslo. Přepni model nebo jazyk a prohlédni si stejný případ. [Studie 216 dvojic](../experiments/places/RESULTS.cs.md) se řídí [zveřejněným pravidlem](../experiments/places/PROTOCOL.md#česky) pro celý vzorek. Rozbor právě zobrazených 12 dvojic hodnotí jen tento výběr.
