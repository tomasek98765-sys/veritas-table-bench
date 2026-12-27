# Qwen3 a SmolLM3 nad sadou Signal-48

[English and commands](README.md) · [Plán včetně parametrů](planned/PLAN.md) · [Starší studie modelů Window a GRU](../signal48/README.cs.md)

U samostatného běhu Qwen3 si můžeš [prohlédnout chybu u B06 a všech 20 původních odpovědí](corrections.cs.md). Liší se sada otázek i šablona chatu.

**Ani jedna konfigurace nevrátila požadovaný jednořádkový JSON.** Ve dnech 26. a 27. prosince 2026 podle UTC dostal každý místní model všech 48 otázek právě jednou. Všech 96 prvních odpovědí začínalo značkou `<think>` a pokračovalo na více řádcích. Každý model měl 48 neplatných výstupů a **0/48 přesných odpovědí**. Neprošel žádný z 24 českých ani 24 anglických výstupů. Původní texty jsme zachovali beze změn. Z doprovodného textu jsme žádnou odpověď nevybírali.

Měření ukázalo problém s formátem. Z těchto výstupů **nelze posoudit správnost čtení tabulek**. V každém běhu bylo 16 otázek s hodnotou, 16 rozporů, 16 chybějících údajů a 24 dvojic formulací. Nula zachycených nepodložených čísel ani nula výslovných odmítnutí tu nic nevypovídá o spolehlivosti modelu.

[Plán](planned/PLAN.md) byl součástí [verze 0.4.0](https://github.com/tomasek98765-sys/veritas-table-bench/tree/v0.4.0/experiments/gguf/planned). Oba modely dostaly totožný archiv zadání a každou otázku v novém kontextu na stejném procesoru se stejnou verzí programu. Veřejné jsou [výsledky a parametry](results/signal.json) a [otisky souborů, prostředí a časy](results/signal-receipt.json). Původní víceřádkové výstupy jsme uložili soukromě. K přesnému přepočtu původního běhu jsou potřeba tyto soubory. Podle návodu lze zopakovat postup s novými odpověďmi.

## Co lze porovnat

Stejných 48 veřejných otázek ze sady Signal-48 dostaly modely [Qwen3-1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) a [SmolLM3-3B Q4_K_M](https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/blob/main/SmolLM3-Q4_K_M.gguf). Vydavatelé uvádějí licenci Apache 2.0 a velikosti přibližně 1,83 a 1,92 GB. Soubory nejsou součástí balíčku. Obě konfigurace se liší velikostí, způsobem uložení vah i tréninkem. [Qwen3 uvádí češtinu](https://qwenlm.github.io/blog/qwen3/), mezi [šesti nativně podporovanými jazyky SmolLM3](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) čeština chybí. Výsledky rozděl podle jazyka a uváděj je jen pro tyto dvě konkrétní konfigurace.

## Postup

Všechny příkazy jsou v [jednom společném návodu](README.md). Spouštěj je po jednotlivých etapách. Použij důvěryhodnou kopii projektu, schválené místní soubory, stejný stroj a prověřené sestavení **llama-cpp-python 0.3.38** pro procesor. Zkontroluj podmínky použití, volnou paměť a místo pro oba soubory. Program nic nestahuje. Při chybě zastav příslušný běh.

1. Z kořene projektu spusť `python -BS -m experiments.gguf.prepare --out runs/gguf`. Výstup porovnej s [uloženými otisky](planned/pins.json). Zaznamenej je odděleně. Každému operátorovi předej pouze jeho složku a odpovídající otisk zadání. Řešení, předchozí odpovědi a vyhodnocení zůstávají u hodnotitele.
2. V části **Prepare before either call** nastav absolutní cesty k oběma souborům. Příkaz `--check` zkontroluje zadání bez vah. Následný `--inspect` ověří skutečné bajty vah, načte vždy jen jeden model a zkontroluje převod všech 48 zpráv na tokeny. Ověř, že se u obou shoduje otisk běhového prostředí. Mimo složky operátorů ulož rovněž verzi systému, procesor, verzi Pythonu, původ programu a externí knihovny.
3. Společný otisk prostředí dosaď za **MATCHED_RUNTIME_SHA256**. Spusť `--first` samostatně u obou modelů. První odpověď se počítá. Neprováděj opravy ani ladění. Teprve po uložení obou prvních pokusů pokračuj příkazem `--resume` ve stejných složkách. Zbývá 47 otázek pro každý model.
4. Při přerušení uchovej původní záznam. Pokud výsledek pokusu není jistý, neopakuj ho a vyhodnocení označ za neúplné. Jestliže máš doloženou první odpověď, lze ji uložit podle [postupu pro obnovu](../../docs/operator.cs.md). Změna nastavení vyžaduje vlastní plán.
5. Ze složek **private/collection/submission** přenes pouze **run.json** a **responses.jsonl** do **runs/returned/qwen** a **runs/returned/smol**. Samostatně zkontroluj oba záznamy **inspection.json** a **operator.json**. Nespouštěj žádný kód od přispěvatele. V části **Evaluate returned files** je přesný příkaz pro vyhodnocení včetně otisku plánu.

Každý vstup má vlastní kontext 4 096 tokenů. Oběma operátorům jsou předepsána dvě vlákna procesoru a nejvýše 256 výstupních tokenů. Výběr dalšího tokenu je deterministický. Značky ChatML oddělují jedinou původní zprávu od odpovědi bez přidaných systémových instrukcí. Toto nastavení se liší od některých výchozích šablon. Zachovej text výstupu včetně mezer, chyb i případného nedokončeného konce.

Počítej přesné odpovědi ze všech 48 pokusů, správné citace, řešení rozporů, rozpoznání chybějících údajů, nepodložená čísla, neplatné odpovědi, odmítnutí a změny u stejných otázek. Zveřejnění vyžaduje samostatnou kontrolu a souhlas.

**Nezávislý test vyžaduje nová neveřejná data.** Jiný správce připraví tabulky, formulace i oddělený klíč. Ověří překryv se všemi zveřejněnými sadami. Nově musí výslovně přidat `--disjoint-from experiments/signal48/frozen/suite`. Kontrola verze 0.3.0 vznikla před tímto pilotem. Tento konkrétní nástroj přijímá pouze veřejnou sadu Signal-48. Nový test vyžaduje předem uložený nový plán i odpovídající verzi programu.
