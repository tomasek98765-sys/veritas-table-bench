# Čtečka rozpoznala rozpor, ale citovala jiný okres

[English](citations.md) · [Plán rozboru](citation-audit-plan.md)

V doplňku s kontrolou citací otevři **review.html** a vyber **Česky**. První příklad pochází z pilotu nad údaji ČSÚ. V otázce na věk se kód **CZ0324** (Plzeň-jih) rozchází s názvem **Plzeň-sever** (CZ0325). Klasifikátor BernoulliNB rozpor rozpoznal a uvedl dva existující řádky. Jeden z nich však patří okresu **CZ0323**, Plzeň-město, který otázka výslovně vyloučila. Zapni **Celá tabulka** a zkontroluj názvy. Tlačítkem **Další** přejdeš na druhý rok. Obě otázky jsou v angličtině. Rozhraní zachovává původní znění.

**Vyzkoušej i jinou chybu.** Zvol **Šest formulací**, **DecisionTreeClassifier**, **Oba jazyky** a **Číslo z citace, přesto chyba**. Vyhledej `q-8deba411817802fbe8958f97`. Čtečka opsala 228,98 USD z řádku DP11-120. Částka i citace souhlasí. Zadavatel ale tento požadavek zrušil. Náhradní název „Jižní točna“ v tabulce chybí. Správný výsledek je `unknown` bez citace. Anglickou verzi najdeš pod `q-3fb17fca98d2c67710045410`. Tato tabulka je smyšlená.

## Co odhalí přísnější kontrola

Každý další sloupec vyžaduje splnění všech předchozích podmínek. **Řádek** u čísla ověří shodu hodnoty a jednotky s citovaným řádkem. U rozporu stačí dva různé existující řádky. U chybějícího údaje se očekává odpověď bez citací. **Odpověď** zkontroluje navíc rozhodnutí a případnou očekávanou hodnotu s jednotkou. **Přesné citace** ověří také konkrétní řádky, které otázka vyžaduje. Počet pokusů každého klasifikátoru je v názvu studie.

| Studie | Klasifikátor | Řádek | Odpověď | Přesné citace | Chybné citace / správné odpovědi | Chyby / čísla shodná s citací |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Depots-864 | BernoulliNB | 864 | 622 | 574 | 48/622 | 48/238 |
| Depots-864 | DecisionTreeClassifier | 864 | 524 | 524 | 0/524 | 50/204 |
| Wordings-5184 | BernoulliNB | 5184 | 3755 | 3473 | 282/3755 | 269/1417 |
| Wordings-5184 | DecisionTreeClassifier | 5184 | 3209 | 3209 | 0/3209 | 149/1070 |
| Tables-576 | BernoulliNB | 576 | 354 | 350 | 4/354 | 2/94 |
| Tables-576 | DecisionTreeClassifier | 576 | 264 | 264 | 0/264 | 0/48 |
| Territories-80 | BernoulliNB | 80 | 54 | 52 | 2/54 | 0/18 |
| Territories-80 | DecisionTreeClassifier | 80 | 48 | 48 | 0/48 | 0/16 |

**Chybné citace** jsou odpovědi, které prošly druhou kontrolou a selhaly při třetí. Ve všech takových případech čtečka správně ohlásila rozpor a citovala nesprávnou dvojici. Ani jednou neměly oba požadované řádky stejnou hodnotu s jednotkou. Ve studii Wordings tímto způsobem selhalo 282 z 3 755 přijatých odpovědí BernoulliNB (7,51 %). V každém jazyce jich bylo 141. České otázky přitom měly 1 887 přijatých odpovědí a anglické 1 868. Rozhodovací strom takovou chybu neudělal, celkově ale vyřešil méně otázek správně.

**Čísla shodná s citací** zahrnují jen případy, kdy hodnota i jednotka souhlasí s citovaným řádkem. Všechny chyby v posledním sloupci nastaly tam, kde měla čtečka ohlásit rozpor nebo chybějící údaj. Počty zde vycházejí stejně jako u pole `unsupported_numbers`. Obě metriky se obecně mohou lišit.

### Omezení

- Jde o zpětný rozbor dvou místních klasifikátorů se společným postupem pro čtení tabulky. Trénovaly na 500 vývojových otázkách, které jsou z této analýzy vynechány. Žádný jazykový model jsme zde neměřili. Když jsme sepisovali [plán](citation-audit-plan.md), znali jsme starší skóre a jednotlivé chyby.
- Všech 864 zadání i první odpovědi z Depots se opakují ve Wordings. Po odstranění tohoto překryvu zbývá ze 336 řádků souboru **wrong-evidence.jsonl** celkem 288 různých dvojic klasifikátoru a dotazu. I ty mohou mít společnou otázku, formulaci či tabulku. Výsledky jednotlivých studií uváděj odděleně.
- Český pilot používá upravený výběr z dat ČSÚ za rok 2024 a z opraveného vydání pro rok 2025. Otázky včetně rozporů vznikly ve Veritasu. Chybu udělala čtečka. Závěr nevypovídá o chybovosti statistických podkladů. Odkazy na prameny, popis úprav a licenci CC BY 4.0 najdeš v **DATA.txt**.
- Druhý výpočet používá stejná zadání, anotace a odpovědi jako benchmark. Shoda ověřuje výpočet. Nezaručuje nestrannost anotací, nezávislý sběr ani budoucí úspěšnost. Veřejné otázky nelze vydávat za utajenou zkoušku.

## Jak zopakovat kontrolu

Stačí Python 3.10 nebo novější. V rozbaleném důvěryhodném doplňku spusť `python -BS -m tools.package_citations --check`. Jediný příkaz přepočítá výsledky a porovná soubory po bajtech. Pokud chceš výsledky prohlédnout samostatně, spusť níže uvedené příkazy s novými cestami. Používají standardní knihovnu a pracují bez sítě a volání modelů.

~~~sh
python -IBS tools/audit_citations.py Veritas-0.3.0.zip --out fresh
python -BS -m tools.citation_review Veritas-0.3.0.zip --out fresh/review.html
~~~

První příkaz před čtením obsahu ověří přesný otisk ZIPu. Zkontroluje 32 souborů, přiřadí původním otázkám požadovaný kód a název z anotací a vyhledá je přímo v tabulce. Nepoužívá uložené skóre. Druhý příkaz vytvoří dvojjazyčný přehled. Porovnej **fresh/summary.json**, **fresh/cases.jsonl** a **fresh/wrong-evidence.jsonl** se soubory ve složce **results/** a **fresh/review.html** se souborem **review.html**. Očekávané otisky obsahuje **SHA256SUMS**. Souhrn rozlišuje jazyk i očekávané rozhodnutí. U jednotlivých případů zůstalo ID dotazu, očekávané a skutečné rozhodnutí i obě sady citací.

Pro porovnání každého výsledku s původním hodnotitelem rozbal vnořený ZIP do stejné složky a zachovej jeho hlavní adresář. Následující příkazy spusť jen v důvěryhodné kopii. Hodnotitel pracuje se zaznamenanými prvními odpověďmi.

~~~sh
cd Veritas-0.3.0
python -BS -m tools.reproduce_study --out runs/study
python -BS -m tools.reproduce_wording --out runs/wordings
python -BS -m tools.reproduce_tables --out runs/tables
python -BS -m tools.reproduce_territories --out runs/territories
cd ..
python -IBS tools/audit_citations.py Veritas-0.3.0.zip --check-evaluator Veritas-0.3.0/runs
~~~

Očekávaná zpráva je **All 13,408 individual verdicts matched the evaluator.** Chceš-li zopakovat i místní výpočet odpovědí, v čisté kopii přidej ke každému příkazu `tools.reproduce_…` volbu `--rerun`. Doplněk obsahuje řešení. Pro nové slepé měření předej obsluze čtečky jen jedno zadání ve formátu ZIP z **Veritas-0.3.0/reader-tasks/** a dohodnuté nastavení.
