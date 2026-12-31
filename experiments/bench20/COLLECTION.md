# 5,000 development assignments

[Česky](#vývojová-sada) · [Measured pilot](README.md) · [Source and licence](CREDIT.txt) · [Split protocol](SPLIT.md) · [Audit](collection-summary.json)

```sh
python -B -m veritas.studio catalog cite-0100 --out one
```

Read `one/reader/messages.json` first. The object in the second message contains the data
and the question. In Bílsko u Hořic, each of two population columns reads **59**.
Only R2 is admissible. A response citing R3 gets the number and unit right and still fails.
Check this in `one/operator/assignment.json` or look up municipality 548901 on
[page 55, table 3](https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0#page=55).
Veritas added the rule excluding R3.

Send only the two messages to the reader. Keep the operator directory away from it.
The key, simulated tool failures, subsequent clarification, municipal page references
and assignment name stay outside the conversation. Distribute `CREDIT.txt` with copies.
Invoice questions require an interactive simulator. The model learns the rows from
search results during the trial.

## What counts as one question

| Domain | Count | What differs |
| --- | ---: | --- |
| Reading | 1,000 | Codes, dates and fields, including municipalities with the same name |
| Evidence | 1,000 | Two or more source cells match in quantity and unit in every case |
| Gaps | 1,000 | 503 incompatible observations under a common lookup and 497 missing results |
| Calculation | 1,000 | Arithmetic, comparisons and 428 joins requiring evidence for the mapping |
| Tool use | 1,000 | 498 payments, 201 requests to clarify and 301 missing invoices |

The [pilot](PROTOCOL.md) contains the first six items per domain. It contributes 30
within the 5,000. The 90 saved attempts cover those 30 questions **only**. No translation,
alternate format, replay, generated variant or separate private assessment increases this count.
The interface can be translated. The reader protocol and task labels use English and preserve
Czech names. Use this set for reproducible development. Do not treat it as a hidden test.

* All 4,000 statistical questions draw from 5,792 different municipality codes across
  two official [ČSÚ editions](CREDIT.txt). Each code occurs in one assignment, including
  distractors, multiple years and mapping rows. There are 12,793 source locators, 446
  deliberately hidden cells and 209 questions with multiple permitted sets of evidence.
  For example, `gap-0940` hides the men's count in Slopné. The original source reports it.
  Distinct municipalities called Zvíkov have different populations in `gap-0148`.
  A conflict in this exercise means the requested single value cannot cover both rows.
* All 1,000 fictional ledgers have different vectors of result counts under 32 combinations
  of search filters for company, amount, currency, open status and an optional invoice ID.
  A change in literal IDs, currency names, amounts, row order or tool errors alone cannot
  qualify. 195 cases continue after clarification. 125 cases inject a tool error. Both
  counts overlap other categories. Currency comparison follows the simulator's exact
  hundredths convention, without any real-world banking operations.
* Thousands of questions share a small number of query families and use two source series.
  They are correlated. Five thousand independent trials or skills cannot be inferred.
  The historical pilot and all derived cases stay on the development side.
  The scoring rule and SQL/Decimal checks are implemented separately by the project.
  They do not establish independent human review.

## Reproduce the checks

From a full source checkout, Python 3.10+ and Node.js 18+ with web streams can run these
commands offline. Use an empty target directory for an optional rebuild.

```sh
python -B -m experiments.bench20.collection
node tests/studio_collection.cjs
python -B -m unittest tests.test_studio_collection
python -B -m experiments.bench20.collection --export rebuilt
```

The Python audit rebuilds the exact cases, checks each selected value or omission against
the credited extract, verifies all 286 population sums against published totals, checks
the independent keys and executes 32,000 subset searches. Twelve source rows read on the
rendered original pages have literal tests. For the PDF-to-CSV step see [the pilot](README.md).
JavaScript decodes each block, rederives every answer and runs the reference agent.
Compare `manifest` and `keys` with `content.development_sha256` and `content.key_list_sha256`
in [the audit](collection-summary.json). Compressed bytes can differ between zlib versions.
The logical identity covers the expanded blocks and attribution.

## Run one locally installed model

The first command below contacts an Ollama server on loopback. Substitute the exact model
name, model revision and observed server version. Only run it when you intend to use that
server. A model server can have its own forwarding settings, so check those separately.
Leave the revision out when it cannot be verified. Such a run has limited comparability.

```sh
python -B -m veritas.studio measure --catalog act-0890 --engine ollama --model MODEL --revision REVISION --runtime VERSION --out private-run
python -B -m veritas.studio verify-catalog act-0890 private-run
```

Both commands report exit 1 for a scored failure, 2 for invalid input and 3 for missing
evidence in the absence of a failure. The offline verification checks the journals, case
and tool conditions. It cannot authenticate the server or prove the origin of a recording.
Preserve the plan, first replies and failures. Preselect all IDs, controls and budgets before
running a series. Report any gaps and keep repeats distinct from first attempts.

In Python, `catalog.get("calc-0774")` gives an isolated copy. Iterate `catalog.assignments()`
in fixed order or specify a domain such as `"evidence"`. `catalog.case_name("reading", n)`
selects the canonical ID. Each prefix retains its first six two-digit pilot IDs (`read-01`
through `read-06`). The added IDs have four digits (`read-0007` through `read-1000`).
Use `model_cli.journal(item["task"], config, adapter, destination, **item["controls"])`
with the intended local adapter. Never hand a model the operator object or the audit.

## Vývojová sada

V pěti oblastech je po 1 000 úlohách. Prvních šest v každé oblasti patří k pilotu.
Jeho 90 záznamů pokrývá právě těchto 30 úloh. Zbývající úlohy mají ověřené klíče.
Překlady, varianty, opakování a změny formátů se do počtu nepřičítají.

Vyzkoušej první příkaz nahoře. V souboru `one/reader/messages.json` najdeš zadání.
Ve sloupcích pro muže i ženy je 59 osob. Pravidla úlohy dovolují doložit odpověď jen
řádkem R2. Výsledek porovnej s klíčem v `one/operator/assignment.json`. Modelu předej
pouze zprávy v adresáři `reader`. Při dalším šíření přilož [uvedení zdroje](CREDIT.txt).

U všech 4 000 statistických úloh jsou dohledatelné stránky a buňky v původních
tabulkách ČSÚ. Obec se stejným kódem je vždy jen v jedné úloze. Mezery, konflikty
a pravidla pro citace jsme vytvořili pro test. Fiktivní faktury mají 1 000 odlišných
kombinací počtů výsledků při vyhledávání. Všechny lze spustit v místním simulátoru.

Pro kontrolu použij výše uvedené příkazy Pythonu a Node.js. Oba výpočty musejí dát
stejný otisk celé řady řešení. Příkaz `measure --catalog` volá vybraný model se
stanovenými podmínkami. `verify-catalog` znovu ověří uložené doklady bez volání
modelu. První odpovědi, opakování a případy bez rozhodujících dokladů vykazuj zvlášť.
Úlohy sdílejí postupy i zdroje. Samotný počet nevypovídá o počtu nezávislých schopností.
