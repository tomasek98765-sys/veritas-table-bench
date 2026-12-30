# Which age changes when the citation stays put?

[Česky](#česky) · [Districts-576](../districts/README.md) · [Data credit](../districts/CREDIT.txt) · [Individual edits and raw replies](results/probes.jsonl) · [Per case](results/cases.jsonl) · [Summary](results/summary.json)

Window and GRU both answered **43.2 years, citing Cheb** when asked for Sokolov in 2024. The number was correct. The citation was explicitly forbidden. Did changing Sokolov's age or Cheb's change the answer?

This is a post-hoc replication of a [community suggestion by John6666](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/4). It uses the two **small task-specific neural readers** with the original weights. It changes no benchmark scores. None of the edited numbers are published statistics.

| Reader | Cited in the original | Cases | Value tracked requested | Value tracked excluded |
| --- | --- | ---: | ---: | ---: |
| Window | Requested | 23 | 23 | 0 |
| Window | Excluded | 25 | 15 | 10 |
| GRU | Requested | 36 | 36 | 0 |
| GRU | Excluded | 12 | 8 | 4 |

We selected **all** answerable Districts questions with an explicit exclusion and equal ages. Twelve pairs × both directions × two languages give 48 questions per reader. For each, the original question, instructions, ID and row order stayed fixed. We ran the original and five variants from scratch. Replacing just the target with **41.7**, just the excluded age with **44.5**, replacing both, swapping the two replacements and replacing the first unrelated age with **41.7** produced 480 altered replies plus 96 replays. Both artificial ages were absent from each starting table. The original request ID links variants to the question. Each variant has a separate prompt digest.

We assign a side only if **both** assignments of the two new ages track that side. Neither a preference for a fixed number nor a preference for the larger number satisfies this rule. All 96 assignments agreed with both the single-cell tests and the matching untied year. All citations stayed fixed. All unrelated-row controls matched their original replies byte for byte.

In the Czech Sokolov question (`d028`) both values tracked Sokolov. With the English wording (`d034`), Window tracked Cheb and GRU tracked Sokolov. These selected pairs are related observations. Neither a general language effect nor the internal origin of an unedited answer follows from this test. Never use the original answer key to grade an altered table.

## Does the earlier citation affect the next number?

In **another diagnostic**, we recorded the tokens leading to the age and the array of scores just before combining cells with the same spelling. Both were identical within every set of the six prompts. The saved readers score copy positions separately, then sum the weights of positions spelling the same value. Several cells can emit the same age.

We then held the table at 41.7 (requested) and 44.5 (excluded), forced only the requested citation token and let generation continue. Of the original cases that tracked the excluded value, **6/10 for Window** and **2/4 for GRU** switched to the requested value. This intervention alters the generated prefix. Its [96 records](results/prefix.jsonl) are diagnostic only. They never substitute for a first reply. The ordinary recount verifies the saved record and identities. Inference is needed to independently check equality of the internal arrays.

## Reproduce

From the repository root, the first command verifies the pinned inputs, raw replies, all edit hashes, classifications and totals. The second runs inference with Python and NumPy 2.3.5 (one thread) and compares all 576 replies with the recorded bytes. Both run offline. Use `--out NEW_FOLDER` for a separate, verified copy.

~~~sh
python -BS -m experiments.edits.study
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B -m experiments.edits.study --inference
~~~

To audit or repeat the separate prefix intervention, replace `experiments.edits.study` with `experiments.edits.prefix` in either command above. For this diagnostic `--out` takes a new JSONL file. The optional selector instrumentation is scoped to one process and never edits the saved model.

## Česky

Obě malé neuronové čtečky vrátily pro Sokolov správných **43,2 roku**, ale citovaly výslovně vyloučený Cheb. Na podnět [John6666](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/4) jsme dodatečně změnili jen vybrané hodnoty. **41,7 a 44,5 jsou vymyšlené údaje**. [Původní tabulky ČSÚ a licence](../districts/CREDIT.txt) i výsledky původní studie zůstaly beze změny.

Vzali jsme všech 48 zodpověditelných otázek s vyloučeným okresem a shodným věkem na čtečku. Jde o 12 dvojic, oba směry a dva jazyky. Při chybné citaci sledovalo číslo správný okres v **15 z 25** případů u Window a v **8 z 12** u GRU. Ve zbývajících 10 a 4 případech sledovalo vyloučený okres. Všech 23 správných citací u Window a 36 u GRU doprovázelo číslo sledující správný okres.

K přiřazení bylo nutné, aby číslo sledovalo stejný okres i po prohození obou umělých hodnot. Změny po jedné buňce i srovnání s rokem bez shody poskytly stejný výsledek. Změna prvního nesouvisejícího řádku nezměnila žádnou odpověď. Citace zůstaly stejné ve všech variantách. V češtině (`d028`) číslo u obou čteček sledovalo Sokolov. V angličtině (`d034`) u Window sledovalo Cheb a u GRU Sokolov.

**Další pokus** měnil průběh generování. Při pouhé záměně věku zůstala u všech otázek stejná část odpovědi před číslem i skóre před sloučením shodných zápisů. Když jsme při hodnotách 41,7 a 44,5 zadali správný identifikátor přímo při generování, číslo se přepnulo ze sledování vyloučeného okresu na požadovaný v **6 z 10** případů u Window a ve **2 ze 4** u GRU. Zásah je v [samostatném záznamu](results/prefix.jsonl). Pro jeho ověření nahraď v příkazech `experiments.edits.study` výrazem `experiments.edits.prefix`. Shodu vnitřních skóre lze ověřit spuštěním s `--inference`.

Jde o dodatečný rozbor konkrétních případů. Nedokazuje, odkud čtečka původní číslo získala. Výsledky nelze přenést na jiné modely nebo na češtinu a angličtinu obecně. První příkaz výše přepočítá záznamy bez závislostí, druhý zopakuje 96 původních odpovědí a 480 odpovědí na pozměněné tabulky a ověří každý bajt.
