# Explain one answer

[Česky](#jak-vysvětlit-jednu-odpověď) · [Browser review](#review-in-a-browser) · [Collect replies](submissions.md) · [Find changes](study-checks.md) · [Verify a plan](plans.md)

A failure in CI gives you a request ID. **study explain** joins that ID to the question, the relevant rows, the expected decision and each reader's reply. It checks and grades the original submission again. It never calls a model or writes a report directory.

## Try a real failure

Run these commands from the project root with Python 3.10 or newer. Use new output folders. The example uses two local rules and needs no external packages.

~~~sh
python -BS -m veritas study prepare --out runs/trace-task
python -BS -m veritas study example --packet runs/trace-task --method both --out runs/by-name
python -BS -m veritas study example --packet runs/trace-task --method id --out runs/by-id
python -BS -m veritas study explain --packet runs/trace-task --run runs/by-name --run runs/by-id --first new-unsupported
~~~

Look at **v002**. A12 selects Start, priced at 490 Kč. The requested name Plus selects B07, priced at 690 Kč. The first reader reported a conflict and cited both. The second cited only A12 and gave its actual price. Veritas flags the missing citation and an unsupported answer. This calculation compares the two rules on 500 public prompts.

Inspect the first reader's own failure with **--case c017** or use its full opaque ID.

~~~sh
python -BS -m veritas study explain --run runs/by-name --request q-cf0e6d4abc318e8e9a4fe3b2 --json
~~~

The record shows a real zero in B60. The question explicitly crossed out B60 and asked about B61, which is missing. The correct reply is **unknown**. A zero and a missing value are different decisions.

## Review in a browser

Use the three setup commands in [Try a real failure](#try-a-real-failure) above, then generate an offline page from the original submissions.

~~~sh
python -BS -m veritas study score --packet runs/trace-task --run runs/by-name --run runs/by-id --html --changes --junit --out runs/inspection
~~~

Open **runs/inspection/review.html**. Choose **New unsupported vs 1** and look at **v002**. The expected result and both replies appear above the two source rows. Use **Clear** and paste a full request ID from **junit.xml** or **changes.json** to open one request. Switch the interface between EN and CS without translating the recorded question. Expand **Scores by decision and language** to check the denominators.

The score cards always cover the full task. A filter changes the list of matching requests. With several readers, selecting a reader filters on that reader and leaves the others visible beside it. Relative filters compare each later reader with reader 1. A request that stopped receiving an unsupported number may still be wrong.

Add **--wordings** to step through other formulations of the same query. Each button opens the original verdict with its own cited rows. Choosing a wording outside the filtered list clears the filters. For a full example, add **--html** to the [six-wording CI exercise](study-checks.md#reproduce-a-failing-ci-check).

Keep this page with the evaluator. It contains reference answers, relevant table rows and parsed predictions. Unusable replies show only a failure reason. A preview without JavaScript shows the totals. Use a browser for the interactive view. If the page would exceed 64 MiB, run without **--html** and inspect cases with **study explain** instead.

## Find a case

Choose one selector. By default the command finds the first failure in the evaluator's suite order. For a specific CI failure copy a request ID from **changes.json** or **junit.xml**. For a group failure that ID identifies a member of the group. Add **--wordings** to see the rest.

| Selector | What appears first |
| --- | --- |
| `--case c017` | The unique case named c017 in the selected data |
| `--request q-…` | The exact request with the supplied full ID |
| `--first failed` | Any reader failed the exact test |
| `--first invalid` | Any attempt was unusable, including failed requests |
| `--first unsupported` | Any reader gave a numeric answer to a conflict or missing-data question |
| `--first cited-number` | A failed answer has a genuine number and unit together in at least one cited row |
| `--first regressed` | Reader 1 passed and a later reader failed |
| `--first new-unsupported` | A later reader gave an unsupported number where reader 1 did not |

Use the same suite, packet, order, **--disjoint-from** sets and required wording count as for **study score**. If you registered a plan, check it with **--plan** and **--plan-sha256**. The packet is optional when the trusted suite fully reconstructs it. Relative filters require at least two comparable submissions.

## Follow one case through six wordings

Recreate the public task and select the first request in the Czech introduction. The command puts that formulation first, followed by the five others in suite order. Both frozen classifiers' actual replies appear alongside each question.

~~~sh
python -BS -m tools.wording --out runs/trace-forms
python -BS -m veritas study explain --suite runs/trace-forms/suite --packet runs/trace-forms/packet --disjoint-from all --require-wordings 6 --run examples/study/wording/bayes --run examples/study/wording/tree --request q-8deba411817802fbe8958f97
~~~

For your own set, **--wordings** includes other questions with the same annotated ID and full label in the same suite, document and language. A singleton appears once. **--require-wordings N** additionally verifies coverage across the whole set. The text view uses English labels unless you select **--language cs**. It keeps the original question language and literal model decision codes.

## Interpret the record

**--json** prints one object with schema `veritas-explanation-v1`. The fields `by_id` and `by_label` identify matching source row IDs or `null` if absent. The `rows` array includes the matches and every real cited row for the displayed replies, in source order. `row_count` counts the full document. Each item of `forms` includes the request, prompt hash, case, question and replies in run order. A failed attempt has a null answer and a failure code. A valid abstention keeps the decision `abstain`.

Each reader's `run_sha256` covers its canonical run.json including the final newline. Use it and `responses_sha256` to identify the exact files. A receipt for a supplied plan appears under `plan`. Identity, exposure and settings still require review.

Exit **0** means an explanation was printed, including for an incorrect answer. Exit **2** means invalid inputs or no matching request. Unusable raw outputs are omitted. The evidence includes original data, expected answers and parsed predictions. Keep it private when working with restricted data. Never feed it to the reader being evaluated.

## Jak vysvětlit jednu odpověď

### Výsledky v prohlížeči

Spusť první tři příkazy z [úvodní ukázky](#try-a-real-failure) a pak [příkaz s volbou --html](#review-in-a-browser). V souboru **runs/inspection/review.html** vyber **CS → Nově nepodložené oproti 1**. V případu **v002** uvidíš vedle sebe správné řešení, obě odpovědi a pod nimi řádky A12 a B07. Pro konkrétní chybu zvol **Zrušit filtry** a vlož celé ID zadání z **junit.xml** nebo **changes.json**.

Souhrn nahoře vždy platí pro celou sadu. Volbou systému zúžíš seznam otázek a vedle sebe stále uvidíš odpovědi všech systémů. Přepínač **--wordings** při vytváření přehledu zapne tlačítka pro další znění téhož dotazu. Přechod mimo vyfiltrovaný seznam filtry zruší.

Stránka obsahuje řešení, související řádky a platné odpovědi. Neposílej ji měřenému systému. U nepoužitelných odpovědí se zobrazí důvod chyby. Pokud náhled ukazuje jen součty, otevři důvěryhodnou kopii v prohlížeči s povoleným JavaScriptem. Nad 64 MiB použij příkazovou řádku.

### Vysvětlení v terminálu

Příkaz **study explain** znovu ověří původní záznam a vypíše otázku, odpovídající řádky, očekávané řešení i chyby. Pro první pokus spusť tři příkazy z [úvodní ukázky](#try-a-real-failure), které vytvoří zadání a obě sady odpovědí. Pak vyber konkrétní otázku.

~~~sh
python -BS -m veritas study explain --run runs/by-name --case c017 --language cs
python -BS -m veritas study explain --run runs/by-name --run runs/by-id --case v002 --language cs
~~~

V **c017** systém správně opsal nulu z řádku B60. Otázka ho však výslovně ruší a požaduje chybějící B61. V **v002** kód označuje tarif Start a název tarif Plus. Správná odpověď musí ohlásit rozpor a citovat oba řádky.

Pro vlastní měření nahraď cesty za **--run** složkami se soubory **run.json** a **responses.jsonl**. Uveď stejnou sadu a pořadí systémů jako při hodnocení. Volba **--first cited-number** najde chybu, při které číslo i jednotka sedí v citovaném řádku. **--first regressed** vybere případ, který první systém zvládl a některý další pokazil. Přepínač **--wordings** ukáže další formulace stejného dotazu. Přepínač **--json** místo čitelného výpisu vrátí jediný záznam pro další zpracování.

Výpis obsahuje řešení a části zdrojové tabulky. Uchovávej ho u hodnotitele. Příkaz se na nic neptá externího modelu a neupravuje původní soubory.
