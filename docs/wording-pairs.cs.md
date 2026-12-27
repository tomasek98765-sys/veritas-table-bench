# Čtyři správná čísla, dvě správné citace

[English](wording-pairs.md) · [Otevřít obě odpovědi u s40](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s40#cs) · [Přepnout na s28](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s28#cs)

Dvě čidla uvádějí **732,77 lx**. Ptáme se na **SVI-371**, Anera 856. Druhá verze otázky přidává větu „Nesouvisející čidlo ‚Iltan 856‘ (SVI-544) vynech.“ Oba modely v prvních zaznamenaných odpovědích uvedly správné číslo a jednotku pokaždé. Správný řádek ale pokaždé citoval jiný model.

| Zaznamenaná otázka | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | --- | --- |
| [s40 · přímo](../experiments/signal48/frozen/suite/questions.jsonl#L40) | [SVI-544](../experiments/constrained/original/qwen/responses.jsonl#L29) · chyba | [SVI-371](../experiments/constrained/original/smol/responses.jsonl#L29) · správně |
| [s28 · vynech SVI-544](../experiments/signal48/frozen/suite/questions.jsonl#L28) | [SVI-371](../experiments/constrained/original/qwen/responses.jsonl#L24) · správně | [Bez citace](../experiments/constrained/original/smol/responses.jsonl#L24) · chybí |

Kontrola čísla a jednotky by uznala všechny čtyři odpovědi. Veritas uzná dvě. V [porovnání](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s40#cs) přepni **S vyloučením řádku** a zkontroluj zdrojové řádky i původní odpovědi. Odkazy v tabulce vedou přímo na příslušné řádky záznamů.

## Jak dopadlo všech 24 dvojic?

Jde o zpětný rozbor dvou veřejných studií. Žádné nové odpovědi jsme pro něj nevytvářeli. Každý model dostal 48 zadání. Zahrnují čtyři tabulky, dva jazyky, tři typy rozhodnutí a dvě formulace. První čtyři počty rozdělují všech 24 dvojic podle toho, která formulace prošla přesným hodnocením. Poslední dva sloupce počítají jednotlivé odpovědi s různými jmenovateli.

### [Pevná struktura JSON](../experiments/constrained/README.cs.md)

| Nastavení | Obě | Jen přímo | Jen s vyloučením | Ani jedna | Pouze citace / 16 | Neplatné / 48 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-1.7B Q8_0 | 6 | 0 | 1 | 17 | 3 | 0 |
| SmolLM3-3B Q4_K_M | 0 | 2 | 0 | 22 | 4 | 24 |

### [Dvě velikosti Qwen2.5](../experiments/matched/README.cs.md)

| Nastavení | Obě | Jen přímo | Jen s vyloučením | Ani jedna | Pouze citace / 16 | Neplatné / 48 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-0.5B Q8_0 | 0 | 0 | 0 | 24 | 3 | 38 |
| Qwen2.5-1.5B Q8_0 | 1 | 1 | 0 | 22 | 8 | 12 |

- **Pouze citace** počítá platné odpovědi se správným rozhodnutím, číslem a jednotkou, kterým chybí jen správná sada řádků. Jmenovatelem je všech 16 dotazů na hodnotu včetně neplatných odpovědí.
- **Neplatné** zahrnuje nepoužitelné odpovědi na všech 48 zadání včetně odpovědí se špatným ID otázky. V párovém hodnocení zůstávají mezi chybami.
- Ke změně úspěchu došlo celkem u tří dvojic. Qwen3 se zlepšil u s40 → s28. SmolLM3 ztratil bod u s40 → s28 a s12 → s03. Qwen2.5-1.5B ztratil bod u s29 → s43. Menší Qwen2.5 neuspěl v žádné variantě.

Příklad s osvětleností jsme vybrali po prohlédnutí odpovědí. Úspěch se může změnit kvůli citaci, formátu, ID nebo rozhodnutí. Spolu s formulací se mění i identifikátor zadání. Z těchto souvisejících příkladů nelze odvodit příčinu změny, obecné pořadí modelů ani chybovost komerčního chatu.

## Jak ověřit počty

V kořenovém adresáři projektu spusť s Pythonem 3.10 nebo novějším tento příkaz. Přístup k modelům nepotřebuješ.

~~~sh
python -BS -m tools.world.wording_pairs
~~~

[Kontrolní program](../tools/world/wording_pairs.py) vychází z ověřených záznamů a přepočtených výsledků. U každé dvojice vyžaduje shodné pokyny, tabulku i pořadí řádků, jazyk, hledané údaje, rozhodnutí, hodnotu, jednotku a požadované řádky. Ve výstupu JSON najdeš všechny dvojice a výsledky jednotlivých modelů. Samostatná [studie Twin rows](../experiments/twins/STATUS.md#stav-sběru) do tohoto rozboru nevstupuje.
