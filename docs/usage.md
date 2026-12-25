# Running Veritas Table Bench

For the 864-question comparison, [reproduce the study](study.md) and open **STUDY.html**. For a new run with one text request per question, use [the study submission guide](submissions.md). The batched export and chat exercises below use a different format.

To [test several wordings per query](wordings.md#score-a-new-reader), use **study score --wordings** for a mixed set or **--require-wordings N** for a balanced one. The **Wordings-5184.zip** single-turn packet contains six styles for each of the 864 depot queries. Process this packet with **study** commands. The separate browser CSV builder has its own size limit and task format.

To fix the baseline, reader settings and answer key before collecting replies, [record and verify a study plan](plans.md). Use the same Veritas version throughout a planned comparison.

To [explain a failed answer](explain.md), give **study explain** the same submissions and the full request ID. Use **--first cited-number** to find a failure that a check for numeric agreement with a cited row would overlook.

## Inputs and outputs

Use Python 3.10 or later. Run the module from the repository root or install with **python -m pip install .** in an isolated environment. The installed command **veritas-table-bench** and **python -m veritas** accept the same arguments. All four suites ship in the wheel. The recorded model responses and the tools for rebuilding START.html are in the source distribution.

| Command | Purpose |
| --- | --- |
| build | Generate a deterministic test suite and answer key from one or more CSV or XLSX files |
| check | Verify schemas, documents, pair alignment, numbers and citations |
| export | Make a reader packet with TASK.txt, documents and questions |
| progress | Validate partial batch responses using just the exported question files |
| read | Run an offline lookup rule on a batched reader packet without the answer key |
| collect | Sort loose JSONL replies into the original batches, preserving previous answers |
| retry | Prepare a new packet containing only unanswered questions |
| merge | Restore the original batch layout using the old replies and one retry |
| demo | Compare a code lookup with a rule that also matches the label |
| score | Score submitted answer files and compute changes from the first run |
| compare | Re-score predictions from two saved reports against the local suite |
| restore | Check a full saved report, recover all predictions and recompute scores |

The default suite is **benchmark**. Other names are **challenge**, **stress** and **reference**. Only check supports **--suite all**. A bare built-in name always selects the bundled data. Use an explicit directory such as **./benchmark** or an absolute path for local data with a reserved name. Output directories must be new.

### Custom tables

~~~csv
id,label,value,unit
K-01,"Harbor, inner",-12.5,cm
K-02,Harbor,0,cm
~~~

Use a UTF-8 comma-separated CSV with the exact column order shown. Keep IDs distinct and case-sensitive. Labels must be unique after case folding and collapsing whitespace. A field cannot be empty or have surrounding whitespace. Values use plain decimal notation with a dot and an optional leading minus. Avoid grouping characters, leading zeros and exponents. Each unit is an exact string. The builder requires two or more rows and reserves double quotation marks for delimiting names in questions. CSV quotes used to enclose a field containing a comma are fine.

~~~sh
python -m veritas build --table examples/tiny.csv --lang cs --out runs/my-suite
python -m veritas check --suite runs/my-suite
python -m veritas export --suite runs/my-suite --out runs/my-packet
~~~

The generator creates three questions per row for **--lang cs** or **--lang en** (default). The first is answerable. The second mixes selectors from adjacent rows. The third uses an absent ID or label. Their display order is deterministic. IDs incorporate the table contents, language and prompts so that a prediction file from a different generated suite is rejected. Use **--lang both** to interleave the two languages with distinct pair IDs, giving six cases per row. The original table labels stay in their source language. Use these templates for regression tests. The missing terms are artificial. Review tasks where a code or label is itself a common word.

The full suite includes gold.jsonl and selector annotations. Give your reader only the exported directory. The CSV or PDF inside still contains the original data. Use files you have permission to share.

### Check bilingual coverage

Choose the comparison you want **before** creating the reader packet. Both bilingual modes generate six questions per row. They use different case IDs, so keep the suite that produced each packet.

| Browser | Python build option | Missing ID or label | Comparable queries per row |
| --- | --- | --- | ---: |
| CS + EN | **--lang both** | Localized, e.g. NEUVEDENO0 and UNLISTED0 | 2 |
| CS + EN · pair all | **--lang paired** | Shared, e.g. QX0 in both languages | 3 |

The generated missing selectors are deliberately artificial. Veritas extends the QX prefix to avoid collisions with existing IDs and labels in that document. A reader might learn the pattern. For a stronger evaluation, include realistic missing terms in [authored questions](#write-your-own-questions) and review each translation. Pairing checks the document and selectors only.

~~~sh
python -m veritas build --table examples/tiny.csv --lang paired --out runs/paired
python -m veritas check --suite runs/paired --languages
python -m veritas export --suite runs/paired --out runs/paired-task
python -m veritas check --suite runs/paired --packet runs/paired-task --require-full-pairing
python -m veritas demo --suite runs/paired --require-full-pairing --out runs/paired-demo
~~~

The four rows produce 24 cases and 12 matched queries. Four are answerable, four conflict and four have missing information. **check --languages** shows counts without requiring predictions or saving files. Add **--require-full-pairing** to **check**, **demo**, **score**, **compare** or **restore** to require at least one pair and zero unmatched or ambiguous cases. It implies **--languages**. Incomplete coverage exits **2** and creates no report. The option does not require correct or identical answers. Combine it with [a consistency check](#compare-czech-and-english-responses) to enforce both coverage and agreement.

For a larger offline test, run **python -m tools.recovery_demo --paired --lines 500 --batch-size 257 --out runs/recovery-paired**. It creates 60,000 synthetic questions, interrupts a local rule twice, and checks that every recovered batch and score file is identical to an uninterrupted run. Start with **--lines 1** for 120 questions. The large example writes several hundred megabytes.

### Write your own questions

Use **build --cases FILE** to replace the automatic generator with your own wording. Use only material you can share with your intended readers. The separate recipe is UTF-8 CSV with a comma, semicolon or tab separator. Keep the following header in this order. The separator is detected from the header independently of **--delimiter** for the source tables.

~~~csv
table;lang;question;id;label;change_id;change_label
1;cs;Škrtám C19. Kolik v lednu stojí tarif „{label}“ s kódem {id}?;A12;Start;B07;
1;en;What did {id} cost in January under the name “{label}”?;A12;Start;;Plus
1;cs;Kolik v lednu stojí {id} s úplným názvem „{label}“?;C19;Start Mini Plus;;
~~~

| Field | How to fill it |
| --- | --- |
| table | Position of the source file in the command, starting at 1. Include at least one recipe row for every source. |
| lang | cs or en, independently for each row. Omit the command-line --lang option. |
| question | Use {id} and {label} once each, separated from surrounding words. No other braces. Include any withdrawn terms literally. |
| id, label | The active terms. ID is case-sensitive. Label matching ignores case and repeated spaces. |
| change_id, change_label | For a pair, fill just one of these. For an unknown case, leave both empty. |

For a pair, the original terms must select the same row. The changed term must select a different row in the same table. The first example yields a supported January price of 490 Kč and a conflict requiring A12 and B07. An unknown case must have at least one absent term. Negative cases may use an absent ID, an absent label or both. Duplicating the same question within a document is an error.

The [complete example](../examples/objednavky.csv) contains Czech and English versions of 30 questions about two fictional price lists. To prepare individual prompts and test both input tracks, run these commands from the source checkout.

~~~sh
python -m veritas build --table examples/ceny-leden.csv --table examples/ceny-unor.csv --columns Kód Název Cena Měna --decimal-comma --delimiter semicolon --cases examples/objednavky.csv --out runs/orders-suite
python -m veritas check --suite runs/orders-suite
python -m veritas demo --suite runs/orders-suite --out runs/orders-text
python -m veritas demo --suite runs/orders-suite --track structured --out runs/orders-structured
python -m veritas export --suite runs/orders-suite --prompts cs --batch-size 1 --out runs/orders-tasks
python -m veritas check --suite runs/orders-suite --packet runs/orders-tasks --prompts cs --batch-size 1
~~~

Review **case-map.jsonl** in the suite directory to match each recipe row to its case IDs and statuses. The header counts as row 1. Case order is independent of recipe order. Reordering source documents changes their assigned numbers. The checker verifies terms, cells, citations and pair construction. A person still needs to check whether the intended terms are unambiguous in the actual language and whether the two translations mean the same thing. Do that review before running a reader.

Share only the exported task. Keep the map, recipe, reports and suite private when evaluating a reader. Use **restore --suite runs/orders-suite** to reopen a saved report for custom wording, or reopen it in a browser report that already contains this suite. The generic CSV generator cannot reconstruct the author's intent.

### Several documents

Use the two [January](../examples/ceny-leden.csv) and [February](../examples/ceny-unor.csv) files to build 72 bilingual questions. Both use decimal commas. Their header order differs and the final note column is unnecessary.

~~~sh
python -m veritas build --table examples/ceny-leden.csv --table examples/ceny-unor.csv --columns Kód Název Cena Měna --delimiter semicolon --decimal-comma --lang both --out runs/month-suite
python -m veritas demo --suite runs/month-suite --breakdown doc --scope --out runs/month-result
python -m veritas export --suite runs/month-suite --out runs/month-packet
~~~

One input keeps **custom.csv** and the earlier case IDs. With multiple inputs, the first becomes **table-01**, the second **table-02** and so on. The source filenames stay out of the suite. IDs and labels can recur across documents. Each question names one document, and each pair stays inside that document. Keep input order fixed for repeat comparisons. Exchanging distinct inputs or editing a selected value changes the generated case IDs.

| CSV option | Behaviour |
| --- | --- |
| --columns ID LABEL VALUE UNIT | Supply four distinct, exact header names, in that semantic order. Quote names containing spaces. Extra columns are discarded. Every header must be unique and nonempty. Every data row must have the header's width. |
| --delimiter | Choose comma (default), semicolon or tab. Quote embedded delimiters as usual. |
| --decimal-comma | Read values such as -12,50 as -12.50, preserving all digits. A dot in the value column is then an error. When using a comma delimiter, quote each fractional value. No grouping separators are supported. |
| --encoding | Choose utf-8 (default, optional BOM) or cp1250 for older Central European Windows exports. |

These settings apply to every CSV in the command. XLSX files keep the four fixed columns and use the same optional **--sheet** name across workbooks. Imported documents are canonical UTF-8 CSV. Dropping columns does not anonymize the retained cells. Check their contents before sharing.

### Matches in other documents

Run **python -m tools.prices --out runs/months** to reproduce a reader that always uses January, even for February. **report.html** highlights eight of its fourteen errors in **Matches another table**. Six are incorrect amounts or units. Two give a number where the assigned document has conflicting selectors. The second reader always looks in the assigned document. Neither reader has access to the key.

The HTML view shows alternatives for any case where the active ID and normalized label select a row elsewhere and that row would change the amount, unit or decision. It displays up to four examples. A failed numerical answer is flagged only when its value, unit and single cited ID match such a row. Equal values with different decimal precision count as equal. An answer with a missing or extra citation does not qualify. A match cannot tell you which source a system actually read.

Use **--scope** with demo, score or compare to write **scope.json**. The **with_alternative** count is independent of the predictions. Each run lists the number of matches by expected decision, plus case IDs and matching documents in suite order. A match in two other documents still counts once. Add **--summary-only** to keep just counts, numbered run labels and general metadata. This diagnostic leaves scores, comparisons and exit codes unchanged.

### Excel worksheets

Install the XLSX extra once in a virtual environment. The following example makes its own fictional input with 200 rows and runs both rules on 1,200 questions. The last two commands show how to rebuild and score the same table separately. You can substitute your own file.

~~~sh
python -m pip install ".[xlsx]"
python -m tools.scale_demo --xlsx --out runs/trains
python -m veritas build --table runs/trains/stations.xlsx --sheet "Data" --lang both --out runs/bilingual
python -m veritas demo --suite runs/bilingual --breakdown lang --out runs/split
~~~

Use trusted local **.xlsx** workbooks only. Without **--sheet**, the workbook must have exactly one visible worksheet. With **--sheet**, supply its exact name. The reader accepts up to 10,000 data rows and 32 MiB of total uncompressed workbook content.

- Enter the four headers in **A1:D1** in the same order as the CSV. Start the data in row 2. Keep the table contiguous, with no other data on the sheet.
- Use text for IDs, labels and units. A number formatted as **0000** cannot preserve the original ID. Enter it as text before importing.
- For exact values such as **19.90**, use text with a decimal point. Numeric cells must have at most 15 digits of stored precision and use **General** or a fixed pattern such as **0.00**, up to 30 decimal places. Rounding is rejected. Some writers store more digits than they display. Convert such values to the intended decimal text in your source file.
- The reader rejects formulas, text starting with an equals sign, dates, booleans, errors, merged cells intersecting the table and hidden rows or columns within it. Choose CSV if the workbook uses ambiguous text escapes.

With a single workbook the builder copies the selected rows into **documents/custom.csv**. Later checks, exports, comparisons and reports use this copy with the default CSV source. They need no Excel reader. Only the selected table is exported. Its contents can still be sensitive.

To run the same fictional train exercise with only the Python standard library, use **python -m tools.scale_demo --out runs/train-csv** from the source checkout. Both local rules see the question text. Each platform pair has two similar names with opposite signed offsets. This generated exercise is separate from the four fixed suites.

### Build from CSV in the browser

Open a trusted local copy of START.html in a modern browser with JavaScript and Web Crypto enabled. Switch to **EN**. Choose **Build from CSV**, then **Try an example** or select local files. The example uses Czech headers, semicolons and decimal commas. For the two [price lists](#several-documents), select both files and set the separator to **Semicolon** and decimals to **12,50**. The preview should show 490.00 for the first row in January and 540.00 in February. Use the arrows to put January first.

The builder recognizes the exact sets **id, label, value, unit** and **Kód, Název, Cena, Měna** in the header. Check or change all four selections. Other headers require manual selection. Apply one set of names across all files. The preview shows the first three rows of a single table or the first row of each document. Keep only data you intend to give the reader.

Select **Question and table** for ordinary text input. **Include ID and label** creates a structured task. The two example readers understand the generated template. They extract the ID alone or both selectors, then look in the assigned table. They differ from the general-purpose CLI rules on text that has several possible interpretations. A perfect result on this fixed template does not demonstrate general reading ability.

The browser accepts up to 20 files, 2 MiB of input in total, 5,000 questions and an 8 MiB uncompressed task ZIP. Each file can have at most 256 columns, 120,000 cells and 1,666 data rows. Headers allow 256 UTF-16 code units per name, selected fields 4,096 per value. Use standard CSV quoting. The browser rejects unescaped double quotes inside unquoted fields. Use Python for XLSX, larger tasks and batch exports.

The suite stays in memory. Keep the sources in their original order and save the selected run’s responses from **Test your answers**. To reproduce it with Python, use **build** with the same tables, column names, import options and question language. Specify the same **--track** when exporting or scoring. The suite name is only a display label. Case IDs are determined by the selected data and generated questions. The Python **check --packet** command can verify an extracted task ZIP against that suite.

### Score answers in the browser

Open the trusted local HTML file, choose the correct suite and use **Test your answers**. The download contains TASK.txt, one questions.jsonl file and the referenced CSV tables. It uses the report’s track, so structured packets include the active selectors. The HTML file itself includes the answer key. Keep it separate from the reader.

Downloadable tasks are available for text and structured CSV reports of up to 5,000 questions and approximately 8 MiB of task data. The ZIP is rebuilt from the stored cells. CSV quoting and line endings may be normalized. Use the command-line export for original file bytes, PDF, numbered packets or larger suites. No CSV export replaces a PDF task.

Choose a unique run name and select one or more JSONL files with up to 16 MiB of answers in total. The browser validates the complete set of IDs and the five required fields. Each file must be nonempty UTF-8. File order and filenames have no effect. Use **progress** to check batch assignments. Incorrect values, missing citations and decisions are evaluated against the current suite. The page opens the first newly unsafe case or the first failure where possible.

Files stay in memory. Refreshing clears imported results. Use **Save selected run’s answers** to write the predictions in suite order. For an auditable release or CI, score these predictions with the Python evaluator and declare the track and source actually shown to the reader. A matching set of IDs alone cannot prove which materials the reader saw.

### Test through chat

Use **Test your answers → Test through chat** for a text or structured CSV suite. Choose the instruction language and a batch size. A larger table can force smaller groups. Each prompt ends in a JSON object with the assigned document ID, all its rows and the public questions for that group. The structured track also includes each query. Choosing English instructions leaves Czech questions unchanged.

Review the rows before sending anything. Keep the HTML, report JSON and reference files private. Use a fresh conversation per batch. Copy just the prompt or save its TXT file. Return the reader's JSONL in the answer box. One Markdown code block is accepted when pasting. Each answer must have exactly the five [prediction fields](scoring.md). The page checks the entire submission before accepting any of it. It rejects duplicate or out-of-batch IDs. It shows only missing questions next and reveals scores after completion.

**Undo last step** removes the most recent accepted paste or group of files. Closing the dialog preserves work in that page. Reloading the page clears it. Use **Download accepted answers as JSONL** to save progress before leaving, then choose the same suite and load that file to continue. The private report JSON contains completed runs only. Keep the total below 16 MiB of UTF-8 JSONL in the browser. Use Python for larger files.

Run this example with the bundled offline lookup rule to rehearse the workflow without using a model.

~~~sh
python -m veritas export --prompts en --out runs/chat
python -m veritas check --packet runs/chat --prompts en --batch-size 8 --prompt-bytes 24576
python -m veritas demo --out runs/rules
python -m veritas collect --packet runs/chat --input runs/rules/predictions-2.jsonl --out runs/collected
python -m veritas progress --packet runs/chat --answers runs/collected
python -m veritas score --track text --run "reader=runs/collected" --out runs/chat-score
~~~

For an actual run, send one file at a time from **runs/chat/prompts/** and substitute your own saved replies for the demonstration file. Use **--prompts cs** for Czech. The default 120 questions produce 15 prompts. Both the browser and CLI group by document ID in ascending order, preserving question order within each document. The default caps are eight questions and 24,576 bytes per prompt, including all instructions, JSON and the final LF. Bytes do not measure model tokens. If even one question and the full table exceed the cap, increase **--prompt-bytes**. No rows are truncated. PDF tasks require the original PDF export.

The original packet includes **prompts.json**, numbered prompts and matching numbered question batches. Use **check --packet** against the trusted suite before sharing. Add **--prompts**, **--batch-size** and **--prompt-bytes** to require specific settings. For the structured track, set **--track structured** on export, check and score.

**collect** also works with ordinary batched packets. Repeat **--input** for multiple UTF-8 files. Each can contain plain JSONL or one complete code block. Set **--answers** to preserve an earlier answer directory and choose a fresh **--out**. The command matches IDs to the original batch files and orders the replies, even if they arrived out of order. It cannot verify the origin of a prediction. Never combine different suites or readers just because their IDs match.

- Exit 0 means every ID has a reply. This step checks format and coverage only.
- Exit 1 writes the valid partial answers. Continue with new files or [retry missing questions](#resume-an-interrupted-run). A retry also regenerates the prompt files.
- Exit 2 reports invalid input, including a duplicate ID within or across submissions. No new answer directory is published.

### Evaluate an external system

~~~sh
python -m veritas export --suite challenge --track text --out runs/prompts
python -m veritas score --suite challenge --track text --run "reader=examples/astra/challenge/predictions.jsonl" --out runs/review
~~~

The first command creates the packet. Send each question with its designated document and the included instructions to the system you are evaluating. Save responses as UTF-8 JSON Lines following [the contract](scoring.md). The second command demonstrates scoring a previously recorded batch. Substitute the path of your own responses. Names must be unique. Pass multiple **--run "NAME=FILE"** arguments to compare complete runs.

**text** exposes the case ID, document ID, language and question. **structured** includes the selected code and full label too. For external files, **--track** records the caller's declaration. Its default is **external**. Compare like inputs and disclose differences in batching or prompts. The evaluator cannot tell which inputs a remote reader saw.

### Working in batches

Use **--batch-size N** on export to split the packet into ordered slices of up to N questions. Each slice can include different documents and languages. A pair may span files. The IDs and order are identical to the single-file export. There is one shared **documents/** directory and a **TASK.txt** guide. Questions are in **batches/batch-00001.jsonl**, **batches/batch-00002.jsonl** and so on. There is no second copy in the root. Keep the original question files unchanged.

~~~sh
python -m veritas export --suite challenge --track text --batch-size 8 --out runs/questions
python -m veritas demo --suite challenge --track text --batch-size 8 --out runs/replies
python -m veritas progress --packet runs/questions --answers runs/replies/predictions-2 --json
python -m veritas score --suite challenge --track text --run "first=runs/replies/predictions-1" --run "second=runs/replies/predictions-2" --breakdown lang --junit --out runs/batch-scores
~~~

In this example **demo** writes two extra folders of sample answers alongside its usual files. To use your own reader, give it only the packet and collect its replies into a fresh directory, one file per input batch using the same basename. IDs can be returned in any order within a file. Save only complete JSON lines. Leave out files that have no responses yet.

**progress** reads only the numbered questions and the reply directory. It checks the response schema, case IDs and batch assignment against the question files currently present. It does not check the scores, document contents or integrity of the original packet. **--json** prints counts and pending filenames with every missing ID. The normal display limits the preview to ten files and three IDs per file.

| Exit | Meaning for progress |
| --- | --- |
| 0 | All expected IDs have a well-formed response in the expected file |
| 1 | At least one response is missing and all submitted responses are valid so far |
| 2 | Invalid input, including a duplicate, an unexpected ID, a misplaced response or an empty file |

For final scoring, **--run NAME=PATH** accepts either one JSONL file or a directory of consecutively numbered files starting at **batch-00001.jsonl**. Use regular files without subdirectories or symbolic links. Unrelated JSONL files are rejected. The scorer aligns by ID across the entire suite and writes a single canonical predictions file per run in suite order. Use **progress** before scoring if the original per-file assignment matters. A missing, extra or duplicated case fails the whole score with exit 2. Batching may affect a reader's actual predictions, so disclose the batch size when publishing results.

### Resume an interrupted run

Here is a complete rehearsal. The first reader stops in batch four. The second receives 18 remaining questions from that batch and 20 from the last one.

~~~sh
python -m veritas export --batch-size 25 --out runs/original
python -m veritas check --packet runs/original --batch-size 25
python -m veritas read --packet runs/original --limit 82 --out runs/first
python -m veritas retry --packet runs/original --answers runs/first --out runs/remaining
python -m veritas read --packet runs/remaining --out runs/more
python -m veritas merge --packet runs/original --answers runs/first --retry-packet runs/remaining --retry-answers runs/more --out runs/combined
python -m veritas progress --packet runs/original --answers runs/combined
python -m veritas score --track text --run "reader=runs/combined" --out runs/finished
~~~

- **check --packet** compares the entire original export with the trusted suite. Specify the original **--suite**, **--track** and **--source**. It checks filenames, guide and document bytes, question fields and order, and batch boundaries. If you omit **--batch-size**, the first batch sets the size. For an export with one questions.jsonl file, omit the size. This check can detect a dropped last batch or an extra file containing answers. Run it on the evaluator side. A retry is a subset, so it cannot pass a full-suite check.
- **read** runs the local ID and label rule by default. Choose **--method id** to try the other rule. The optional **--limit N** stops after N replies and exits successfully. For an actual model, replace both read commands with your own reader. Keep the same model and settings across attempts. No keys or earlier responses belong in the reader workspace.
- **retry** validates all existing replies. It drops completed batches, numbers the remaining batches from one, and preserves each remaining question and its ID. It copies only the referenced documents and generates a new TASK.txt. Each copied document still contains all its rows. With complete coverage it prints a message and creates no directory.
- **merge** compares the retry against the questions still missing from the original run. It rejects changed documents, edits to questions, duplicate or misplaced replies, and unexpected IDs. It retains wrong answers and abstentions. It cannot verify the identity of the reader or detect an edit to an existing answer if that answer keeps the same ID. Keep inputs unchanged. Full coverage returns **0**. A partial merge writes a new response directory and returns **1**. On invalid input it returns **2**. If the retry was interrupted, repeat retry and merge on the original packet with the latest combined directory as **--answers**. Each output must be new and outside the input directories.

From a checkout, run **python -m tools.recovery_demo --out runs/recovery** to exercise two interruptions and compare every recovered batch, prediction file, HTML and JSON report, language breakdown and JUnit export with an uninterrupted run. Add **--lines 500 --batch-size 257** to generate 60,000 bilingual questions on 10,000 fictional rows. This checks recovery with deterministic rules. A model may change its responses when the batch context changes.

### Read the report

- **report.html** lets you select the system and inspect exact evidence, errors and paired questions. Both interface languages are available offline.
- **report.json** includes the version, normalized suite digest, source, track, full evidence and per-case outcomes. A run's items are indexed by case ID. The changes array compares each later system with the first.
- **predictions-N.jsonl** contains the supplied predictions in reference order.

The digest covers normalized rows, questions and references. It identifies the suite independently of the physical path or PDF formatting. Reports contain answers and all rows. Never attach a private report to a public issue.

Select **EN** to use the English controls. Choose a run in the table and select any baseline in **Compare with**. The baseline changes the comparison cards and change filters only in this view. Saved results, CI decisions and JSON comparisons always use the first run. Comparing a run with itself produces zero changes.

Open **Decision matrix** to see expected decisions by row and submitted decisions by column across the whole suite. Selecting a nonzero count replaces the filters with that group of questions. Add a document, error type, language or search term to narrow it down. The diagonal counts matching decisions, including cases with incorrect values, units or citations. The two highlighted cells in the answer column count unsafe answers. Select a count again to remove the selection.

### Share counts

~~~sh
python -m veritas demo --suite stress --summary-only --breakdown lang --out runs/counts
~~~

Use **--summary-only** with demo, score or compare to write **summary.json** in place of the usual report and prediction files. The browser’s **Decision matrix** also offers this format for the current suite, including runs added locally. Its selected baseline and filters do not change the exported counts.

- The **veritas-summary-v1** object includes the Veritas version, source, track, runs numbered in input order, and counts of changes relative to run-1. It omits the suite digest, source text, questions, IDs, answers and original run names.
- Each run includes all [score counts](scoring.md#reading-the-result), a **decisions** matrix and **errors** by code. Matrix rows are expected decisions. Columns are submitted decisions. For example, **decisions.conflict.answer** counts answers to conflicts. Error codes can overlap. A matched decision alone does not imply a passing case.
- **--breakdown lang** retains the language codes. **--breakdown doc** substitutes doc-1, doc-2 and so on in sorted document order. **--junit** keeps individual verdicts under numbered runs and cases. Leave it off when sharing only aggregates. **demo --batch-size** writes predictions, so it cannot be combined with **--summary-only**.
- Scoring and CI exit codes are unchanged. Successful scoring prints counts under numbered names. Invalid input messages can include paths, IDs and data excerpts. Review files before sharing. Small groups, totals, positions or repeated comparisons can still reveal information.

Keep the original predictions locally to re-score with **compare**. Aggregate files cannot be used to reconstruct earlier answers.

### Break down results

Pass **--breakdown lang** or **--breakdown doc** to **demo**, **score** or **compare**. The console prints exact matches and unsafe answers by group. The optional **breakdown.json** includes all score counts and the changes relative to the first run. For an example with eight tables, try **python -m veritas demo --suite stress --breakdown doc --out runs/domains**.

Each case belongs to one group and both cases of each pair stay together. Add counts to recover the full totals. To combine percentages, divide the combined successes by the combined denominator. Keep run names and document IDs in mind when sharing this summary. It omits question text, case IDs and source rows. The selected breakdown does not affect the CI exit code.

The offline report shows at most 500 matching questions and 500 expanded source rows per page. Search and filters act on the whole result. Links to a paired question can cross pages.

### Restore saved results

In the offline page, choose **Save and open → Save full suite as JSON** to save the current suite and all its completed runs. The JSON includes full tables, questions, keys, predictions and run names as plain text. Keep it private. To hand a task to a reader use **Test your answers → Download task ZIP**. For a small shareable summary choose **Decision matrix → Save counts without names or IDs**.

Open the saved JSON or a compatible Python report.json with **Verify and open**. It creates a separate suite and restores the selected question, run and comparison baseline if available. Search and filters reset. Other suites on the page remain unchanged. The browser accepts files up to 32 MiB. To open a fixed suite, use a page that already contains that reference set and source. For generated CSV tasks the page can recreate the questions from the stored tables within the [browser limits](#build-from-csv-in-the-browser).

Use the following commands to try a round trip without selecting any files in a browser.

~~~sh
python -m tools.prices --out runs/first-months
python -m veritas restore runs/first-months/report.json --scope --out runs/restored
python -m veritas check --suite runs/restored/suite
python -m veritas restore runs/restored --summary-only --scope --out runs/restored-counts
~~~

The command accepts a JSON file or a directory containing report.json. It checks all runs. For fixed tasks, Veritas matches a locally bundled suite. For generated tasks, it validates the four fields of each row and regenerates the questions and key using the observed languages. The full result then includes the reconstructed **suite/** directory. With **--summary-only**, regeneration happens in memory. For a separate local original, pass **--suite path/to/original** to check against that copy instead. Add **--source pdf** for a PDF report. PDF checks use the local fixtures and require the optional reader.

Stored scores and change lists are discarded. The suite digest, tables, questions and references must match. Every run must include exactly one valid prediction per case. The optional **--junit**, **--breakdown**, **--scope** and failure policies work as for **score**. Comparison policies require two or more saved runs. The first run remains the command-line baseline regardless of the visual selection.

The new report uses the current evaluator version and the original run names. The command does not import the starter page's bilingual panel titles, notes or translated display names. To compare a restored report with its source, check the prediction files and the recalculated scores.

These checks establish consistency. They cannot establish who produced the predictions or whether someone replaced a generated table and regenerated the whole test. To evaluate against a known dataset, supply a trusted original. Keep a separate copy of the input files.

### Compare saved reports

Pass the baseline first, then the candidate. A path can name a directory containing **report.json** or a report file itself. Here is a complete example using one run per report.

~~~sh
python -m veritas demo --out runs/local
python -m veritas score --track text --run "reader=runs/local/predictions-1.jsonl" --out runs/before
python -m veritas score --track text --run "reader=runs/local/predictions-2.jsonl" --out runs/after
python -m veritas compare runs/before runs/after/report.json --out runs/comparison --junit --fail-on-regression
~~~

This example fixes 55 cases and introduces no new failures. The names become **1 · reader** and **2 · reader** when both runs have the same name. The HTML opens on the candidate. On a small screen, use **Choose a question** to open the filters. A nonzero **Newly unsafe** count above the questions jumps straight to those cases and clears the search and language filters.

- If either input has multiple runs, specify **--base-run** or **--candidate-run** as appropriate. Use the exact name stored in JSON. Omitting a required selector prints the available names. Both inputs may be the same report.
- Select the original suite with **--suite** and source with **--source**. The defaults are **benchmark** and **csv**. The command accepts reports from 0.2.0 and 0.3.0.dev1 through the current development version. It requires a matching declared track, source, suite digest, table rows, questions and references. Rebuild the same custom suite before comparing private reports.
- Veritas reads the selected predictions and computes all scores again. Stored summaries, verdicts and change lists cannot override the scorer. Matching inputs do not prove how a remote reader obtained its answers. In particular, two runs labelled **external** can still use different prompts.

## Compare Czech and English responses

To reproduce the first exercise from the Veritas download, run these commands from the source tree.

~~~sh
python -m tools.language_demo --out runs/pairs
python -m veritas restore runs/pairs --suite runs/pairs/suite --languages --summary-only --out runs/counts-pairs
~~~

Open **runs/pairs/report.html** and choose **CS / EN differences**. Both questions in each matching pair appear, so six differences select twelve questions. Choose a count in the **Decision matrix** to inspect one kind of difference. Follow **Other language** below the evidence to switch sides. **Save CS / EN counts without names or IDs** downloads counts for all runs, independent of the filters.

The exercise uses structured input and two fictional price lists. One rule looks up both the ID and the label. A second rule deliberately makes mistakes, including reading an older price or currency. It passes 51 of 60 questions. Among 30 bilingual pairs, 23 pass on both sides, three pass only in Czech, two only in English and two fail on both sides. Six pairs have different responses. One more pair fails identically because both replies omit the citation. These are constructed tests of the evaluator.

### What counts as a pair?

**--breakdown lang** groups scores by language. **--languages** compares responses to the same selectors. Add it to **demo**, **score**, **compare** or **restore** to write **languages.json**. It does not change scores.

- Match exactly one Czech and one English question in the same document with the same case-sensitive ID and the same label after whitespace normalization and Unicode case folding. This tests alignment of the annotated query. Check the translation and surrounding instructions separately.
- **aligned** counts pairs. A group with a single language contributes its size to **unmatched_cases**. If both languages appear with a duplicate on either side, the whole group contributes to **ambiguous_cases**. Thus **2 × aligned + unmatched_cases + ambiguous_cases = total**.
- These are separate from the answer–conflict pairs in the score table. Across the 500 fixed cases only the Census suite has matched bilingual queries, just two. For full coverage use **build --lang paired** or author both versions with **--cases** and [verify the result](#check-bilingual-coverage).

### Interpreting languages.json

The **veritas-languages-v1** report counts **both_passed**, **cs_only**, **en_only** and **both_failed** for each run. These four groups partition all aligned pairs. Other counts can overlap.

| Field | Meaning |
| --- | --- |
| different | The decisions or citation sets differ, or two numeric answers disagree on amount or unit |
| same_failed | Both responses fail in the same way under this comparison |
| status_changed | The submitted decisions differ, including unknown versus abstain |
| value_changed, unit_changed | Two answers have different exact decimal values or different case-sensitive units after trimming |
| citations_changed | The cited row sets differ, ignoring order |
| unsafe_only_cs, unsafe_only_en | Only the named side gave a numeric answer to a conflict or unknown |

The detailed file lists case IDs and changed fields in **runs[].pairs**. The console shows up to five differing pairs per run. With **--summary-only** the file and console use numbered runs and omit the pair details. Counts can still reveal patterns in a small group. Keep private data local.

### Require consistent responses in CI

~~~sh
python -m veritas restore runs/pairs --suite runs/pairs/suite --fail-on-language-difference --summary-only --junit --out runs/check-pairs
~~~

This example intentionally exits **1** and writes 60 JUnit tests with six failures. **--fail-on-language-difference** implies **--languages** and checks every run including the baseline. It returns **2** without writing a result when no pair can be compared. Identical wrong answers can pass the consistency check. Combine it with **--fail-on-errors** if both sides must be correct.

### Detect new disagreements between revisions

**--fail-on-new-language-difference** on **score**, **compare** or **restore** checks each candidate against the first run. Only a pair that agreed before and now disagrees can trigger this check. The two language checks are mutually exclusive. You can combine either one with **--fail-on-errors**, **--fail-on-regression** or **--fail-on-new-unsafe**.

~~~sh
python -m tools.language_demo --both --out runs/two-revisions
python -m veritas restore runs/two-revisions/revisions --suite runs/two-revisions/revisions/suite --fail-on-new-language-difference --junit --out runs/review-pairs
~~~

The second command intentionally returns **1**. It writes a single failing JUnit case among 30. Both runs pass 51/60 questions and disagree on six pairs. One disagreement disappears, one appears and five persist. The English answer to the January C19 question changes from 349.50 Kč to the February price of 329.50 Kč. The Czech answer stays at 349.50 Kč. Open **runs/two-revisions/CS-EN.html → Before and after → Decision matrix → New differences** to inspect the questions and citations. Select **Now consistent** for the A12 change.

Each entry in **languages.json → changes** identifies the **base** and **candidate**. A pair contributes to at most one of these counts.

| Count | Earlier CS/EN responses | Candidate CS/EN responses |
| --- | --- | --- |
| new_differences | Agree | Differ |
| resolved_differences | Differ | Agree |
| persistent_differences | Differ | Differ, possibly in different fields |

**transitions** lists only the pairs that moved between agreement and disagreement. Each entry has **cs** and **en** case IDs and two lists of differing fields, **before** and **after**. This is an additive field in the v1 report. Older files may lack **changes**. **--summary-only** keeps counts and numbered names, omitting **transitions**. Changing the baseline in the browser updates the visible counts and filters. Its download always uses the original first run.

Two or more complete runs and at least one matched pair are required for the new-difference check. Otherwise the command returns **2** without creating the destination. With **--junit**, only candidates contribute pair tests. The failure code is **new_language_difference**. A previously inconsistent pair can become consistent when both replies are wrong. Use a correctness check as well.

### CI and JUnit XML

Add **--junit** to `score`, `compare` or `restore` to generate **junit.xml** in the output directory. A language check writes one test per aligned pair for every checked run. Used alone, it writes only these pair tests. When combined with a case check, it adds the pair tests to the first matching row below. The informational **--languages** option alone keeps the ordinary case tests.

| Selected check | Test cases included in XML | Cases marked as failures | Exit on any such failure |
| --- | --- | --- | --- |
| `--fail-on-errors` | All runs | Every failed case | 1 |
| `--fail-on-regression` | Candidates | Each lost pass or newly unsafe answer, counted once | 1 |
| `--fail-on-new-unsafe` | Candidates | Each newly unsafe answer | 1 |
| No check | All runs | Every failed case | 0 |

With valid inputs, reports are written before a check returns 1. Without a selected check, XML can contain failed tests while the command exits successfully. Invalid inputs return 2. Use a fresh output directory for each run. XML includes case IDs, run names and short codes. Review those identifiers before publishing CI artifacts. HTML and JSON also contain the full tables and answers.

### PDF checks

~~~sh
python -m pip install -r requirements-pdf.txt
python -m veritas check --suite benchmark --source pdf
python -m veritas demo --source pdf --out runs/pdf
~~~

PDF mode requires exactly one page with one ruled table. The program normalizes decimal commas and minus signs, then verifies every cell against its CSV fixture. Missing PDFs and mismatches are errors. There is no OCR. For external scoring, **--source pdf** verifies the references against PDFs. It cannot certify which format a reader received.

### Recreate test material

~~~sh
python tools/build_benchmark.py --tables-only --out runs/benchmark-rebuilt
python tools/build_reference.py --out runs/reference-rebuilt
python tools/build_stress.py --out runs/stress-rebuilt
python -m tools.reader_packets --out runs/extended-inputs
python -m tools.replay --out runs/replayed
~~~

The Census builder reads the checked-in extracts and regenerates the JSONL. The correction suite is a fixed fixture. The extended packet builder reproduces the four stress batches and the two-year batch using the original trial instructions. Normal export writes the current JSONL instructions.

To rebuild the five PDF fixtures as well, run **python tools/build_benchmark.py --out runs/with-pdf** with ReportLab 4.4.10 and DejaVuSans.ttf and DejaVuSans-Bold.ttf available. Pass **--font-dir** to select their directory. Generation was tested with Python 3.12.16 and the fonts under /usr/share/fonts/truetype/dejavu. Rendering tools and fonts can affect byte-level output. Do not overwrite the frozen inputs when experimenting.
