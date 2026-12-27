# Signal-48 s pevnou strukturou JSON

[English](README.md) · [Všech 48 otázek a obě první odpovědi](results/CASES.md) · [Předem uložený plán](planned/PLAN.md)

## Výsledky · 2026-12-27

**Oba modely vrátily správný tlak 99,32 kPa. Ani jeden nedoložil správný řádek.** [Česká otázka s09](../signal48/frozen/suite/questions.jsonl#L9) se ptá na měřidlo SVP-861 a výslovně vylučuje SVP-672. [V tabulce](../signal48/frozen/suite/documents/signal-pressure.csv) mají obě měřidla stejný tlak. [Qwen3 citoval vyloučené měřidlo](original/qwen/responses.jsonl#L25). [SmolLM3 nechal seznam citací prázdný](original/smol/responses.jsonl#L25). Kontrolou pouze podle čísla a jednotky by obě odpovědi prošly. [Správné řešení](../signal48/frozen/suite/gold.jsonl#L9) vyžaduje SVP-861.

Příklad jsme vybrali až po vyhodnocení. V tabulce jsou všechny první pokusy včetně neúspěšných.

| Měřítko | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | ---: | ---: |
| Zcela správně | 13/48 | 2/48 |
| Česky | 5/24 | 2/24 |
| Anglicky | 8/24 | 0/24 |
| Rozhodnutí i přesné citace | 13/32 | 2/32 |
| Číslo bez opory | 32/32 | 16/32 |
| Neplatné odpovědi | 0/48 | 24/48 |

Qwen3 našel správnou hodnotu a jednotku u všech 16 přímých dotazů, ve třech ale chybovala citace. Ani jedna konfigurace neuspěla u žádného ze 16 rozporů ani 16 chybějících záznamů. SmolLM3 ve 24 odpovědích uvedl `"status":"answer"` spolu s `"value":null`, z toho v 16 z těchto 32 případů. Menší počet čísel bez opory proto nedokládá lepší schopnost zdržet se odpovědi.

Úplná shoda vyžaduje správné rozhodnutí, přesnou sadu citací a podle typu otázky také hodnotu a jednotku. Neplatné odpovědi počítáme jako neúspěšné. U 32 otázek vyžadujících citace navíc kontrolujeme rozhodnutí a řádky bez ohledu na číselnou hodnotu. U 32 rozporů nebo chybějících záznamů sledujeme, kolikrát model přesto uvedl číslo v platné odpovědi. Obě skupiny zahrnují rozpory. Neplatný formát může číslo bez opory skrýt.

[Odpovědi Qwen3](original/qwen/responses.jsonl) · [Odpovědi SmolLM3](original/smol/responses.jsonl) · [Záznam sběru](original/collection.json) · [Podrobné výsledky](results/study.json)

## Co přesně jsme měřili

Ve [starším pokusu s volným výstupem](../gguf/README.cs.md) všechny odpovědi obou modelů porušily požadavek na jediný řádek JSON. Tentokrát stejná [gramatika](reply.gbnf) u obou modelů omezuje tvar odpovědi včetně názvů polí a povolených stavů. Identifikátor otázky, konkrétní stav, hodnotu, jednotku i citace volí model sám. Gramatika neobsahuje řešení ani jednotlivé hodnoty z tabulek.

Obě konfigurace dostaly [totožná zadání](../signal48/frozen/Signal-48.zip) po jedné otázce ve zcela novém kontextu, 24 česky a 24 anglicky. Každý první pokus jsme zaznamenali beze změny. Oba modely běžely postupně na stejném CPU s knihovnou llama-cpp-python 0.3.38, dvěma vlákny a stejným formátem ChatML. Zvolili jsme vždy nejpravděpodobnější povolený token, seed 1701, kontext 4 096 tokenů a nejvýše 256 tokenů pro odpověď. [Podrobné nastavení](planned/plan.json) uvádí i kontrolní součty vah a kódu.

Čtyři smyšlené tabulky jsou veřejné. Jeden dotaz se opakuje ve dvou zněních a dvou jazycích, takže pokusy nejsou nezávislé. Předchozí znalost dat nelze vyloučit. Modely mají různou velikost, kvantizaci, trénink i jazykovou podporu. Výsledky charakterizují dvě konkrétní konfigurace na tomto souboru otázek. Zobecnění na jiné modely nebo běžné používání vyžaduje další měření.

## Jak výsledky ověřit

V kořeni repozitáře spusť následující příkazy. Stačí Python 3.10 nebo novější. Ověření nevyžaduje váhy modelů, dodatečné balíčky ani síť.

~~~sh
python -BS -m experiments.constrained.verify
python -BS -m unittest -v experiments.constrained.test_plan experiments.constrained.test_results
~~~

[Plán na GitHubu](https://github.com/tomasek98765-sys/veritas-table-bench/commit/820df32f8afb2902f3fb4cd0bef237e74eec95b8) byl uložen před zaznamenaným začátkem generování. Ověření porovná zadání, záznamy odpovědí a výsledky. Test přepočítá počty i samostatně ze zpracovaných odpovědí a zkontroluje odkazy na původní řádky. Časy pocházejí od stejného provozovatele. Kontrolní součty dokládají shodu souborů, samy o sobě nedokazují původ ani čas jejich vzniku. Označení `0.3.0` patří k použitému formátu studie.

[Postup pro nové místní měření](README.md#reproduce-the-setup) · [Kontrolní součty zadání](planned/pins.json) · [Přehled chyb](results/cases.jsonl)
