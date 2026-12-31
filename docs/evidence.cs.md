# Které řádky dokazují odpověď?

[English](evidence.md) · [Původní hodnocení](scoring.md) · [Záznam pokusu s okresy](../experiments/edits/README.md#česky)

[Otevři příklad s cenou](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#cs) nebo v souboru **Veritas-Languages.html** zvol **Cvičení → Které řádky dokazují odpověď?** Nech vybraný řádek B. Tarif P stojí ve středu 10 JPY. Cenu samostatně dokládají A i B. Přepni na **Zakázat B**. Částka je stále správná, ale citace už nevyhovuje. Odznač B a vyber pouze A.

Všech **22 českých a anglických úloh** slouží k procvičení a ověření hodnocení. Příklad se Sokolovem používá dva [skutečné údaje ČSÚ](../experiments/districts/CREDIT.txt). Pod ním je samostatný záznam pokusu na úplné tabulce. Tlačítkem **Vložit JSON** si zobrazíš zadání bez řešení a vyzkoušíš vlastní odpověď. Kontrola probíhá v prohlížeči. Pro vlastní tabulku s novými pravidly použij Python. Původní testy nad CSV a zveřejněné studie si zachovávají svá pravidla.

## Dvě odpovědi na stejnou otázku

[Otevři porovnání](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p02&view=compare#cs) nebo v libovolné úloze zvol **Porovnat dvě**. Na začátku uvidíš dvě výukové odpovědi. Nejde o výstupy skutečných modelů.

1. U **P02** uvádějí obě odpovědi **10 JPY**. První cituje zakázaný řádek B. Druhá cituje A, takže projde. U B klepni na **1**, tím ho odebereš. U A klepni na **1** a první odpověď bude správně.
2. Zvol **Bez zákazu**. U **P01** obstojí každý z obou zdrojů. U **E12** mohou být správná dokonce dvě různá čísla, pokud každé doložíš vlastní dvojicí řádků. U **P09** nerozhoduje přidaná desetinná nula ani pořadí citací.
3. Změň hodnotu nebo jednotku v jednom ze sloupců. Rozdíly jsou označené modře a popsané nad tabulkou. Samotná odlišnost není chyba. Volba **Obnovit dvojici** vrátí obě původní ukázky. Na telefonu procházej všech 22 úloh šipkami.
4. Po prvním klepnutí na **Vložit JSON** dostaneš kopie obou upravitelných odpovědí. Každou můžeš nahradit jedním řádkem JSON o nejvýše 16 384 jednotkách UTF-16. Tyto návrhy se dál upravují odděleně od výběru řádků. Při chybě formátu se porovnání polí zastaví. Druhá odpověď dál dostane vlastní hodnocení. V tabulce je vidět prvních 12 citací a počet zbývajících. Kontrola zahrne všechny.
5. V režimu **Zadání** vyber **Rozdílné ceny**. Zákaz citace nevyřeší rozpor cen. Potom zvol **Když je rozpor řešením**. Původní cvičení výslovně uznává rozpor doložený oběma řádky. Tyto samostatné ukázky nemění vybranou otázku ani výsledek.

Modelu zkopíruj pouze **Zadání pro AI**. Vložené odpovědi zůstanou v otevřené stránce. Po přepnutí úlohy, odchodu do jiné části aplikace nebo obnovení stránky se smažou. Adresa odkazuje na úlohu a režim, žádná odpověď v ní není. Režimy **Jedna odpověď** a **Porovnat dvě** se upravují samostatně.

## První zkouška bez připojení

V úplném balíčku otevři složku **developer**. Stačí Python 3.10 nebo novější. Použij nové výstupní složky.

~~~sh
python -BS -m veritas.evidence demo --lang cs --out ukazka
python -BS -m veritas.evidence score --cases ukazka/cases.jsonl --predictions ukazka/review/worked.jsonl --out prvni-kontrola
~~~

Pokud jsi nainstaloval wheel, použij `python -m veritas.evidence` bez přepínače `-S` nebo příkaz `veritas-evidence`. Kontrola **22/22** používá vzorové odpovědi. Nevypovídá o výkonu žádného modelu. Pro skutečné měření dej čtečce pouze složku **reader/**. Obsahuje zadání, podmínky, tabulky a pokyny. **review/** s řešením a zdrojové soubory si nech zvlášť. Uchovej první odpovědi, verzi modelu, zadání a nastavení. Veřejné ukázky se nehodí jako dosud neviděná testovací sada.

### Porovnání dvou ukázkových souborů

Spusť po předchozím příkazu `demo`. Tento příklad záměrně vrátí kód **1**.

~~~sh
python -BS -m veritas.evidence compare --cases ukazka/cases.jsonl --first ukazka/review/first.jsonl --second ukazka/review/second.jsonl --out dvojice
~~~

Z 22 dvojic uspějí obě odpovědi v 5 případech, jen první ve 3, jen druhá ve 13 a ani jedna v 1 případě. Pokud za druhý soubor dosadíš **worked.jsonl** ze složky **review/** a zvolíš novou výstupní složku, dostaneš kód **0**.

Odpovědi se přiřadí podle ID otázky a vyhodnotí se podle stejných pravidel. V **report.json** najdeš pod `first` a `second` samostatné souhrny. Každý řádek v **results.jsonl** obsahuje oba verdikty, výsledek dvojice, změněná pole, společné citace a ID uvedená jen na jedné straně. Přehled dokládá SHA-256 všech tří vstupních souborů. Ponech ho v soukromí, ID a navržené opravy mohou prozradit část dat.

Kód **1** znamená chybu ve druhém souboru nebo vadnou odpověď se známým ID na kterékoli straně. Taková dvojice má `difference: null` a samostatné počítadlo. Kód **2** označuje problém se zadáním, souborem nebo přiřazením odpovědí. Porovnání se v tom případě nezapíše. Volba `--expect-cases-sha256` pohlídá změnu sady otázek. Shoda ID sama o sobě nedokazuje, jaká data model skutečně dostal.

## Vlastní tabulka

Následující řádek ulož do **moje.jsonl**. Každý záznam obsahuje úplnou tabulku, druh úlohy, přesné podmínky a případné zákazy citací. Každé uvedené pole je povinné. Číselné údaje ve zdroji jsou desetinné řetězce s tečkou. ID řádků musí být jedinečná i napříč spojovanými tabulkami.

~~~json
{"id":"q1","op":"price","rows":[{"id":"A","plan":"P","days":["Mon","Tue","Wed"],"value":"10","unit":"JPY"},{"id":"B","plan":"P","days":["Wed","Thu","Fri"],"value":"10","unit":"JPY"},{"id":"C","plan":"Q","days":["Mon","Tue","Wed","Thu","Fri"],"value":"10","unit":"JPY"}],"query":{"plan":"P","day":"Wed","policy":"any","evidence":"one","also":null},"exclude":[]}
~~~

Do **odpovedi.jsonl** ulož pro každou otázku jeden řádek. Tato odpověď pro středu platí. Pro úterý by stejný řádek nevyhověl.

~~~json
{"id":"q1","status":"answer","value":"10","unit":"JPY","citations":["B"]}
~~~

**Kontrola před odesláním.** Po příkazu `prepare` otevři **review/checks.jsonl**. U každé otázky je stav, počet přípustných možností a stručná rada ve zvoleném jazyce. Při závadě se složka **reader/** nevytvoří. Oprav podmínky zadání a připrav celou sadu znovu.

~~~sh
python -BS -m veritas.evidence prepare --lang cs --cases moje.jsonl --out priprava
python -BS -m veritas.evidence score --cases priprava/cases.jsonl --predictions odpovedi.jsonl --out vysledek
~~~

V nové kopii zkus `"exclude":["B"]`. Ponech stejnou odpověď. Tentokrát nesmí projít kontrolou citací. Chceš-li ověřit, že hodnotíš stejnou sadu, přidej k `score` přepínač `--expect-cases-sha256` s hodnotou **cases_sha256** z původního **inventory.json**. Ověř také jazyk a otisky souborů ve složce **reader/**. Otisk sám o sobě nedokazuje, co model ve skutečnosti dostal.

## Jak číst výsledky

- **answer_correct** ověřuje hodnotu i jednotku. Odpověď může použít desetinnou čárku nebo tečku. Porovnání nezaokrouhluje. Jednotka rozlišuje malá a velká písmena. U `argmax` se porovnává přesný název.
- **evidence_sufficient** znamená, že mezi citacemi je alespoň jedna úplná platná skupina pro některou odpověď.
- **evidence_exact** vyžaduje právě jednu přípustnou skupinu bez přebývajících řádků. Na pořadí nezáleží. Opakování ID je chyba formátu.
- **joint** vyžaduje, aby citace obsahovaly úplný důkaz přímo pro uvedenou hodnotu a jednotku.
- **passed** vyžaduje správnou odpověď i přesně odpovídající sadu řádků. Jsou-li platné trasy R1+R2 a R3+R4, dvojice R1+R4 na sebe nenavazuje. R1+R2+R4 správnou trasu obsahuje, ale cituje jeden úsek navíc.
- **overlap** uvádí počet shod, počet odevzdaných a počet potřebných citací. Počet shod vydělený počtem odevzdaných citací udává přesnost. Při dělení počtem potřebných citací získáš úplnost. Podíl má smysl jen při nenulovém jmenovateli. Porovnává se vždy s jedinou úplnou sadou s nejlepším F1, při shodě rozhodne ustálené pořadí. Částečná shoda na úspěch nestačí.
- **repair** ukazuje jednu možnou opravu. Původní odpověď nepřepisuje. V **keys.jsonl** najdeš všechny přípustné alternativy.
- Návratový kód **0** značí úspěch, **1** chybu hodnocené odpovědi a **2** problém se zadáním, vstupem nebo souborem. Vadná odpověď s rozpoznaným ID se započítá jako neúspěch. Chybějící, přebytečná nebo opakovaná ID otázek, neplatný JSON a zdvojená pole běh zastaví. Prázdné řádky se nevynechávají. Každý výstup má kontrolní součty a nepřepisuje starší výsledky.

## Jaké druhy úloh lze ověřit

Přesné názvy polí uvidíš v **ukazka/cases.jsonl**. Veritas vychází ze strukturovaných podmínek, sám je neodvozuje z volného textu. Zadanou operaci přepočítá nad tabulkou. Hodnotí výsledek a důkazy. Postup uvnitř čtečky tím zjistit nelze.

| Operace | Ukázky | Co se ověřuje |
| --- | --- | --- |
| `lookup` | e01, e02 | Jeden řádek se správným kódem, názvem i rokem. Každý rovnocenný záznam platí. Rozdílné hodnoty vyžadují kontrolu. |
| `price` | p01–p09 | Tarif a den. `any` vyžaduje shodu, `unique` zakazuje překryv, `first` výslovně stanoví pořadí. `also` požaduje další den. `one` znamená jeden řádek, `all` a `audit` všechny platné řádky. `trace` vyžaduje chybějící záznam o účtování. |
| `count` | e03, e13 | Počet položek přísně nad hranicí. `contributors` cituje všechny započtené položky, při nulovém počtu žádnou. `all` cituje celou skupinu pro kontrolu úplnosti. |
| `join` | e04 | Jeden řádek s názvem a druhý s hodnotou ve správném roce. Musí je spojovat stejný kód. Název s více kódy je třeba upřesnit. |
| `argmax` | e05 | Název jedné položky s nejvyšší hodnotou a její řádek. Při shodě lze vybrat kteréhokoli vítěze s odpovídající citací. |
| `maximum` | e06–e09 | `one` vyžaduje jednoho vítěze, `winners` všechny vítěze. U `prove` známe soupisku, ale vidíme jen citované výsledky. Když někdo dosáhl pevného stropu, stačí jeho řádek. Jinak je nutná celá skupina. |
| `route` | e10 | Oba navazující úseky jedné trasy s jedinou mezizastávkou. Časy spojů se neposuzují. |
| `at_most` | e11 | Jedno pozorování nejvýše na dané hranici a jeho vlastní řádek. |
| `duplicate` | e12 | Opakovaná hodnota a dva různé řádky, které ji skutečně obsahují. |

**Zákaz citace neruší platnost pravidla.** Pokud mají platné řádky různé ceny, zákaz citování jednoho z nich rozpor nevyřeší. Příkaz `prepare` zablokuje export celé sady pro čtečku a vypíše důvody, když pravidlo chybí, nelze uvést povolený zdroj, hodnoty si odporují nebo není doložený výběr účtovacího systému. Chybná úloha se nikdy nepřičte modelu jako chyba. Původní úlohy na rozpory a chybějící údaje zůstávají dostupné beze změny.

Na jeden běh připadá nejvýše 1 000 otázek, 256 řádků v tabulce, 4 096 přípustných skupin na otázku a 8 MiB na vstupní soubor. Počty a srovnání předpokládají v každé skupině jeden záznam na položku, úplná data a shodné jednotky. Nejdřív ověř rozsah zdroje. Nad neúplnou tabulkou může i správně provedený výpočet dát zavádějící výsledek.

## Kontrola hodnoticího programu

[Andrei (Kreout)](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/2) navrhl prověřit shodná čísla, rovnocenné záznamy, odvozené výsledky a spojení tabulek. [John6666](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/4) přidal překrývající se ceník, úplné skupiny důkazů a pokus se změnou věku. Jde o rozšíření původních pravidel. Komentáře nedoložily, že by původní studie okresů zamítala platné odpovědi.

U šesti otázek v ceníku se třemi možnými citacemi je **7 platných a 11 chybných odpovědí**. Pouhá shoda částky a měny by uznala 11 chybných odpovědí. Volba jediného prvního řádku by jednu oprávněnou citaci zamítla. Nová pravidla pokrývají všech 18 rozhodnutí. Jde o malý kontrolní příklad. Při sestavení se dále ověřuje všech šest pořadí ceníku, všechny podmnožiny citací pro vybrané odpovědi a další chybné vstupy.

Při opětovné kontrole **384 archivovaných odpovědí** na řešitelné otázky v sadě Districts vyšel stejný verdikt ve všech 384 případech. Všech **60 správných hodnot s chybným zdrojem** stále neprojde. Jsou to znovu vyhodnocené záznamy, žádné nové odpovědi. Samostatné testy kontrolují 3 456 variant ceníku, 36 variant spojení tabulek a shodu počtů a maxim s databází SQLite.

~~~sh
python -BS -m tools.evidence_audit
python -BS -m tests.test_evidence_browser
python -BS -m experiments.edits.prefix
python -BS -m unittest tests.test_evidence_properties
~~~

Druhý příkaz potřebuje Node.js. Třetí přepočítá záznamy pokusu s okresy bez spuštění čteček. [Návod a omezení](../experiments/edits/README.md#česky) popisují i zopakování obou malých neuronových modelů.
