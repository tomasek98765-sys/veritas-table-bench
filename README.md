# Veritas Table Bench

[Česky](README.cs.md) · [Usage](docs/usage.md) · [Scoring](docs/scoring.md) · [Verify results](docs/audit.md) · [CI](docs/study-checks.md) · [Contributing](CONTRIBUTING.md)

**Does the cited row actually support the answer?** Veritas checks numeric answers, conflicting instructions and row citations. Explore 500 Czech and English development questions, reproduce a separate 864-question evaluation or bring your own CSV. The browser and Python scorer work offline.

Public download · 0.3.0.dev10 · **[Download Veritas · ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0.dev10/Veritas-0.3.0.dev10.zip)** · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0.dev10/SHA256SUMS) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v0.3.0.dev10/veritas_table_bench-0.3.0.dev10-py3-none-any.whl) · [MIT license](LICENSE)

This guide covers **0.3.0.dev17**. **Open Veritas.html** in the extracted ZIP to explore all seven panels offline. The standalone HTML download for this version has the same content. The public dev10 ZIP includes the starter and first bilingual exercise. The study requires dev13 or later.

| To do this | Use this file in the current source ZIP |
| --- | --- |
| Try everything without installing anything | **Veritas.html** in a browser with JavaScript enabled |
| Compare six wordings of one request | **Veritas.html** → **At least one unsupported number** |
| Check the two classifiers, including row evidence | **STUDY.html** |
| Explore the original 500 tasks or build your own CSV test | **START.html** |
| See how two revisions can score equally and fail differently | **CS-EN.html** |
| Give the same tasks to a new reader | **reader-tasks/**, or expand **How to read the results and download tasks** in Veritas.html |

The HTML files include the answers. Share only a reader packet with the system under test. To create the portable edition from source, run **python -BS -m tools.portable --out runs/portable** with Python 3.10 or later.

## Two classifiers, one set of questions

The decision tree copied **152.60 CZK** from the exact row the user had just cancelled. Its number, unit and citation all matched the table. The replacement request named a missing depot. The correct response was **unknown**.

We trained two local classifiers on the 500 development questions, froze the weights and drew 864 new synthetic questions. **48** numeric answers from BernoulliNB and **50** from the tree matched a cited row while answering a request with missing data. Choose the first count in **STUDY.html** to see why each failed.

![BernoulliNB passed 574 of 864 questions and DecisionTreeClassifier passed 524. The tree handled more missing terms.](docs/depots-en.svg)

Reproduce both readers, raw replies and scores offline with Python 3.10+ from the project root.

~~~sh
python -BS -m tools.reproduce_study --rerun --out runs/study
~~~

The new questions were held out from both fits and are now public. The same project designed the questions and the classifiers. The [study and evidence](docs/study.md) explain the limits, per-case changes and exact citation scores. [Test your reader](docs/submissions.md) with the same prompts, including failed attempts. No external model service is required.

## What changes when the wording changes?

The same two classifiers each answered **792 of 864** direct questions correctly. On the same tables we then compared six ways to ask each question, including a correction, a cancellation and a note about another shift. BernoulliNB got all six right on **6** queries. The tree got all six right on **0**.

![The decision tree produced fewer unsupported replies but affected more distinct queries than BernoulliNB.](docs/wordings-en.svg)

Open **Veritas.html** and select **At least one unsupported number** to compare the replies and cited rows. The [public follow-up](docs/wordings.md) includes the original questions. Keep the two sets of scores separate. These results describe local classifiers and provide no estimate of language model performance.

~~~sh
python -BS -m tools.reproduce_wording --rerun --out runs/wordings
~~~

## Verify one result from the source rows

Run the [standalone checker](docs/audit.md) from the extracted ZIP or checkout. It uses the Python standard library and the original data files. It checks both studies before printing the twelve source rows and all replies for case 0035.

~~~sh
python -IBS tools/audit_study.py --case 0035
~~~

To track changes in a reader, [compare the same requests in CI](docs/study-checks.md). Even with fewer unsupported replies overall, the tree introduced an unsupported number on 77 prompts and affected 70 previously unaffected queries. Downloadable task packets contain no answer keys. The reviewer CSVs expose the intended selectors and must stay with the evaluator.

## Set up a comparison before the first reply

[Try the offline study plan](docs/plans.md) with two lookup rules. Save the plan fingerprint separately before running them. It covers the prompts, hidden references, reader order, settings and evaluator version. The rules score 162 and 213 out of 500, yet the second loses **50** previous passes. The guide shows how to inspect these changes and repeat the process with a new evaluation set.

## A price can be genuine and still be wrong

Consider the question **“What does A12 Plus cost?”**

| Row | Plan | Monthly fee |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Both numbers appear in the table. The code selects Start, while the name selects Plus. A passing response reports a conflict and cites **both A12 and B07**. Change one word to “Start” and the answer becomes 490 Kč, supported by A12 alone. Veritas checks both halves of each pair.

![Case v002 in the offline report. The ID-only reader returns 490 Kč and omits B07, the row for Plus.](docs/report.png)

The earlier Astra run in **START.html** is a public, non-blind illustration. The [evaluation notes](docs/results.md) document its provenance and limitations. It uses a different protocol from the two classifiers.

## Does the answer change with the language?

Open **CS-EN.html** from the Veritas ZIP and select **CS / EN differences**. Six of 30 paired queries differ by design. Try **Unit differs** and follow **Other language** to compare the two replies. Then select **Same mistake** to find a missing citation in both languages.

Next, open **Before and after → Decision matrix**. Both runs pass 51 of 60 questions and both disagree across languages on six pairs. **New differences** reveals a February price on a January question for C19. The earlier mistake for A12 disappeared. Checking only the scores would miss the change.

![Two revisions with six differences each. One disagreement is new, one is gone and five remain.](docs/languages.png)

This exercise uses two local rules with deliberate errors and stays separate from the 500 benchmark questions. [Rebuild it, check your own runs or add the bilingual check to CI](docs/usage.md#compare-czech-and-english-responses).

## Try it in a minute

Run these commands from the project root. They work without installing packages, creating accounts or calling a model.

~~~sh
python -m veritas check --suite all
python -m veritas demo --suite challenge --out runs/first
~~~

Open **runs/first/report.html** and inspect **c017**. The question cancels B60 and asks for B61, which is absent. A lookup can copy the genuine value 0.000 m from B60 and still be wrong. The controls start in Czech for Czech and Slovak browsers, and in English for other browser languages. Switching languages preserves the original questions.

The bundled **START.html** lets you explore all four suites and the saved reader responses. Download it and open it locally with JavaScript enabled for filtering. A static summary is included. Each run writes to a new directory to preserve earlier results.

## Turn a CSV into a test in your browser

Open the downloaded **START.html**, select **EN → Build from CSV → Try an example** and choose **Create suite**. The three-row example gives 18 bilingual questions. A template reader using only the ID gets 10 of 18 right, including six prices and four absent IDs. The reader using both selectors gets all 18. These rules parse the fixed wording and illustrate scoring before you try an assistant.

For your own data, select one or more files, set the format and choose four columns. Review the rows and document order, select the language and create the suite. Only selected columns enter the task. Everything runs locally. Use **Save and open** before reloading. See [browser limits and Python compatibility](docs/usage.md#build-from-csv-in-the-browser).

For a like-for-like comparison, select **CS + EN · pair all**. The sample produces nine comparable queries, including three about absent IDs or labels. The original **CS + EN** option localizes missing terms, so only six of the nine queries can be matched.

~~~sh
python -m veritas build --table examples/tiny.csv --lang paired --out runs/paired
python -m veritas check --suite runs/paired --require-full-pairing
~~~

The four-row CSV gives 12 matched queries. [Check coverage before testing](docs/usage.md#check-bilingual-coverage) to catch missing or duplicated counterparts.

## Test your own assistant

For a reproducible study, [use one prompt per file](docs/submissions.md#use-one-prompt-per-file). A 20-question example shows how to pause after seven replies, list pending requests and finish once. It preserves the first output even when a reader returns malformed text.

**Without installing Python**, open START.html, switch to EN and choose **Test your answers**. Download the task ZIP for the selected suite. Give only that packet to your reader. Select the returned JSONL files together, name the run and choose **Score answers**. To try the workflow using a known result, save the selected run’s answers and import them under a new name. The page processes files locally and forgets added runs on reload. Keep the original JSONL files.

### Test through chat

In the English interface, open **Test your answers → Test through chat**. Start with the short corrections suite. Review the full table, then copy only the prompt into a fresh chat. The HTML and saved reports contain solutions. Only send data you may share. Veritas makes no model calls.

Paste the JSONL reply and choose **Accept answers**. The next prompt omits accepted IDs, even if the reply was partial. Undo the last submission if needed. Save accepted answers as JSONL before reloading the page. Return to the same suite to resume. Score the run after the final batch.

For matching text files use **python -m veritas export --prompts en --out runs/chat**. See [prompt sizes, verification and collecting replies](docs/usage.md#test-through-chat).

### Save your work and reopen it

Use **Save and open → Save full suite as JSON**. Keep this readable file private. It contains every completed run in the current suite, the source tables, questions and answer key. Choose **Verify and open** to resume at the selected case with the previous baseline and candidate. You can also open a Python report.json. The page checks the evidence and recomputes scores first.

To restore a browser download from the command line, run **python -m veritas restore saved.json --out runs/restored** with the actual filename. See [restore saved results](docs/usage.md#restore-saved-results) for limits and how to check a local original.

### From the command line

1. Produce a clean packet. Only the packet goes to the reader. It contains the selected tables, task instructions and questions without pair IDs or expected answers.
2. Collect one JSON object per line. See [the prediction contract](docs/scoring.md) for all four decisions and grading rules.
3. Score the output. The second command below works as written using the included example predictions. Substitute your own file for a new run.

~~~sh
python -m veritas export --suite benchmark --track text --out runs/input
python -m veritas score --suite benchmark --track text --run "reader=examples/astra/predictions.jsonl" --out runs/scored
~~~

Each evaluation writes a portable HTML view, a machine-readable report.json and one predictions file per run. Reports contain full tables and answer keys. Keep private data out of public reports and issues.

### Collect answers in batches

Try the following workflow with 120 questions. It uses two local rules to simulate returned files, so it works offline.

~~~sh
python -m veritas export --batch-size 25 --out runs/packet
python -m veritas demo --batch-size 25 --out runs/local
python -m veritas progress --packet runs/packet --answers runs/local/predictions-1
python -m veritas score --track text --run "reader=runs/local/predictions-1" --out runs/verified
~~~

Both the packet and the answer directory contain five numbered batches. A complete submission can still be wrong. The first rule returns all 120 responses and passes 65 cases. **progress** checks the format and shows missing cases without reading an answer key. **score** grades the complete set. See [returning partial runs](docs/usage.md#working-in-batches) for details.

## Resume a run

If a reader stops at 82 of 120 replies, **retry** prepares just the 38 missing questions. **merge** checks their original wording and source files, then restores the original batch order. Try [the complete example](docs/usage.md#resume-an-interrupted-run) with the offline **read** command or your own assistant. Use **check --packet** to verify the original export against the local suite before sharing it.

## Share counts without copying source rows

Use **Decision matrix → Save counts without names or IDs** to download summary JSON for all runs in the selected suite. To avoid writing full reports in the first place, add **--summary-only** to demo, score or compare. It preserves exit codes and omits the HTML, raw predictions, source tables and original identifiers. See [what is included](docs/usage.md#share-counts).

## Compare two revisions in CI

~~~sh
python -m veritas demo --suite benchmark --out runs/rules
python -m veritas score --track text --run "old=runs/rules/predictions-1.jsonl" --run "new=runs/rules/predictions-2.jsonl" --fail-on-regression --out runs/diff
~~~

The first run is the baseline. Every later run is compared against it by case ID. The command exits with **1** for any previously passing case that now fails or any new unsupported answer, even when total accuracy improves. The report retains the affected IDs. Select the candidate run in the HTML report and choose **Regressed** or **Fixed** to inspect them.

To test a new abstention policy, replace **--fail-on-regression** with **--fail-on-new-unsafe**. New abstentions still count as failed cases. The command exits with **1** only if a candidate gives an answer on a conflict or unknown case where the baseline gave none. Use **--fail-on-errors** for a zero-failure requirement. Input and usage errors exit with **2**.

For a bilingual suite, **--fail-on-new-language-difference** checks whether a previously consistent Czech/English pair now disagrees. Combine it with a correctness check. Two identical wrong answers are still consistent. Try the [equal-score regression example](docs/usage.md#detect-new-disagreements-between-revisions).

## Compare saved reports

Can a better score hide new unsupported answers? The two local rules below illustrate the tradeoff. This example compares two runs in the same report. You can also point to two different result directories and omit the selectors for single-run reports.

~~~sh
python -m veritas demo --suite stress --out runs/policies
python -m veritas compare runs/policies runs/policies --suite stress --base-run "ID i název" --candidate-run "Pouze ID" --fail-on-new-unsafe --junit --out runs/review
~~~

The second command **intentionally exits with 1**. Open **runs/review/report.html** and switch to EN. The ID-only rule gets 72 of 320 correct, up from 52. Select **Newly unsafe 90**. Of these 90 cases, 63 already failed under the first rule. A check for lost passes alone would miss them. Both rules run offline.

The command re-scores the original predictions against the chosen local suite. It refuses incompatible inputs. Use **runs/review/junit.xml** for CI and [the comparison guide](docs/usage.md#compare-saved-reports) for compatibility and exit codes.

## Test a CSV or an Excel worksheet

Start with [the four-row example](examples/tiny.csv). The builder creates one answer, one conflicting question and one missing-selector case for each row.

~~~sh
python -m veritas build --table examples/tiny.csv --lang en --out runs/custom
python -m veritas demo --suite runs/custom --out runs/custom-report
~~~

The default header is **id,label,value,unit**. For a trusted Excel workbook, install the optional reader and substitute your file and visible sheet name below. Keep IDs as text to preserve leading zeros. Store exact decimals as text with a dot.

~~~sh
python -m pip install ".[xlsx]"
python -m veritas build --table prices.xlsx --sheet "Data" --lang both --out runs/prices
python -m veritas demo --suite runs/prices --breakdown lang --out runs/prices-report
~~~

**--lang both** generates six questions per row across Czech and English. Open **report.html** to inspect the answers and **breakdown.json** to compare languages. Select **--breakdown doc** for counts by document. See the [input limits and report guide](docs/usage.md#excel-worksheets).

### Catch a price from a different month

Start Mini costs 349.50 Kč in January and 329.50 Kč in February. Both tables use the same code C19. Try **python -m tools.prices --out runs/months** and open **runs/months/report.html**. Switch to EN and select **Matches another table 8**. Each of these eight failed answers would be supported by a different table, including the citation. The rule that always looks in January gets 58/72 correct. The rule that uses the assigned month gets 72/72. Both are local demonstrations on fictional data.

Repeat **--table** to build a multi-document suite. Map exact CSV header names with **--columns**, choose a delimiter and enable decimal commas where needed. Use **--scope** with demo, score or compare to write a separate diagnostic. See the [two-file example and matching rules](docs/usage.md#several-documents). Include both exercises in one report with **python -m tools.replay --with-prices --with-trains --out runs/all-examples**.

### Write your own questions

Use **build --cases** to write realistic questions, including corrections and distractions. For each pair, provide one sentence with **{id}** and **{label}**, the active terms and one replacement. Veritas generates both questions, derives evidence from the table and checks the pair. You can also specify a case with missing terms. See the [recipe and commands](docs/usage.md#write-your-own-questions).

Try **python -m tools.replay --with-orders --out runs/orders** and open the resulting START.html. In **Order corrections**, the two-field rule removes all 26 unsafe answers but loses six passes. It scores 38/60 on plain text and 60/60 when given the active terms. The [wording](examples/objednavky.csv) is public and the two rules are deterministic. This separate exercise has no model results.

### Try a larger example

Run **python -m tools.scale_demo --out runs/trains** to generate 1,200 questions about fictional departures. Open **runs/trains/report.html** and search for **S01-01-1**. The second platform uses a similar name and the opposite sign. Try the same exercise through Excel with **python -m tools.scale_demo --xlsx --out runs/trains-xlsx** after installing the extra. This exercise runs two local rules and stays separate from the 500 recorded cases. To view all five panels together, run **python -m tools.replay --with-trains --out runs/showcase** and open **runs/showcase/START.html**.

## What's included

| Suite | Cases | Pairs | Focus |
| --- | ---: | ---: | --- |
| [benchmark](benchmark) | 120 | 50 | Five synthetic tables with CSV and matching one-page PDFs |
| [challenge](challenge) | 20 | 8 | Withdrawn IDs, longer names and distracting comparisons |
| [stress](stress) | 320 | 128 | Eight fictional domains, signed decimals, mixed units and similar labels |
| [reference](reference) | 40 | 16 | Two U.S. Census Bureau extracts with the same state codes across years |
| **Total** | **500** | **202** | **270 Czech and 230 English questions** |

The text track supplies a question and an assigned document. The structured track also provides the intended selectors. Run them separately. The [evaluation notes](docs/results.md) explain how the recorded model outputs were collected, what was checked, and why these small, related examples cannot predict real-world accuracy.

## Install or develop

The source checkout works as shown above. To install the CLI with all four datasets into a virtual environment, run the following from the root.

~~~sh
python -m pip install .
veritas-table-bench check --suite all
~~~

For optional PDF checks, install the reader in requirements-pdf.txt and run **python -m veritas check --source pdf**. The bundled adapter handles the five ruled PDF fixtures. See [usage](docs/usage.md) for details. Use **python -m unittest discover** for tests and **python -m tools.replay --out runs/replay** to rebuild the combined report from the saved responses.

[Change log](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Source notices](NOTICE.md)
