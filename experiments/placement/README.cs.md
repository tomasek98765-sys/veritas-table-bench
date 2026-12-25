# Placement-768 · Stejné skóre, jiné chyby

[English](README.md) · [Porovnat první odpovědi](../../docs/demo/Beroun.html) · [Plán](DESIGN.md) · [Původní studie](../cells/README.cs.md) · [Zdroj dat](../cells/CREDIT.txt)

Window i GRU zvládly **717 ze 768** zadání. U **703** uspěly oba modely, u **14** jen Window, u **14** jen GRU a u **37** ani jeden. V ukázce zvol **CS** a **Porovnat 28 rozdílných výsledků**. Uvidíš obě odpovědi na stejnou otázku. Tlačítkem **Obě pořadí vět** zobrazíš, jak se odpověď změnila po přesunu pokynu.

## Vyzkoušej jednu dvojici

V obci Broumy označuje kód B011 počet žen v roce 2024, tedy 491. Popis v zadání ukazuje na B043, tedy 494 mužů v roce 2025. Správným výsledkem je rozpor doložený **oběma** buňkami.

> Use only the supplied table. What was the population on 1 January for “Broumy · 2025 · muži / men” (cell B011)?

Window uvedl B043 a B011. Po přesunutí první věty na konec citoval B043 dvakrát. V obou případech správně označil rozpor. GRU zvládl obě znění. Příklad je první podle [předem uloženého pravidla](DESIGN.md). V původních odpovědích [Window](original/window/responses.jsonl) a [GRU](original/gru/responses.jsonl) vyhledej `q-249aea5088d2cf0ada832264` a `q-ed3c924c53a392b98874ae14`.

## Výsledky po dvojicích

Každý řádek srovnává **48 rozporů**. Šipka ukazuje počet úspěchů s pokynem před otázkou a za ní. Ztráty a zisky popisují změny u jednotlivých otázek. Hlavním srovnáním byl anglický pokyn o použití tabulky. Ve třetím řádku zůstalo skóre GRU stejné, ačkoli se u dvou otázek výsledek obrátil.

| Jazyk a pokyn | Window | Ztráty / zisky | GRU | Ztráty / zisky |
| --- | ---: | ---: | ---: | ---: |
| EN · tabulka | 48 → 42 | −6 / +0 | 48 → 47 | −1 / +0 |
| CS · tabulka | 26 → 45 | −1 / +20 | 29 → 38 | −5 / +14 |
| EN · kód i popis | 48 → 48 | −0 / +0 | 47 → 47 | −1 / +1 |
| CS · kód i popis | 28 → 48 | −0 / +20 | 29 → 48 | −0 / +19 |

Oba modely vyřešily všech **384 dotazů na hodnotu** a **333 ze 384 rozporů**. Window při rozporu 42krát ohlásil neznámý údaj a devětkrát opakoval stejný kód. GRU udělal první chybu 39krát a druhou 12krát. Ve všech čtyřech zněních uspěl Window u **163 ze 192** původních otázek a GRU u **166**. Samostatné pravidlo pro porovnání kódu a popisu uspělo ve všech 768 případech.

Oba [malé místní modely](../signal48/MODELS.md) měly stejné váhy, postup i způsob generování jako ve studii Beroun. Plán jsme uložili po zjištění jejích výsledků a před vytvořením nových variant. Ke každé ze 192 známých přímých otázek jsme přidali dva různé pokyny, vždy před otázku a za ni. V každé dvojici se mění pořadí vět a odvozený identifikátor dotazu. Pořadí řádků a očekávaná odpověď zůstávají stejné. Mezi oběma pokyny se liší také délka a slovní zásoba. Jde o navazující test citlivosti na polohu věty u známých dat. Neprokazuje nezávislost nové sady a nelze z něj vyvozovat mechanismus chyby, obecně lepší formulaci ani pořadí komerčních modelů.

## Ověření a vlastní výsledky

Použij Python 3.10 nebo novější. V rozbaleném výzkumném ZIPu začni ve složce **developer**. Pro výstupy použij nové cesty.

~~~sh
python -BS -m experiments.placement.verify --out runs/placement
python -BS -m tools.review_run --task placement-768 --submission experiments/placement/original/window --out runs/placement-review --html --evidence
~~~

První příkaz obnoví plán a všechny dvojice zadání a ověří každý původní pokus. SHA-256 souboru [results.json](results.json) je `8fd68d6be1a1c3f46bc3007a7c0272cf14cead9f9efe5148bc73a7a56a83dde3`. Pro nové vygenerování odpovědí použij s NumPy 2.3.5 příkaz `python -B -m experiments.placement.verify --inference --out runs/placement-repeat`.

Druhý příkaz ověří příspěvek. U příkladu má upozornit na shodu s archivem a započítat devět neplatných odpovědí. Pro nové měření použij [dva vlastní soubory](../../docs/submissions.md). K [zadání pro model](frozen/window/Reader.zip) přilož [CREDIT.txt](../cells/CREDIT.txt). V úplném balíčku jsou pojmenované **Placement-768.zip** a **CREDIT-BEROUN.txt**. Modelu předej každou původní zprávu v samostatném kontextu, bez zdrojových poznámek, kontrolního programu a řešení. Uveď předchozí znalost dat a uchovej první odpověď i v případě chyby.
