# Veritas Table Bench • multilingual workspace

Veritas 1.9.0 lets you practice, build questions from a CSV and check answers in 14 languages. The browser and Python use the same request and workspace formats. The original studies retain their languages and recorded answers. The new translations await independent language review. The replay uses original English and Czech prompts and shows explanations in your interface language.

In **Practice**, choose **Which rows prove the answer?** and select **Compare two**. Choose **Exclude B** to see how two identical prices can receive different verdicts. In **Check task** try **Conflicting prices** to see when scoring must stop. These 22 English and Czech exercises have a separate contract. To test custom rules, see **developer/docs/evidence.md** in the full kit.

## Compare up to five models

1. Open **Veritas-Languages.html** and choose **Test AI**. Pick the number of models. Start with **3 questions** for one lookup, one conflict and one missing selector. Choose **6 questions** for two of each. **Full table** gives three questions per row. With two rows the full test already has six.
2. Choose a question language. Check the preview and share only rows you are allowed to send. Open a fresh chat for each question and each model. Keep the same settings, instructions and tools wherever possible. Record any differences separately.
3. Paste each first response unchanged, including extra text or bad JSON. Select the reason if no reply arrived. Confirm each question. **Save private test** stores your inputs and confirmed replies in **Veritas-test.json**. Keep it private. Use **Resume or open a test** to check it and continue. Unsaved replies disappear when you close the tab.
4. Choose **Explore results** and select a bar. Check the expected answer and the cited rows for that model. A tick marks required evidence. Letters A through E show which models cited a row. A cross (×) marks a row that cannot justify that model’s answer. When the ID and name point to different rows, report a conflict and cite both. A highlighted extra row cannot support the answer, even when the value and unit match. The full prompt and original response are available under each question.
5. You can add another model or combine completed tests, up to five in total. Changed prompt bytes, including a different table, wording, row order or language, block a merge. Use **All metrics** for counts across the full test.
6. **Download HTML report** covers the whole test even with a filter active. It omits your table, model names, question text and replies by default. Languages, verdicts and error types remain visible. Select **Summary only** to keep the charts, counts, method and recommendations and drop individual questions. This turns private details off for both HTML and printing. Review the report before sharing. Enable **Include private details** to keep names, rows and first replies. **Print or save PDF** uses the print dialog. Preserve the separate test JSON if you need to recheck scores.

### Compare prompts A/B

In **Test AI** choose **Compare prompts A/B**. Use one model with fixed settings. Leave A empty for the original prompt, then edit B. The optional marker `{qid}` copies the visible question ID. Each extra instruction allows 800 printable characters including line breaks. Avoid spaces at the edges. Check the two previews. Each pair uses the same question, table, order and scoring key.

Start each side in a fresh conversation. Keep the unedited first reply, including a Markdown fence or extra lines. The scorer expects a single JSON line. Select gains, losses and newly unsupported numbers. A number can disappear from the count when B becomes invalid. Check these transitions even if neither side passed. Hints about question and row IDs only describe visible text. They never repair an answer.

Choose **Save failures as a new test** for one side. The private file retains the table, instruction, target questions and paired controls. It omits past replies, model names and the scoring key. Reopen it like a saved test. The totals include controls to preserve linked lookups and conflicts, and all four variants in a stability test. The filtered set is unsuitable for estimating general performance, so it has no history panel.

Choose **Same number, different places** to open **Places-72**. Three configurations answered 72 Czech and English questions for each instruction, using selected U.S. Census Bureau estimates for 2025. **Show a conflict with equal values** jumps to a question where a number alone cannot settle which row to cite. Change the model or the question language to inspect the same case. Download one selection or open a fresh test with no prior replies.

Under **Did the instruction help?**, select a model, table and question language to inspect 12 recorded pairs from Anchor-72 II. Check the 360-pair total separately. **Try with your own model** opens the same inputs with no replies.

### Check what changed

Open the recorded **Anchor-72 II** comparison and expand **Results by group**. The second instruction adds six correct replies overall. It gains eight in Czech and loses two in English. See which tasks improved, how often a number lacked evidence and whether an invalid reply hid the same number. Only the original strict score determines a pass. Review wrong question IDs without changing the saved answer.

Choose **Compare several A/B tests** for your own completed trials. Use the same private reader name for each configuration across languages and tables. Select one file for every combination at once. Keep the table rows in the same order, use disjoint tables and repeat the same A/B change. Check the list against your plan. Omitting every file for one reader cannot be detected from the other files. The app numbers readers and tables in order of first appearance. The exported summary omits names, prompts and replies. Check even counts before sharing.

You can also compare one completed test or several matched trials from this folder. Use a new output directory for each command.

~~~sh
python -IBS Veritas-Languages.pyz review Veritas-test.json --out ../one-review
python -IBS Veritas-Languages.pyz review ferries-en.json ferries-cs.json --out ../both-reviews
~~~

Open **review.md** for the explanation or **review.json** for the aggregate counts. Fewer than 20 distinct questions trigger a small-sample warning. Translations and changes in row order repeat the same question. The range after omitting a table or linked questions indicates how much the result depends on them. A recommendation to confirm a gain still calls for an independent test.

### Optional automatic collection on this computer

Use Python 3.10+ and a trusted installed model. Open **Run locally with Ollama or LM Studio** before filling in any reply and save **test.json**. Alternatively issue a new blank test from the extracted language folder. Use a new folder for each output.

~~~sh
python -IBS Veritas-Languages.pyz trial --demo --language en --out ../plan
python -IBS Veritas-Languages.pyz run-local ../plan/test.json --engine ollama --model MODEL --out ../run
python -IBS Veritas-Languages.pyz verify-local ../plan/test.json ../run
python -IBS Veritas-Languages.pyz diagnose ../run/result/test.json --out ../checked
~~~

Replace **MODEL** with the installed name. For LM Studio use `--engine lm-studio` and the local model ID. The client needs the native model list in addition to the local chat API. Use `--port` to change the loopback port (11434 or 1234). Only `run-local` connects to a service. The service receives the table. Disable cloud models, forwarding, tools and LM Link. Check the server’s own logging. Veritas cannot guarantee what the server does. It never needs a key and does not download models. Keep any required authentication enabled and use manual capture instead.

Commands copied from the guide include `--requests-sha256`. Keep it in the command. If you have downloaded more than one test, check which file is named **test.json**. A different set of prompts stops the command before it contacts the server.

Use `--check-only` in place of `--out ../run` to check that the server lists the model and see the planned call count. No prompt is sent. Generation and schema support remain untested.

The runner sends one user message per call. It requests temperature 0, seed 1701 and up to 512 tokens. It alternates A/B then B/A across questions. The optional `--json-schema` requests the five-field shape on every call. Record this choice. Multiline output still fails. Use `--limit 2` to pause and replace that flag with `--resume` to continue with identical settings. Recorded failures stay in the journal. An attempt with a start and no end blocks continuation. Keep that run as incomplete.

Open **../run/result/test.json** in the guide. Keep the original test, the run directory and an independent copy of the receipt SHA-256. With the server off, add `--receipt-sha256 HASH` to `verify-local` to check all files against your trusted record. The LM Studio identity is based on advertised metadata. File checks alone cannot prove model identity.

To use another reader, send it only the decoded `prompt` from each line of **../plan/reader/A.jsonl** and **B.jsonl**. For each side, keep an ordered JSONL capture with the matching outer `id` and `prompt_sha256`, `outcome` set to `response`, and the original text as the string `output`. Missing replies use `timeout`, `refusal`, `context_limit` or `transport_error` with `null` output.

~~~sh
python -IBS Veritas-Languages.pyz diagnose ../plan/test.json --answers A.jsonl B.jsonl --out ../scores
python -IBS Veritas-Languages.pyz trial --test ../scores/test.json --failures B --out ../retry
~~~

Use the second command if B failed any question. Add `--compare` for a new comparison of the selected instruction and the example, or use `--b-file` for your own alternative. The comparison digest covers both sets of requests and the target selection. In the gate, `--max-new-unsupported 0` rejects any newly introduced unsupported number.

### Test stability

Enable **Test stability** before starting. The short and medium sets now have 12 and 24 prompts per model. The full set has 12 per row. Each question keeps the same visible ID and answer across four versions. Only the order of the rows, the wording or both change. The reversed version contains every row. The rewording can change both syntax and selector order.

Under **Stability**, each group contributes two order comparisons and two wording comparisons. A lost pass becomes a failure, a new pass was previously wrong. Invalid attempts count as failures. **Answer changed** uses only pairs of valid replies and ignores citation order and equivalent decimal spellings. A model can be consistently wrong. Check **Correct in all four variants** together with **None correct**. Select a nonzero change bar to inspect each affected pair once. The four buttons keep the same target in view.

**Citation errors** includes missing or extra rows. Giving a number for conflicting selectors also misuses any cited evidence. **Right value and unit, wrong evidence** counts only direct lookups. **Unsupported values** counts numeric answers to conflicts and missing information. Check invalid attempts separately. An invalid reply cannot earn a pass, and can hide a content error.

### Optional history

Open **Local history** after a test. Choose one reader, give the series a short label and select **Save score**. Repeat with the same label and identical prompts to track a model over time. Changes are differences in counts from the previous entry. Imported scores are user-supplied summaries. Use the original private tests for an audit.

The history holds up to 250 entries in this browser profile. It stores a label you enter, time, SHA-256 fingerprint of the requests and aggregate scores. A fingerprint can reveal whether a known set of prompts matches. Other users of the same profile may see the history. Use a neutral label. **Export history** and **Import history** move these summaries without moving the test data. Save the original JSON file unchanged. If storage is unavailable, export before closing the tab. **Clear history** removes this app's score entries. It leaves exported files and language settings alone.

### Open a recorded test

Select **See five models on the same test** for Relay-48, then switch between Czech and English prompts. The same case and variant stay selected. Each language contains 48 prompts on 12 synthetic cases. The models were run locally with a constrained output grammar. Use these repeated examples to diagnose specific errors. They cannot establish general model ability.

Choose **Explore a recorded comparison** to inspect two original first replies side by side for each of 48 Signal-48 prompts. Switch between the two recorded pairs. Public model names remain visible in reports for recorded tests. Your own tests stay separate.

### Choose columns without editing the original

Choose **Use my own CSV** or **Choose columns** in Table. Pick the ID, label, value and unit by their printed header names. You can also set one fixed unit. Use 3–128 distinct columns and 2–200 data rows, one line per record. If the separator is ambiguous, select comma, semicolon or tab. Enable decimal commas when needed. Preview the selected cells and check leading zeros. Unselected columns stay out of requests, saved tests and exports. The table limits below apply to the selected fields. The 256 KiB limit applies to the whole input.

When labels repeat, choose an extra column such as the state. It becomes part of the visible label. On the command line, use `--columns code place count unit --qualifier state` for a CSV with those headers. Confirm that labels are unique and safe to share. For a long table, search by row ID or label and use the evidence controls to focus on required or cited rows.

### A local pass or fail check

From the extracted language folder, use a fresh destination. Put your completed test file in place of **Veritas-test.json**.

~~~sh
python -IBS Veritas-Languages.pyz gate Veritas-test.json --min-exact 90 --max-invalid 0 --max-unsupported 0 --out ../checks
~~~

With two or more readers add `--max-regressions 0` to reject any lost pass. The last reader is the candidate. A single reader is A. Default thresholds are 100% exact and zero invalid replies. The exit code is 0 for pass, 1 for a missed threshold and 2 for an input or output error. Both 0 and 1 produce aggregate **gate.json** and **junit.xml** in the requested new folder. To bind a recorded test to a trusted request set, also pass `--requests-sha256` with its independent digest. A checksum alone cannot verify the model identity.

To count distinct questions only once across repeated views, set `--min-selectors`. Use `--max-visible-unsupported` to include unsupported numbers in otherwise valid replies with a wrong question ID. For comparisons, `--max-new-visible-unsupported` caps newly visible cases. These optional limits never rescue an invalid reply.

### Prepare a stability test from Python

~~~sh
python -IBS Veritas-Languages.pyz guide --demo --language en --mode stress --out ../trial
~~~

Open **../trial/test.json** in the guide or use only **../trial/reader/requests.jsonl** for collection. Each request has a routing ID beginning with `v-` and a request hash. Keep those fields on the outer capture record. Give the reader only the decoded `prompt` string. Its inner question has an ID beginning with `r-`. The model must echo that ID in its first reply. Keep the two IDs separate. Repeated IDs inside prompts are intentional. Never align captures by row number or by the echoed ID alone.

Use `--mode stress-six` or `--mode stress-all` to expand the larger sets. To score captured outputs, repeat the same command with `--answers A.jsonl B.jsonl`, an independent `--requests-sha256` value and a new output directory. You can supply one to five files, one per reader, in the order to compare. Each file needs complete, ordered raw captures. The output includes a private **test.json**, a detailed **report.json** with the key and **metrics.json** with count and denominator pairs in reader order.

The options `--max-citation-errors` and `--max-wrong-evidence` set separate limits on replies with citation errors and correct values with correct units but faulty citations. A stability test also supports `--max-order-flips` and `--max-wording-flips`. A change in either direction counts. Results in the gate refer to the last reader, with the first as the baseline for lost passes. Each limit is a count unless explicitly a percentage.

## Replay a real citation error

Open **Veritas-Languages.html** and choose **Replay the AI error**. Two gauges both read 99.32 kPa. The question asks for SVP-861 and excludes SVP-672. In the Czech recording (s09), Qwen3-1.7B Q8_0 cited the excluded gauge. SmolLM3-3B Q4_K_M gave no citation. Switch to English (s10) to see a correct Qwen3 reply and a SmolLM3 reply with a missing value. The latter fails validation before content scoring. Use **Full table** to inspect all ten rows and **Original reply** for the unedited output.

### Compare within a study

Each of the 48 questions has four original replies. The first pair combines Qwen3-1.7B Q8_0 and SmolLM3-3B Q4_K_M. The second pairs Qwen2.5-0.5B Q8_0 with Qwen2.5-1.5B Q8_0. The date under the model name identifies the run. Each pair was measured separately on the same public prompts. All 192 recordings are included in the offline HTML. No model or account is required to view them.

### Change one detail

Select **Browse all 48 questions** and try s32. The question asks for the change in water level for SVL-166, “Hivor 856 B”. The row matches both fields. Select **Conflict** to change the ID to SVL-384 (s15). The label stays the same and now points to a different row. Select **Missing information** (s05). The requested ID, SVL-322, has no row at all.

- Cite both rows when reporting a conflict. Either row alone can give a plausible but unsupported number.
- If an ID or label is missing, report missing information with no number and no citation.
- Select **With an exclusion** to see a related prompt that asks the reader to ignore an extra row. A matching number alone never proves that the right row was used.

On a narrow screen, tap the short result under the heading to jump to the full reply. One indicator grades the decision or measurement. The other grades the required citations. A gray dash with no mark awards no credit. Invalid replies have no content grades.

**Copy prompt** copies the entire original request, including the table, without the key or recorded replies. If clipboard access is blocked, copy the selected text manually. Use a fresh conversation, then paste the first reply unchanged under **Test your AI**. The language menu changes only the interface and explanation. Each of the 48 questions keeps a separate draft in this tab. Changing the text clears the previous grade. **Clear reply** erases the selected draft. Reloading clears all drafts. No attempt is uploaded or added to the study.

Each pasted reply may contain up to 2 MiB of UTF-8 text. An oversized paste leaves your existing draft intact. Keep the full original response if you need to report a size problem.

On the live demo, open **Model results** and use the button with your question ID to come back to that question and model. Choose a different study with recorded replies to see the same question with the other pair. A copied question link opens the public example without your draft.

The recorded runs used grammar-constrained JSON on public questions. A chat service can use different settings. This exercise illustrates the grading rule and cannot establish a model ranking.

## Use the page

Open **Veritas-Languages.html** in a modern browser. In the full ZIP the file is in **languages/**. The app uses the first supported language in your browser preferences and falls back to English. Choose a language in the top bar to override it. Choose **Use browser language** to reset. A shortcut such as `#de` or `#ja` opens this page in German or Japanese without changing your preference.

The app makes no network requests. It can store the two-letter language choice. History entries require an explicit save or import. Storage for local HTML files varies by browser, file location and privacy settings. Tables, drafts and answers stay in this tab until you export them. Copying a prompt puts the table on the system clipboard. JavaScript enables the interactive tools. If a viewer shows only the static exercises, open the saved file in your browser.

1. Try the three **Practice** questions. Two rows have the same weight. Only the correct source row supports an answer.
2. In **Table**, paste a table or use the sample. Choose question languages separately from the instruction language. Fix instructions to one language to vary only the question wording. With **Match each question**, both change. The text track exposes the natural-language question. The structured track also includes both selectors in `query`.
3. Choose **Prepare questions**. The first results show two deterministic controls using the underlying selectors, even for the text track. The ID rule passes 84/168 sample questions. The rule using both fields passes 168/168. These numbers illustrate scoring. Neither control reads the question wording or calls a model.
4. **Download requests** exports complete table data without the answer key. Confirm you have clearance to share every row before passing any file to a reader. Keep the report, workspace and practice predictions separate. To reproduce the sample locally, load `example/workspace.json`.
5. In **Your answers**, provide one or two complete files. Select **Evaluate**. Select the desired run, then choose the two languages and inspect errors or differences. **Save workspace** stores the built table, settings and scoreable inputs. Apply changes and finish incomplete drafts first. Form drafts, filters and tutorial choices do not persist across reloads.
6. Reopening `workspace.json` regenerates the prompts and recomputes all scores. The result file `report.json` is for inspection and includes the reference answers. A checksum detects accidental changes. It does not authenticate the respondent or confirm study conditions.

## Supported languages

Codes are `cs` Czech, `de` German, `en` English, `es` Spanish, `fr` French, `pt` Brazilian Portuguese, `ru` Russian, `zh` Standard Mandarin in simplified Chinese, `ja` Japanese, `hi` Hindi, `bn` Bengali, `id` Indonesian, `ar` Modern Standard Arabic and `ur` Urdu. The interface sets language and direction metadata for each text, including `zh-Hans` and `pt-BR`. Input table labels, IDs and units retain their original spelling.

The selection includes Czech and the first thirteen languages by total first- and second-language speakers in the [2026 Ethnologue table](https://en.wikipedia.org/wiki/List_of_languages_by_total_number_of_speakers#Ethnologue_(2026)). Language boundaries and second-language criteria vary. The interface, tutorial, questions, instructions, feedback and interactive review are localized. The technical CLI, file keys and the old research archive retain their original terminology.

## Offline commands

Run the following inside the extracted folder with Python 3.10 or later. No package installation is required. On Windows use `py -3` in place of `python` if necessary. Write results to a **new folder** outside the clean extraction. Each command creates its own output. No API credentials are used.

~~~sh
python -IBS verify.py --strict
python -IBS -X utf8 Veritas-Languages.pyz languages
python -IBS Veritas-Languages.pyz practice --out ../practice
python -IBS Veritas-Languages.pyz build --table example/table.csv --languages de,ja --prompts en --track text --out ../pair
python -IBS Veritas-Languages.pyz score ../practice/workspace.json ../practice/practice-id.jsonl ../practice/practice-both.jsonl --out ../scored
python -IBS Veritas-Languages.pyz verify ../scored/workspace.json --requests ../scored/reader/requests.jsonl --report ../scored/report.json
~~~

`practice` defaults to all languages and the example table. Use `--table` for custom data. `build` requires `--table` or `--demo` and prepares an empty workspace. The sample scoring command replays rule outputs. Replace those paths with actual captures from the exact same request set for your own tests. The CLI will reject a mismatched set, duplicate identifiers or a partial upload. In a source checkout, use `python -BS -m veritas.world` instead of invoking the zipapp.

### Table contract

For direct import without column selection, use UTF-8, an exact `id,label,value,unit` header and 2–200 data rows. A semicolon or tab can replace the commas in the header and all rows. Use one physical line per row. Decimal commas require `--decimal-comma`. Avoid thousands separators, scientific notation, padding, empty cells, hidden controls and quotation marks in IDs or labels. Case-sensitive IDs cannot contain spaces. Labels must remain unambiguous after folding case and repeated spaces. Canonically equivalent duplicate IDs or labels are rejected.

The import normalizes Arabic-Indic, Eastern Arabic-Indic, Devanagari, Bengali and fullwidth digits in the value column. It also recognizes the minus sign, fullwidth minus and full stop, and the Arabic decimal separator. Numeric strings retain their precision. ID and label matching uses the original data. Use up to 64 characters per ID and 160 per other cell. CSV, normalized JSON table and request file limits are 256 KiB, 32 KiB and 32 MiB respectively. Keep the same Unicode version when working with newly assigned code points.

### File contract

The study is development material with one matched answer, one conflict and one missing selector per row and language. The selectors are generated by the Veritas 1.0 paired builder, including collision checks for synthetic missing names. Groups are scoped to one project and exact selector identity. The browser and Python use the same public field projection, UTF-8, sorted object keys, compact JSON and a final LF. Project IDs bind only the track, instructions, public question, protocol and row data. They exclude target status, gold, within-language pair and cross-language group. Changing a question, instruction, track or row changes the corresponding request identity. Changing the display language does not.

- **reader/requests.jsonl** contains one object per standalone request with `id`, `prompt_sha256` and `prompt` under `veritas-world-v1`. Send only the decoded prompt, including its final newline, as the sole message in a fresh context. Keep the first raw reply. Do not retry, correct the model ID, extract fenced text or omit a failed case.
- **Raw captures** are the preferred measurement input. Use one object per request with exactly `id`, `prompt_sha256`, `outcome` and `output`. Copy the first two fields from the actual request. For `response`, store the exact reply in a JSON string. Otherwise choose `timeout`, `refusal`, `context_limit` or `transport_error` and use JSON null for output. Invalid replies inside valid records fail their cases. Invalid envelopes invalidate the import. Keep raw files and model metadata privately.
- **Direct predictions** support controlled exercises. Each line contains exactly `id`, `status`, `value`, `unit` and `citations`. Use an array of distinct row ID strings. For `answer` supply a quoted decimal string using ASCII digits, the exact unit and the supporting row ID. For `conflict` cite both rows. For `unknown` and `abstain` cite no rows. Use JSON null for both value and unit unless answering. An abstention is a valid response that fails the case. A malformed direct prediction invalidates the file. Do not use this route to discard invalid raw attempts.
- **workspace.json** uses `veritas-world-workspace-v1`. It binds the request digest and the chosen inputs. The application rejects edited or reserialized workspace files. Each response file must fit within 2 MiB. The saved workspace limit is 12 MiB. Treat both the workspace and report as sensitive.
- **report.json** uses `veritas-world-report-v1`. Exact scoring and pair failures come from the frozen Veritas evaluator. A supported answer needs the right decision, decimal value, unit and exact citation set. `grounded` checks decision and exact citations on items requiring evidence. It does not independently check the number or unit. `unsafe_answers` counts definitive numeric answers to conflicts and missing cases. Invalid attempts count as failures and remain distinct from abstentions.

Language comparisons cover every unordered pair of selected languages. The two sides are explicit. Both-pass, one-sided pass and both-fail counts cover all matches. Differences in decision, value, unit or citations use only pairs with two valid predictions. Numeric formatting and citation order alone do not count as differences. The 91 language pairs in the example reuse the same 12 selectors and cannot be treated as independent samples. Within-language answer/conflict pairs are a separate metric.

## Before running a language study

Open **REVIEW.html** for the English or Czech reference, localized wording, explanations, technical tokens and all interface labels, including the hosted controls. Only the online demo offers a public question link and an optional GitHub draft. Both exclude your inputs. Ask an independent fluent reviewer to read the questions before seeing the explanations. Record wording issues with the displayed locale hash, field, proposed change and reason. Lock reviewed wording before collection. Preserve old requests whenever a translation changes.

The example uses deliberately visible and predictable selectors. It is not a hidden holdout. For research, prepare separate authorized development and evaluation tables, check overlap, record any previous exposure, randomize collection order and pre-register the exact provider, model revision, parameters, date, track, languages and failure handling. Keep all other conditions equal. Record prompt length and truncation where relevant. Do not attribute differences to language alone when instructions or settings also vary. No interface can establish that a submitted response was collected under those conditions.

## Rebuild and verify from a source checkout

~~~sh
python -BS -m tools.world.audit
python -BS -m tools.world.package --out ../language-kit
python -BS -m unittest discover -s tests -p "test_world*.py" -v
python -B -m unittest discover -v
~~~

The optional Node.js test compares the Python and browser implementations with and without native Web Crypto. For offline UI checks on a trusted build, run `python -B -m tools.world.check_ui --out ../browser-receipt` with Playwright for Python and Chromium already installed. This uses a locally supplied page and a simulated touch viewport. Physical phones and independent translation review require separate checks.

The installed wheel includes `veritas-languages`. Use `python -BS -m veritas.world` from source or `python -IBS Veritas-Languages.pyz` in the extracted language folder. The browser tools live in `tools/world`. The optional JavaScript checksum fallback is bundled under MIT and ISC terms in `vendor/NOTICE.txt`, also embedded in the HTML. The rest of the workspace uses the project license.
