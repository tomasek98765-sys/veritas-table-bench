# Change log

## 2.0.0rc2 · Release candidate

- Open **Benchmark → Citation checks** to test a two-row sum and a day pass. Change a citation or switch the date while the amount stays fixed. The [walk-through](experiments/bench20/CITATIONS.md) separates the interactive examples from nine recorded first replies.
- Specify a [single-day exception](docs/studio-tables.md#date-exceptions-and-complete-proofs) when building a table task in Studio or from CSV. Studio shows which row was ineligible on the requested date. It does not interpret free-text footnotes.
- Recheck the [separate development supplement](experiments/bench20/CITATION-PROTOCOL.md) offline. The original 90 replies and the 5,000-task collection are unchanged. The stable download remains 1.9.0.

## 2.0.0rc1 · Release candidate

- [Open Studio offline](docs/studio.md) in 14 languages. Start with a fictional invoice. See the first unauthorized edit even if the agent later restores the correct balance. [Český průvodce](docs/studio.cs.md)
- [Build a table task](docs/studio-tables.md) from CSV. Choose evidence and exclusions, inspect the answer key and test alternate answers. A blocked task receives no model grade. Check extraction separately with the [six-format Python exercise](docs/studio-formats.md).
- [Replay a recorded failure](experiments/studio_preview/README.md), reduce it with fresh local trials and turn it into a standalone test. Compare [matched settings](docs/studio-comparison.md) and use the [Agents SDK and Promptfoo examples](docs/studio-adapters.md).
- Explore [5,000 development tasks](experiments/bench20/COLLECTION.md). The [model pilot](experiments/bench20/README.md) records 90 first attempts on 30 of those tasks. The rest are available for practice and reproducible local testing.
- Inspect [supported 1.x files](docs/studio-recovery.md) without overwriting them. The [full kit](docs/studio-package.md) retains the original 1.9.0 package. A separate [usability worksheet](docs/studio-tryout.md) supports a supervised trial. Human completion times have yet to be measured.

## 1.9.0

- [Compare two replies](docs/evidence.md) to any of the 22 English and Czech exercises. Try a prepared pair, edit the source rows or paste two replies. Differences in the value, unit, status and evidence are separate from the verdict. Two different correct proofs can pass together.
- Check whether a question is answerable before scoring it. The price examples distinguish missing rules, citation bans and contradictory evidence. The classic conflict exercise shows when identifying a conflict is the requested result.
- Run `veritas-evidence compare` on two complete JSONL files. Match by ID, preserve both scores and inspect the differences. The reviewer gets English or Czech guidance for each question. Blocked inputs stop grading before reading the reply files.
- Navigate with the keyboard or use the compact exercise picker on a phone. Private replies stay off the URL and out of the reader prompt. [Český návod](docs/evidence.cs.md) covers the same workflow. The new pairs are teaching examples. All historical studies retain their original rules.

## 1.8.0

- Verify an answer against any complete, admissible group of rows. Distinguish sufficient support, exact citations and evidence for the specific answer. Existing study scores, reader assignments and published task packets retain their original semantics.
- Try [22 exercises](docs/evidence.md) in English or [Czech](docs/evidence.cs.md). The offline app checks price restrictions, equivalent snapshots, counts, maxima, cross-table joins, routes and counterexamples. Prepare and score your own structured inputs with `veritas-evidence`.
- Inspect [post-hoc age edits](experiments/edits/README.md) for two small neural readers. Input edits and forced citation tokens have separate records. Both are excluded from the original scores.
- Require the independent evidence checks to pass during packaging. [Try the price example](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#en) · [Česká ukázka](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#cs)

## 1.7.0

- Compare task accuracy, invalid attempts and unsupported numbers across readers. A number under a wrong question ID remains a failure and can now be inspected separately.
- Review matched A/B tests by language, table, reader and task. Check losses, gains after invalid replies, sensitivity to removing one table or control block, and consistency across repeated views. The recommendation is descriptive.
- Import up to 200 rows and optionally distinguish repeated names with a second column. Search local rows and filter the evidence without changing an issued test.
- Save aggregate HTML or JSON from the browser. The offline `review` command also writes English and Czech reports. Optional CI checks cover distinct questions and visible unsupported numbers.
- [Replay Places-72](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#en) on public U.S. Census Bureau estimates. Inspect 432 first replies in 216 matched pairs from SmolLM3 3B and Qwen3 4B and 8B. The ID and citation reminder gained eight passes and lost three (53/216 to 58/216). It failed four of the eight registered conditions, so the baseline stays in place. Jump to conflicts involving identical numbers or [recheck every verdict](experiments/places/README.md) with Python. The [public design](experiments/places/PROTOCOL.md), prior studies and twelve historical task packets retain their original bytes.
- Verify every recorded reply and all 18 exported Places tests against the published evidence. Nested exports now create each private folder, fixing an error when saving complete study archives. The `--archive-only` development mode lists model-dependent checks deferred to the full run.

## 1.6.0

- [Compare two instructions](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#en) for the same model on the same questions. Check gains, losses and numbers flagged as unsupported on only one side, even when both replies failed. The standard test keeps its original prompts.
- Inspect ID swaps, equal values cited from the wrong row, incomplete conflicts, Markdown fences and multiline output. Original replies keep their strict scores. The report shows how often an invalid reply on either side affects the count of unsupported numbers.
- Save failures as a fresh private test with the required comparison cases and stability variants. Previous replies and reader names stay out. Existing guided v1 and v2 tests still open.
- [Run a local trial](docs/prompt-trials.md) on an installed Ollama or LM Studio model. Pause between calls, preserve first attempts and check a completed journal offline. Only the explicit `run-local` command uses a loopback connection.
- [Recheck prompt trials in CI](docs/ci.md#anchor-72) using packet fingerprints, JSONL captures and `--max-new-unsupported` alongside invalid-response and regression limits.
- [Replay Anchor-72 II](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) or [audit the first replies](experiments/anchor/RESULTS.md). The preregistered study compares two instructions across 360 matched pairs on three new fictional tables in Czech and English. The reminder improved exact passes from 14 to 20 but missed two criteria for changing the default. It remains optional. The [interrupted first series](experiments/anchor/interrupted/README.md) retains the original incomplete record. Its replies stay separate. The historical benchmark and its 12 task downloads stay unchanged.
- Jump from the summary to a regression test with the keyboard. See which side had a timeout, refusal, empty reply, context limit, transport problem or formatting error.
- Restrict new private CLI test files, local journals and diagnosis reports to the owner on POSIX. Make wheel builds reproducible across file creation masks.

## 1.5.0

- [Compare up to five readers](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en) on byte-identical prompts. Combine completed tests and keep older guided sessions readable.
- Test each question four ways by changing row order, wording or both. Inspect where a pass became a failure and where the content changed among comparable replies.
- Select a metric and a model to open the matching questions. Check the ID, label and each cited row. The compact view keeps required and reported evidence visible on narrow screens.
- Save scores only when requested. A local trend joins a series name with an exact request fingerprint. Export, import or delete entries without saving a table or model reply to the history.
- Export script-free reports with charts, a scoring explanation and specific checks to try next. The default omits private names, entered data and raw replies. A summary-only option also omits individual verdicts when printing or sharing a long test.
- Rebuild guided tests with the [command line](docs/ci.md). Set limits for citation errors, right numbers with wrong evidence, and pass changes after reversing rows or rewording a question.
- [Relay-48](experiments/relay/RESULTS.md) preserves 480 first replies from five local Q8_0 configurations on the same twelve synthetic situations in Czech and English. The [registration](experiments/relay/README.md), raw outputs, answer key and replay commands are public. The study distinguishes changes in correctness from changes in parsed answers. The [Twin rows log](experiments/twins/STATUS.md) preserves the unscored interrupted attempt.

## 1.4.0

- [Test one or two assistants](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en) using the sample or your own CSV. Copy one prompt at a time, keep each first reply and resume from a private file. The 3- and 6-question options balance lookups, conflicts and missing information. Use the full table for wider coverage.
- [Inspect an original pair](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#en) on all 48 Signal-48 prompts. Filter paired results and check exact rows, expected answers and raw replies side by side. The 192 recordings come from the same two earlier studies.
- Toggle an exclusion in the recorded comparison. [Check all 24 matched wording pairs](docs/wording-pairs.md), including two Czech questions where four correct numbers produced only two exact citations. This analysis reuses verified first replies.
- Match column names in the CSV preview, choose a fixed unit and preserve ID strings such as 071. Only the four selected fields reach prompts and exports. The strict four-column import still works.
- Export a script-free HTML report or open the print dialog for PDF. The default omits private inputs and includes per-question outcomes. An explicit option adds source rows, names and replies.
- Recheck complete tests and workspaces with the [local CI command](tools/world/README.md#a-local-pass-or-fail-check). Emit aggregate JSON and JUnit results. Test coverage includes both engines, the checked-in and hosted builds, and all 14 interfaces.
- Keep the separate [Twin rows registration](experiments/twins/DESIGN.md) and [interruption record](experiments/twins/STATUS.md) available for audit. No score is claimed for a collection with unverified final journals. Earlier measurements and the 0.3.0 study engine remain unchanged.

## 1.3.0

- [Explore all 48 Signal questions](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en) in the live demo or **Veritas-Languages.html**. Change one ID to see when a row supports the answer, contradicts the label or goes missing. The number can match a cited row even when the answer is wrong.
- Inspect 192 unedited first replies from two separate studies. The [new Qwen2.5 study](experiments/matched/README.md) adds two Q8_0 models on the same public questions. It includes the plan published before inference, both full journals and an offline recount. Older recordings, scores and question packets are unchanged. An [interrupted Qwen3 study](experiments/size_pair/README.md) is archived separately without a score.
- Compare the decision, value and unit with the evidence. On narrow screens the result under the heading jumps to the reply. Keyboard and screen reader controls identify the question, model and verdict.
- [Check a reply offline](docs/replay-case.md) using only Python 3.10+ and the source files. Export an exact prompt with no key, inspect a recorded first reply or return a JSON verdict without echoing the submitted text.
- Apply the same 2 MiB UTF-8 limit to pasted and command-line replies. Generated JSON wrapping no longer consumes the paste allowance. Size errors show the applicable limit.
- Return from the model results table to the same question and reader. Switch studies to inspect the same question with the other pair. Drafts stay in this tab.
- On the live demo, copy a public question link or open a GitHub feedback draft for scoring, translation or navigation. Neither action includes a visitor’s answer or table. Posting an issue requires a separate action on GitHub.
- Review every interface, replay and web label alongside the language materials in **REVIEW.html**. Automated checks protect technical terms, placeholders and counts. Independent translation review remains open.

## 1.2.0

- [Replay a real citation error](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#en) online or in **Veritas-Languages.html**. Compare two gauges reading 99.32 kPa, expand the full table and inspect four original replies from Qwen3 and SmolLM3.
- Switch between the recorded Czech and English questions independently of the 14 interface languages. Row labels and icons make the distinction visible without color. Reduced motion shows the verdict immediately.
- Copy the exact question and table to try another AI. Paste its first reply for local scoring. The app keeps the two drafts separate in memory and clears the grade after an edit.
- The builder verifies the published Signal-48 study before embedding the examples. The replay runs no new inference. Earlier scores, reader packets and the 0.3.0 study engine remain unchanged. The dashboard can still open 1.1.0 reports.

## 1.1.0

- Choose from 14 languages at the top of each README and in the [offline app](Veritas-Languages.html). Start in a supported browser language, override it in the menu or reset the choice. Only a language code is saved automatically when storage is available. Arabic and Urdu use a right-to-left layout.
- Try three questions, build a task from a CSV, vary question and instruction languages independently, and compare the cited rows in two sets of replies. Save and reopen a workspace in the browser or with `veritas-languages`. The [guide](tools/world/README.md) explains what is safe to share with a reader.
- Open the app from a [small ZIP or the full collection](docs/downloads.md). The full ZIP also includes a portable Python program, examples and a language review page. A separate manifest covers these files.
- Keep the twelve original replication packets, their languages and the 0.3.0 study engine. The practice rules demonstrate scoring. This release adds no model measurements. Independent language review is pending.

## 1.0.0

- Start in English or Czech. The [three-question exercise](docs/demo/FirstSteps.html) explains a tied number, a contradiction and a missing selector. All 18 choices pass through the study parser and scorer before packaging. The answers are part of the exercise. No model was measured here.
- Open a CSV or saved dashboard directly from either menu in that language. The [full comparison guide](docs/lab.md) connects rehearsal, registration, separate assignments, first replies, scoring and reproduction.
- Check [returned files](docs/returns.md) with **Veritas-Return.pyz** without a reference key. Optionally require both independently saved digests before grading. Earlier 0.9.0 comparisons still verify with their original digests.
- Check a clean extraction with `python -IBS verify.py --strict --json`. The [compatibility guide](docs/compatibility.md) separates ZIP, internal manifest and study checks. The new historical check replays all seven dashboard panels from each stable download since 0.3.0.
- Preserve Czech status messages in redirected Lab, return checker and verification logs on systems using a legacy code page.
- Retain the 0.3.0 study engine, original predictions, scores and public reader packets. Dashboard metadata now identifies 1.0.0. The stable language pair is Czech and English.

## 0.9.0

- [Build a paired project from one CSV](docs/lab.md) in the extracted ZIP or the source checkout. Freeze two reader assignments, check a separate review, collect results outside the evaluator and compare both submissions. Planning also screens against the supplied practice table and Values-96.
- Start a local exercise with two transparent rules. Pause after a few answers, check both logs, resume without duplicating recorded attempts and reproduce the saved comparison. A pending attempt blocks both rules.
- Read a private overview in English or Czech. Inspect the paired changes, citation checks and original replies. Keep a project digest before collection and a separate result digest after scoring. Recheck every result file and optionally return a failure for regressions or new unsupported numbers.

## 0.8.0

- [Check for reused inputs before collection](docs/overlap.md) with `veritas-overlap` or the standalone Python app. Inspect exact prompts, content, question text, tables and row identities without opening an answer key. Pin the report and select explicit failure conditions for CI.
- Reproduce all 132 directed comparisons of the twelve original public tasks. The 11,680 occurrences include 10,816 distinct prompts. A second counter compares the literal texts and table entries.
- Try a controlled example that renames documents and reverses the rows. A full-prompt check misses all 96 copies. Matching question and table content catches all 96. This exercise runs without a model.

## 0.7.0

- [Compare the same CS/EN pairs](docs/paired-review.md) across two runs. Select a matrix cell or a change type to inspect request IDs offline. Report newly unsupported numbers even when the previous answer also failed.
- Recheck 288 Districts-576 pairs from archived first attempts and 30 order corrections from two scripted rules. Keep request counts separate from pair counts.
- Add optional paired reviews for individual submissions and two opt-in failure checks for continuous integration. Previously supported study files and dashboards remain readable.

## 0.6.0

- [Build paired checks from a local CSV](docs/value-probe.md). Keep the original question and change a number in an explicitly excluded row. Record one complete response per presentation, including errors.
- [Inspect Values-96](experiments/values/README.md). Two small language models and two deliberately programmed controls answer the same questions on four fictional rows. Model and control pages are separate. The original packets, first replies and independent recount are included.
- New studies can register complete Czech and English pairings before collection. The registration rejects ambiguous matches. Earlier plans and dashboards remain readable.

## 0.5.0

- [Review replies before opening the answer key](docs/queue.md) with `veritas-review`, `python -m veritas.review` or the standalone Python app in the full ZIP. Keep every attempt and export only the selected raw case on request.
- Compare two review orders against both archived Districts-576 submissions. The example shows when checking uncertain unknowns first misses more mistakes than looking in ID order.
- Import 0.4.0 reports as well as earlier supported formats. Original 0.3.0 study plans, scoring and evidence are unchanged.

## 0.4.0

- Open the complete [offline collection](docs/research.md) in English or Czech. It includes twelve task packets, six interactive demonstrations and an offline verifier.
- The toolkit and dashboard are version 0.4.0. The study engine stays at 0.3.0 so the same plans, first attempts and reports can be checked byte for byte. The dashboard also imports 0.3.0 reports.
- JUnit exports use the same UTF-8 bytes and line endings on Windows and Linux. The original evidence hashes and scoring rules are unchanged.

- [Names-240](experiments/names/README.md) checks five municipalities named Olešná and five other municipalities. [Compare the first replies](docs/demo/Names.html) and inspect the effect of adding a district or changing table size. Contributions now include a matched study report.
- Prepare Responses batch files offline from an existing assignment and reconcile each returned request ID. The reader runtime used for earlier measurements stays unchanged.
- [Beroun-576](experiments/cells/README.md) checks year and column evidence. [Placement-768](experiments/placement/README.md) reuses the direct questions with different sentence orders. The [offline explorer](docs/demo/Beroun.html) compares all 28 cases where only one model passed and exposes the exact first replies and inputs.
- Register new studies against 12 known packets. Beroun and Names retain their original screens of nine and eleven tasks. Rebuild 200 evidence and demo files with `python -BS -m tools.recheck`. This preserves the previous 173 files byte for byte.

- [Signal-48](experiments/signal48/README.md) preserves the first outputs and weights of two small conditional language models. [Districts-576](experiments/districts/README.md) checks those frozen models on paired questions about real Czech district data.
- Explore wrong citations offline, compare the two years and check a pasted answer in Czech or English. [Review a contribution](docs/submissions.md#check-the-cited-rows) with optional checks for wrong source rows and unsupported numbers.
- [Register a new study](docs/fresh-study.md) with checks against twelve tasks, identical packets and a separate assignment digest for each planned reader.
- [Check existing Responses batch files offline](docs/batch-responses.md). This adapter has local format tests. It has no provider-side test or API client.
- The 0.3.0 evaluator, its original studies and wheel stay unchanged. The [GGUF comparison](experiments/gguf/README.md) is a plan with no measurements yet.

## 0.3.0

Open **index.html** after extracting the full ZIP. Choose English or Czech, inspect the twelve rows behind a failed answer and follow the links to the six reports or five task ZIPs. The index works without JavaScript. The reports use JavaScript for interactive features.

- Compare two frozen classifiers on [new synthetic tables](docs/study.md), [six wordings](docs/wordings.md), [changing table data](docs/tables.md) and [Czech public statistics](docs/territories.md). The sets overlap. Keep the results separate.
- [Register a plan](docs/plans.md), [collect first attempts](docs/python-reader.md) and [review a submission](docs/submissions.md). Record failures, compare changes in CI and check citations offline.
- [Verify a download](docs/downloads.md) before use. The verifier now checks both language menus against the reports and task ZIPs. Prediction recovery supports reports from 0.2.0 and every 0.3.0 preview through rc7.

## 0.3.0rc7 · Release candidate

- [Connect a Python function](docs/python-reader.md) to a reader packet. The [Czech guide](docs/python-reader.cs.md) includes the same offline example. No provider or model client is required.
- Check the input digest before collection, keep the exact first text or a confirmed no-text outcome and export the two review files after the last request.
- Pause and resume the same run. A pending attempt blocks further calls until its original outcome is recovered. Never repeat a request to fill the gap.

## 0.3.0rc6 · Release candidate

- [Check 80 Czech and English requests on real public statistics](docs/territories.md). Compare the first attempts of two local classifiers, reproduce the scores offline and inspect the original source references. The [Czech guide](docs/territories.cs.md) includes the same commands.
- Open **TERRITORIES.html** in the full ZIP to inspect a citation error, follow a translation and switch years or measures. The task ZIP contains only reader inputs and the source credit.
- Accept a three-file reader ZIP directly with `--packet` and write one with `study prepare --zip`. Review two-file contributions with `tools.review_run --task territories-80`. Check new unseen declarations against the pilot and retain earlier archived results.

## 0.3.0rc5 · Release candidate

- [Test whether an answer follows a changed table](docs/tables.md). Check six versions of each of 96 questions, from the original data and both local classifiers. The archive includes the plan, first attempts and a standalone scorer.
- Open **TABLES.html** for the Czech and English review. Share only **Tables-576.zip** with a reader. The new task is available in the complete ZIP and the task downloads in **Veritas.html**.
- Review two-file contributions with **tools.review_run --task tables-576**. Check new claims of unseen data against the public table rows and questions. Preserve the exact original records as historical replays.

## 0.3.0rc4 · Release candidate

- [Check for public data in runs declared unseen](docs/plans.md#check-prior-exposure) when checking, scoring or explaining submissions, even without a saved plan. In rc3 these commands could accept a false declaration on the 500 public questions. A new plan and the public contribution reviewer already refused that example.
- Check all 5,184 Depots question texts as well as ID and label combinations. Detect reused questions with altered selectors and equivalent Unicode spellings of Czech names. These overlap checks do not change the original request bytes or scoring rules.
- Identify the exact historical Depots-864 records as replays. Preserve the original study summary and store the new assessment in **exposure.json** when reproducing the archive. Continue reading rc3 reports.

## 0.3.0rc3 · Release candidate

- Create a [Czech and English review page](docs/explain.md#review-in-a-browser) for your own submissions with **study score --html**. Search by request ID, check a reader's errors, step through alternate wordings and compare row citations. The page includes the expected answers. Keep it with the evaluator.
- Add **--html** to **tools.review_run** to include that page in the local review receipt. Unusable attempts retain their failure codes without embedding their raw text. The two-file submission format and default scoring outputs are unchanged. The viewer can still open rc2 reports.

## 0.3.0rc2 · Release candidate

- [Explain a single reader response](docs/explain.md) in English or Czech. Select a case or a request from CI, find a newly unsupported answer or inspect every wording of a query. Use **--json** for a machine-readable record. The command validates the original submissions, reuses the scorer and omits unusable reply text.
- Continue reading rc1 reports. A registered study plan still requires the evaluator version recorded in that plan.

## 0.3.0rc1 · Release candidate

- Start with a [measured failure in English](README.md) or [in Czech](README.cs.md). Both examples are checked against the unedited replies and source rows. The full [English walkthrough](docs/walkthrough.md) and [Czech walkthrough](docs/walkthrough.cs.md) retain the detailed exercises.
- [Verify a single file or a complete release](docs/downloads.md) without opening the page or installing a wheel. Cross-check the three task archives, source files and wheel contents. The checker also understands the smaller starter releases.
- Include the missing study checksums, summaries, figures and training requirements in Python source distributions. The release builder now checks all non-hidden project files in the intermediate source archive before building the wheel from it. Continue reading dev17 reports.

## 0.3.0.dev17 · Development preview

- [Plan a comparison](docs/plans.md) before collecting answers. Match the exact task, hidden references, reader order, known settings, required wording coverage and evaluator version. Supply a previously recorded plan digest to check the result against it.
- Planned unseen studies check for exact overlap with the public development suites and archived Depots row and query identities. The check cannot verify training exposure or authorship. Existing studies remain reproducible and dev16 reports remain readable.

## 0.3.0.dev16 · Development preview

- [Inspect both studies from plain text and CSV](docs/audit.md) using the standalone checker. Rebuild request hashes and scores from 144 table rows and the archived first replies. The packaging process runs this second calculation before building the offline pages.
- [Compare single-turn submissions in CI](docs/study-checks.md) with **--changes**, **--junit** and checks for lost passes or newly unsupported numbers. Track distinct queries separately from individual wordings. Continue reading dev15 reports.

## 0.3.0.dev15 · Development preview

- [Compare six wordings per query](docs/wordings.md) on the same 12 synthetic depot tables. The two frozen classifiers each processed 5,184 prompts. The public follow-up repeats all 864 original prompts and keeps both sets of scores separate.
- Select **At least one unsupported number** in **Veritas.html** to inspect wording changes, original prompts, replies and citations in Czech or English. A third downloadable task packet provides the same 5,184 prompts without solutions.
- Use **study score --wordings** to inspect repeated queries or **--require-wordings N** to require complete groups. Review data-only contributions using **python -EBS -m tools.review_run --task wordings-5184** with the [submission and output paths](docs/wordings.md#score-a-new-reader). Continue reading dev14 reports.

## 0.3.0.dev14 · Development preview

- Open **Veritas.html** for all seven panels and both downloadable task ZIPs in one file. Rebuild it offline with **python -BS -m tools.portable --out runs/portable**. The source archive keeps the three focused viewers as well.
- [Collect replies one file at a time](docs/submissions.md#use-one-prompt-per-file). Resume the example reader after a pause, distinguish missing from pending requests and preserve the unedited first attempt. Continue reading dev13 reports.
- [Recompute public submissions](docs/submissions.md#recompute-a-contribution) using a trusted checkout. Verify input and output hashes, flag identical replications, unknown settings and unusable attempts, and reserve the provenance decision for a human reviewer.

## 0.3.0.dev13 · Development preview

- [Reproduce a comparison](docs/study.md) of two frozen local classifiers on 864 new questions. Inspect every raw output, per-case verdict, failure with a real cited value and repeated error across translations. The single-command replay uses only the Python standard library.
- [Prepare, collect, check and score one-question runs](docs/submissions.md) with explicit conditions, prompt hashes and a record of every attempt. Check for exact overlap with development data and reject incomplete runs or incompatible comparisons.
- Open **STUDY.html** in the ZIP to inspect the findings in Czech or English. Extract just one of the two **reader-tasks** archives to give a reader the complete questions and tables without the references. Continue reading dev12 reports.

## 0.3.0.dev12 · Development preview

- Match missing IDs and labels across Czech and English with **build --lang paired** or **CS + EN · pair all** in the offline CSV builder. Existing generators keep their original questions, IDs and references. Both interfaces can restore the new format and still read dev11 reports.
- [Check bilingual coverage](docs/usage.md#check-bilingual-coverage) by expected decision before a reader run. Use **--require-full-pairing** to stop on missing or ambiguous counterparts. Add **--paired** to the recovery exercise to verify all 30,000 pairs at its largest size.
- Avoid per-selector regular expression compilation during question and reference checks. Keep the same Unicode boundary rules.

## 0.3.0.dev11 · Development preview

- Compare each matched Czech/English pair to its baseline in the offline report and in **languages.json**. Distinguish new, resolved and persistent differences. Select a count to inspect both questions.
- Use **--fail-on-new-language-difference** in **score**, **compare** or **restore** to flag previously consistent pairs. Report candidate-only pair tests in JUnit and omit case identifiers with **--summary-only**.
- Try **Before and after** in **CS-EN.html**. Both scripted runs pass 51 of 60 cases. A previously correct price changes and an older error disappears. [Reproduce both exercises](docs/usage.md#detect-new-disagreements-between-revisions) from the source. Continue reading dev10 reports.

## 0.3.0.dev10 · Development preview

- Compare responses to matching Czech and English questions with **--languages**. Inspect changes to decisions, values, units and citations, plus unsupported numeric answers in a single language. Skip ambiguous matches.
- Filter to both sides of a pair in the offline report. Save counts without names or identifiers. On small screens use the compact suite selector. Controls follow the browser language and remain switchable.
- Check bilingual consistency with **--fail-on-language-difference** and JUnit XML. Keep ordinary correctness checks separate. Continue reading dev9 reports.
- Reproduce six deliberate differences and one shared error with **python -m tools.language_demo --out runs/pairs**. The [guide](docs/usage.md#compare-czech-and-english-responses) explains the 30-pair exercise, scoring and coverage. All 500 fixed cases and saved responses remain unchanged.

## 0.3.0.dev9 · Development preview

- Write custom Czech and English questions for CSV and Excel sources with `build --cases`. Derive minimal pairs, missing-term cases and exact evidence from the source cells. Check references and preserve a private mapping from recipe rows to case IDs.
- Add `tools.replay --with-orders`, a separate exercise with 60 questions about two fictional price lists. No historical cases or recorded responses changed.
- Check the custom exercise from an installed wheel, test one-question prompts and require the original suite when restoring authored wording. Continue reading dev8 reports.

## 0.3.0.dev8 · Development preview

- Prepare Czech or English chat prompts for text and structured CSV tasks. Each prompt includes one full table. Bound both the question count and UTF-8 bytes. Verify all prompt files against the suite with `check --packet`.
- In the local HTML report, copy or save a prompt, paste a partial reply, undo a submission, save and resume with JSONL files, and score a completed run. No model or account is required to prepare tasks or inspect answers.
- Use `collect` to sort loose JSONL replies into numbered files and preserve earlier submissions. Regenerate prompts for missing questions with `retry` and check settings on `merge`.
- Match browser and Python prompt bytes across five suites. Preserve report compatibility through dev7.

## 0.3.0.dev7 · Development preview

- Save the selected suite and its completed runs as a private JSON file. Reopen it in the browser, verify the evidence, recompute scores and resume at the previous case, run and baseline.
- Use `veritas restore` to re-score every run from a saved report. Recognize local fixed suites, recover generated CSV suites, or check an explicit trusted original. Preserve counts-only exports, comparison checks and JUnit.
- Fix the sample result in both guides. The ID-only template rule gets 10 of 18 correct, including four absent IDs. Add a check for both sample scores.
- Keep support for earlier reports through dev6. Reject duplicate JSON keys, modified references and incomplete predictions on restore.

## 0.3.0.dev6 · Development preview

- Build a local test from CSV or TSV directly in START.html. Map four columns, preview normalized values, order the files and generate text or structured tasks in Czech, English or both languages.
- Download a reader-only ZIP for a newly created suite. Generate case IDs and suite fingerprints compatible with Python. Compare both template rules against the same key used for submitted JSONL answers.
- Exercise the builder, mapping errors, cancelled reads, packet inventory and Python parity with Node.js. Continue reading dev5 reports.

## 0.3.0.dev5 · Development preview

- Build a suite from several CSV and Excel documents with independent IDs, labels and minimal pairs. Preserve single-table case IDs. Add explicit CSV column mapping, delimiter selection, decimal commas and Windows-1250 input.
- Inspect failed answers that match another document in the offline report or with `--scope`. Include counts only with `--summary-only`. Retain support for dev4 reports.
- Try a separate two-month exercise with `python -m tools.prices` or include it with `tools.replay --with-prices`. Keep the original 500 questions and recorded results unchanged.
- Discard obsolete reads and clear validation messages when the user changes a selected file or run name.

## 0.3.0.dev4 · Development preview

- Write counts and decision matrices with `--summary-only` or download them from the dashboard. Use numbered run, document and case identifiers in optional summary-mode breakdowns and JUnit output.
- Download a reader-only ZIP and score local JSONL files directly in the offline dashboard. Save any selected run’s predictions in suite order. Cross-check browser results against Python for every recorded run, randomized changes and malformed inputs.
- Choose any run as the comparison baseline in the offline dashboard. Select counts in a decision matrix and filter by document and error type. Index pairs and evidence rows for navigation. Keep suite counts together on narrow screens.
- Verify an exported reader packet with `check --packet`. Compare its full contents with the local suite, including the last batch, source documents and guide.
- Run either local rule directly on a batched reader packet with `read`. The reader needs no reference file. Use `--limit` to stop partway through a batch.
- Repeat only unanswered questions with `retry` and restore the original batch order using `merge`. A second interruption can be recovered the same way.
- Reproduce two interruptions on a bilingual dataset with `python -m tools.recovery_demo`. Compare every response batch and score file with the uninterrupted run.
- Reject overflowing JSON numbers when reading JSONL. Write report JSON with consistent line endings across platforms. Retain support for opening dev3 reports.

## 0.3.0.dev3 · Unreleased

- Split reader packets and demo replies with `--batch-size`. Score response directories by case ID and keep single-file output in suite order.
- Use `progress` to validate partial submissions without a key. List missing batches and IDs with `--json`.
- Restore interactive controls in older embedded browsers and improve spacing on narrow screens.
- Generate one offline view with all four recorded suites and the separate train exercise using `python -m tools.replay --with-trains --out runs/showcase`.

## 0.3.0.dev2 · Unreleased

- Build a suite from a trusted Excel worksheet with the optional XLSX extra. Preserve text IDs, reject rounding and copy just the selected table to CSV.
- Generate Czech and English questions together with `--lang both`. Add summaries by language or document using `--breakdown`.
- Index lookup terms once per document. Page through long question lists and expanded tables in the offline report.
- Add a reproducible 1,200-question train example using two local rules. The four recorded suites and their predictions are unchanged.

## 0.3.0.dev1 · Unreleased

- Compare two saved reports with `veritas compare`. Validate the local suite, source and track, then re-score both sets of predictions.
- Display the baseline and candidate side by side, with bilingual filters for newly unsafe answers and cases where that risk disappeared.
- Add `--fail-on-new-unsafe` and optional JUnit XML to scoring and comparisons. Show affected case IDs in the terminal.

## 0.2.0 · 2026-12-24

- Expanded the text benchmark from 140 to 500 cases across four suites, with two time-specific Census extracts and eight new synthetic tables.
- Added a bilingual offline report with filters for changed decisions, missing evidence, unsupported answers and abstentions. Included five additional reader batches, raw outputs and reproducible packet checks.
- Added the build command for private CSVs, content-specific generated question IDs and a guide in each new export.
- Added per-case comparison with the first run and a CI exit code for lost passes and newly unsupported answers.
- Included all suites in the installable Python package. Added a GitHub Actions workflow, issue and pull request templates, contribution guidance and the MIT license.

## 0.1.0 · 2026-12-24

- Initial prototype with the core and correction suites, two lookup rules, an offline Czech report and a strict JSONL evaluator.
- Included two recorded model batches and a PDF verification path for five synthetic tables.
