# Anchor-72 I · Interrupted collection / Přerušený sběr

[First protocol](../PROTOCOL.md) · [Registered inputs](../requests.jsonl) · [Key](../reference.jsonl) · [Checkpoint](../series2/before.json) · [Coverage](coverage.json) · [All scheduled requests](attempts.jsonl) · [SHA-256](SHA256SUMS)

**661 of 720 first replies were recorded.** We withhold the planned comparison across five models. The session ended after [attempt 86 began](original/C/journal.jsonl#L171) for Qwen3-0.6B. Its 85 earlier replies remain intact. We stopped that configuration. Only clean sequences could continue. The checkpoint above binds the original journal prefixes before the separate second registration.

| Raw journal · Záznam | Replies · Odpovědi | Open · Přerušené | Unstarted · Nezahájené | A+B pairs · Dvojice | Singles · Jednotlivé |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Qwen2.5 0.5B Instruct](original/A/journal.jsonl) | 144 | 0 | 0 | 72 | 0 |
| [Qwen2.5 1.5B Instruct](original/B/journal.jsonl) | 144 | 0 | 0 | 72 | 0 |
| [Qwen3 0.6B](original/C/journal.jsonl) | 85 | 1 | 58 | 26 | 33 |
| [Qwen3 1.7B](original/D/journal.jsonl) | 144 | 0 | 0 | 72 | 0 |
| [SmolLM2 360M Instruct](original/E/journal.jsonl) | 144 | 0 | 0 | 72 | 0 |
| **Total · Celkem** | **661** | **1** | **58** | **314** | **33** |

A pair requires two recorded answers to the same question from the same model. Each single is one observed answer with no recorded counterpart. The [ledger](attempts.jsonl) identifies the registered position, the journal line and the individual strict verdict for each recorded answer. An unmatched start is `unresolved`. A request never started is `unstarted`. Each missing answer has a null grade and no fabricated output. [Series II](../series2/PROTOCOL.md) uses three new tables. No data are pooled or substituted.

**Zachovalo se 661 ze 720 plánovaných odpovědí.** Pro Qwen3-0.6B skončila relace po zahájení 86. pokusu. Zůstalo 85 odpovědí a záznam o nedokončeném pokusu. U této konfigurace jsme sběr zastavili. Úplný závěr za všech pět modelů proto neuvádíme. Pokračovat šlo jen s neporušenými záznamy ostatních konfigurací.

Dvojice znamená obě odpovědi stejného modelu na tutéž otázku. Jednotlivé odpovědi mají zaznamenanou jen jednu variantu. Každá dostupná odpověď má vlastní hodnocení. U přerušených a nezahájených pokusů hodnocení chybí. Pro [druhou sérii](../series2/PROTOCOL.md) jsme připravili tři nové tabulky. Obě série zůstávají oddělené.

From the source root / V kořenové složce zdrojového kódu

~~~sh
python -BS -m experiments.anchor.interrupted
~~~
