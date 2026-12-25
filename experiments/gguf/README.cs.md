# Plán místní zkoušky Qwen3 a SmolLM3

[English and commands](README.md) · [Plán včetně parametrů](planned/PLAN.md) · [Dokončený test malých modelů](../signal48/README.cs.md)

**Počet vygenerovaných odpovědí Qwen3, SmolLM3 i GPT je zde nula.** Ve veřejných záznamech jsem ověřil názvy, velikosti a uvedené otisky souborů. Běžné spojení s Hugging Face selhalo před stažením manifestu. V prostředí chyběly potřebné váhy, program pro GGUF i přístup ke dvěma schváleným modelům. Žádné zadání neopustilo místní prostředí. Pět testů ověřuje předávání dat, včetně přerušení. Používají prázdný text s mezerami bez jakéhokoli bodování. Skutečné načtení obou modelů a jejich chování zbývá vyzkoušet.

## Co lze porovnat

Stejných 48 veřejných otázek ze sady Signal-48 má dostat [Qwen3-1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) a [SmolLM3-3B Q4_K_M](https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/blob/main/SmolLM3-Q4_K_M.gguf). Vydavatelé uvádějí licenci Apache 2.0 a velikosti přibližně 1,83 a 1,92 GB. Soubory nejsou součástí balíčku. Obě konfigurace se liší velikostí, způsobem uložení vah i tréninkem. [Qwen3 uvádí češtinu](https://qwenlm.github.io/blog/qwen3/), mezi [šesti nativně podporovanými jazyky SmolLM3](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) čeština chybí. Výsledky rozděl podle jazyka a uváděj je jen pro tyto dvě konkrétní konfigurace.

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
