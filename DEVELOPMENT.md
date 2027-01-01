# Development checks

## 2.0.0rc2 · Studio

Use an unmodified source checkout. Start with the [English](docs/studio.md) or
[Czech](docs/studio.cs.md) walk-through. The commands below rebuild keys and replay the recorded
development evidence locally. They require no account or generation. Use Python 3.10+ with SQLite,
Node.js for cross-engine checks and a writable temporary directory. For the full set of optional
format tests, see the [format dependencies](docs/studio-formats.md). Record any skips.

~~~sh
python -BS -m tools.studio.bridge
python -BS -m tools.studio.worksheet
python -BS -m experiments.bench20.collect audit
python -BS -m experiments.bench20.results
python -BS -m experiments.bench20.collection
python -BS -m experiments.bench20.citation_cases plan
python -BS -m experiments.bench20.citation_cases audit
node tests/studio_collection.cjs
python -B -m tools.ci_suite --workers 3
~~~

For a proposed interface change, review the script and stylesheet hashes, the content of both
[session files](docs/studio-tryout.md) and the generated app. Use
`python -BS -m tools.studio.worksheet --refresh` to update the observer page after reviewing
intentional changes. Never pool timings across different materials. For actual model calls,
freeze a new [replication directory](experiments/bench20/REPLICA.md) outside the source checkout.
Do not modify earlier results or resubmit interrupted calls.

For UI checks, use sandboxed Chromium and install the browser and PDF test dependencies with
`python -m pip install playwright==1.56.0 -r requirements-pdf.txt`. The review tour reads every
page of each printed report to check for exposed private data. The [CI file](.github/workflows/ci.yml)
lists the core suites. Run `python -B -m tools.studio.citation_browser` to check the two new
exercises and their exports. Run `python -B -m tools.studio.language_browser` without `--quick`
before a release. Exercise the [actual extracted downloads](docs/studio-package.md) as well as a
source build. A browser fixture does not establish human task completion or support for opening
an HTML file in every operating system. Keep private evaluation materials out of the checkout.
The older checks below describe their original releases. Use the Studio builder for this version.

## 1.9.0 · Comparing two replies

Use the [English](docs/evidence.md) or [Czech](docs/evidence.cs.md) walkthrough. The 22 pairs are authored separately from the answer key. Cross-check their expected outcomes in `tests/test_evidence_compare.py`. The scorer matches question IDs, checks both sides independently and only compares validated fields. No user answer belongs in the URL or in the copied prompt.

~~~sh
python -BS -m unittest -v tests.test_evidence_compare tests.test_evidence_browser tests.test_evidence_cli tests.test_evidence_rules tests.test_evidence_properties
python -BS -m tests.test_evidence_compare
python -BS -m tools.world.page
git diff --exit-code -- Veritas-Languages.html
python -B -m tools.world.check_evidence --out runs/paired-ui
python -B -m tools.world.check_evidence --hosted --out runs/paired-hosted
python -BS -m tools.check_history ../downloads
python -B -m tools.ci_suite --workers 3
~~~

Node.js runs the paired parity check. Use sandboxed Chromium with Playwright for both page variants. The development checks cover decimal precision, alternative and overlapping citations, malformed inputs, question validation, prompt separation, keyboard controls, navigation, clearing replies and the 320 px layout. Check older downloads through 1.8.0 against their original manifests. Rebuild the four files twice from a clean commit. Verify the archive and run `python -B -m tools.check_delivery ../Veritas-1.9.0` against the extracted kit. Its two menu links must reach the same P02 example in the requested language.

## 1.8.0 · Alternative evidence

See the [contract](docs/evidence.md), [Czech guide](docs/evidence.cs.md) and [post-hoc follow-up](experiments/edits/README.md). The browser uses references derived from the exact same 22 structured questions as the Python command. The independent manual oracle lives in `tools/evidence_audit.py`. Do not generate the oracle from the scorer. For each new condition, add both a valid alternative and a near miss.

~~~sh
python -BS -m tools.evidence_audit
python -BS -m unittest -v tests.test_evidence_rules tests.test_evidence_cli tests.test_district_edits tests.test_evidence_browser
python -BS -m experiments.edits.prefix
python -BS -m tools.world.page
python -B -m tools.world.check_evidence --out runs/evidence-ui
python -B -m tools.ci_suite --workers 3
~~~

Node.js runs the JavaScript parity checks. Playwright and a local, sandboxed Chromium run the last browser check offline. To repeat the optional model checks see the instructions in the follow-up. The complete package build checks both the hand-written fixture and the separate edited-table archive before creating downloads.

## 1.7.0 · Group review and Places-72

Start with the [recorded review](docs/review.md) or [český návod](docs/review.cs.md). The same archived first replies drive the totals in the CLI and the browser. For [Places-72](experiments/places/README.md), `verify` checks the original public design. `replay` validates all first replies, reconstructs the 18 browser tests and compares the resulting totals with the published evidence. Both paths are offline. Run these checks in a clean checkout with Python 3.10+ and use fresh output directories.

~~~sh
python -BS -m experiments.places.verify
python -BS -m experiments.places.replay --out runs/places
python -BS -m unittest -v tests.test_places_replay tests.test_anchor_delivery
python -BS -m unittest -v tests.test_world_decision tests.test_world_decision_browser tests.test_world_review_docs tests.test_world_tables
python -BS -m tools.world.audit
python -B -m tools.world.check_tables --out runs/table-ui
python -B -m tools.world.check_decision --out runs/review-ui
python -B -m tools.world.check_guide
python -B -m tools.ci_suite --workers 3
~~~

Node is needed for the browser parity tests. The three interactive checks use Playwright and a sandboxed Chromium. They exercise generated offline and hosted pages locally. Recheck the historical downloads with `python -BS -m tools.check_history ../downloads`. For development without model dependencies, `--archive-only` lists every deferred test. It is also available on `tools.public_release`. For a final release use the full suite and the independent package checks. Replaying a journal never adds a new observation. The [operator notes](experiments/places/OPERATOR.md) preserve the procedure at registration. Use a separate working directory and distinct identification for any independent run.

## 1.6.0 · Prompt comparisons and recorded evidence

From a clean source checkout use Python 3.10+ and new output directories. The core and the archived evidence checks require only the standard library. Node enables the cross-engine tests. The browser checks require Playwright and Chromium. Tests of the local clients use isolated loopback fixtures, never a downloaded model. A separate [local walkthrough](docs/prompt-trials.md) requires an installed model.

~~~sh
python -BS -m experiments.anchor.retrospective
python -BS -m experiments.anchor.interrupted
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m experiments.anchor.tables
python -BS -m unittest -v experiments.anchor.test_plan experiments.anchor.series2.test_plan experiments.anchor.test_interrupted experiments.anchor.test_audit experiments.anchor.test_results experiments.anchor.test_ui
python -BS -m unittest -v tests.test_prompt_trial tests.test_world_trial_browser tests.test_trial_program tests.test_world_local tests.test_anchor_delivery
python -BS -m tools.world.page
git diff --exit-code -- Veritas-Languages.html
python -BS -m tools.world.audit
python -BS -m tools.check_history ../downloads
python -B -m tools.world.check_guide
python -B -m tools.world.check_ui --page Veritas-Languages.html --out runs/language-ui
python -B -m tools.world.check_ui --hosted --out runs/hosted-ui
python -B -m tools.ci_suite --workers 2
~~~

Always check the recorded replies against the [second registration](experiments/anchor/series2/PROTOCOL.md) for all 360 matched pairs. Verify the [interrupted first registration](experiments/anchor/PROTOCOL.md) separately, including the unresolved start and all original prefixes. Keep routing tickets outside the model prompt. Test failures, wrong-ID responses and invalid replacements explicitly. The UI must reproduce each side’s prompt digest and individual verdict, in addition to the counts. Private exports use the original session. A new failure subset contains the selected input rows, instructions and evaluation controls with no previous replies. Keep native collection and first-attempt journals outside the checkout unless they belong to the approved public study.

For the release bundle, follow [the build procedure](CONTRIBUTING.md#build-the-download-locally). Run `python -B -m tools.check_delivery ../Veritas-1.6.0` against the extracted full archive, then recheck its **developer/** copy of the study. Use the clean 0.3.0 binaries and preserve previous releases. The builder validates the wheel against the source before giving the ZIP entries a fixed order, timestamp and regular-file mode. With the same tool versions and Git commit, compare the five files from two clean builds under different file creation masks. Keep the actual output directories private.

## 1.5.0 · Five readers, matched stability tests and citation checks

From a clean source checkout use Python 3.10+ and an empty output directory. The standard library covers the workspace. Node enables the cross-engine tests. The last three commands require Playwright and a local sandboxed Chrome or Chromium.

~~~sh
python -BS -m tools.world.page
git diff --exit-code -- Veritas-Languages.html
python -BS -m tools.world.audit
python -BS -m unittest -v tests.test_readme_languages tests.test_world_languages tests.test_world_portable tests.test_world_results tests.test_world_audit tests.test_world_package tests.test_world_page tests.test_world_recording
python -BS -m unittest -v tests.test_world_guided tests.test_world_robust tests.test_world_indicators tests.test_ci_suite
python -BS -m unittest -v experiments.relay.test_plan experiments.relay.test_audit experiments.relay.test_results tests.test_relay_delivery
python -BS -m experiments.relay.verify --out runs/relay
python -BS -m tools.check_history ../downloads
python -B -m tools.world.check_guide
python -B -m tools.world.check_ui --page Veritas-Languages.html --out runs/language-ui
python -B -m tools.check_delivery ../Veritas-1.5.0
~~~

The guided test compares the Python and JavaScript engines on the same captured bytes. Exercise the four variants, all five output positions, default report redaction, explicit history saves, denied storage reads, quota errors, export and restore. Walk all 96 Relay-48 links and compare the visible wording, source order, first outputs and verdicts with the verified records. Verify the downloadable HTML and its hosted counterpart separately. Update both pins in **docs/downloads.md** and only the new entry in **tools/verify_release.py** when the reviewed page changes.

The [Relay-48 review](experiments/relay/RESULTS.md) must reproduce all 480 receipt-backed first replies, every per-prompt result and both sets of charts. Validate the original plan, manifests and report digests before rebuilding the demo. Check the English and Czech reproduction commands in fresh directories. For original inputs, keep the prompt-only reader folder separate from captures, scores, tests and answer keys. New measurements need their own identity.

Use a local copy of the twelve previous stable version directories for the history check. Run the delivery check on a verified extraction of the new full ZIP. For the small download, run `python -IBS tools/verify_release.py runs/dist --only languages` from trusted source. The app bytes must match across source, small ZIP and full ZIP. Check the sample packet and review its prompts before updating the approved digests. Retain the original case IDs, selector values, units and response files when reviewing earlier studies.

The README suite checks every language link against the catalog and both lead examples against the source rows and recorded responses. Check translated prose with a speaker of the relevant language. The [review instructions](CONTRIBUTING.md#review-a-translation) describe how to report changes.

## Run the complete test suite

Use `python -B -m tools.ci_suite --workers 2` from the repository root or `python -B -m unittest discover -v` for one process. The former groups entire modules and checks the ordered test IDs again in each process. Any import error, changed inventory, incomplete group or failed test fails the command. The estimates in **tools/ci_suite.py** only affect scheduling.

The browser test serves the two trusted page builds from memory with external requests blocked. It uses rule outputs, malformed input and a timeout to exercise the UI. It checks all 14 languages at two screen widths, resumes a private file, compares aligned runs, reopens reports without scripts, renders PDF and checks both recorded comparisons. The host print dialog and user devices still need manual assessment.

On version branches the package job checks two pinned original files, rebuilds all four downloads and verifies a fresh extraction. Its temporary review artifact contains the downloads and their manifest. Publication remains a separate operation. Check the exact source SHA and all jobs before promotion.

## Reproduce a recorded answer

Run `python -BS -m experiments.constrained.verify` to recheck the plan, both journals, all 96 attempts and all four result files. For the separate [Qwen2.5 study](experiments/matched/README.md), run `python -BS -m experiments.matched.verify` to check the other 96 attempts and five result files. Then run `python -BS -m unittest -v experiments.matched.test_results tests.test_world_recording tests.test_replay_case`. The page builder looks up the original request by case, joins replies by the shuffled request ID and verifies the prompt and journal hashes. It refuses to build from a modified result file. The interface scores the original output again and checks the verdict against the recorded one.

Open [the Czech recording](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#en) or [the English recording](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s10&model=smol#en). The fragment selects the UI language. A different case, language button, measurement, exclusion or decision type changes the prompt. The model selector keeps the request fixed. The data are public and include the keys, so give a reader only the copied prompt. The original run used JSON grammar constraints. A manual chat trial has its own conditions.

Both browser checks verify the complete archive grid against the original transcripts. They exercise the original four pressure examples and local grading in 14 languages at two widths. The navigation check gives each question a distinct draft, then checks the exact prompt, focus and draft across all 336 single-filter changes. During rapid navigation the address bar can lag by a fraction of a second. The explicit copy link always uses the current public question. Also check that an edit clears the grade, a pasted response cannot enter the issue link and copying still works manually when clipboard access fails. Run the independent translation review on the replay labels as well.

For an end-to-end example using only the standard library, [check the three water-level cases](docs/replay-case.md). Run the following in a source checkout or the full ZIP’s **developer/** directory.

~~~sh
python -BS -m unittest -v tests.test_replay_case
python -BS -m tools.world.replay_case prompt s15 --out question.txt
python -BS -m tools.world.replay_case first s15 qwen --out first.txt
python -BS -m tools.world.replay_case score s15 first.txt
~~~

## GitHub Pages

The hosted demo adds a [single-reply check](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#en), [published studies](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#en), local result cards and optional GitHub links. Replace the language fragment with any of the 14 supported codes. Generate the hosted page at an unused path.

~~~sh
python -BS -m tools.world.page
git diff --exit-code -- Veritas-Languages.html
python -BS -m tools.world.page --hosted index.html
python -BS -m tools.world.replay
python -BS -m tools.world.results_page
python -BS -m unittest -v tests.test_world_demo tests.test_world_page tests.test_readme_languages
python -B -m tools.world.check_ui --hosted --page index.html --out runs/hosted-ui
python -BS -c "from hashlib import sha256; from pathlib import Path; print(sha256(Path('index.html').read_bytes()).hexdigest())"
~~~

Compare both builds with the [download checksums](docs/downloads.md). Only the hosted `index.html` and the existing `.nojekyll` belong on `gh-pages`. Preserve the offline release and its checksums.

The single-reply check copies one exact sample request and passes the unedited output through the regular response parser. The local browser checks exercise the clipboard fallback, both card types, the public issue link, the model tables and language switching at two sizes. Clipboard writes and native file sharing use in-memory test doubles. These checks never submit an issue or send a file. Real share destinations depend on the browser and operating system.

`tools/world/board.py` reads only the listed paired reports. It checks the packet, reference and plan digests, the compared settings, denominators and links to the original replies when published. Keep decoding methods separate. The model table uses counts and source paths. The separate replay embeds 48 requests, their keys and the matching first replies. An independent pass reconstructs the two selectors and any excluded row from the actual prompt text. Verify each new study against its original attempts before adding it. Use `python -BS -m tools.world.results_page --write` to update the [English](docs/model-results.md) and [Czech](docs/model-results.cs.md) tables for readers without JavaScript.

The ten-second README illustration uses the two published Districts replies to the Czech question that explicitly excludes Cheb. Run `python -BS -m tools.world.replay --write` after changing its captions. An embedded SVG may miss the reader's motion preference. Each guide uses `<picture>` to select the animation only when the page matches `prefers-reduced-motion: no-preference`. The default image is the final verdict with all animation rules removed. Check the image selected by the rendered guide in both modes. Watch the full ten seconds because the animation first changes after 1.5 seconds.

## 1.0.0 · Offline studies and backward compatibility

Check the [release contract](docs/compatibility.md) with `python -BS -m unittest -v tests.test_first_steps tests.test_clean_distribution tests.test_return_check tests.test_history`. Run `python -BS -m tools.check_history ../downloads` with a local copy of the seven earlier stable download directories. It verifies all three artifacts per release against retained manifest digests and compares embedded predictions, recalculated verdicts and summaries using the original input suites. Keep this optional cross-release test separate from ordinary source-only tests.

Regenerate both tutorial pages with `python -BS -m tools.first_steps`. Review the rendered pages and the exact options before updating their digests in `tools/verify_release.py`. With Playwright and local Chromium, `python -B -m tools.check_first_steps` checks all 54 response paths and both script-free pages. From this checkout run `python -B -m tools.check_delivery ../Veritas-1.0.0` against a matching trusted extraction. This test fulfills only synthetic, in-memory requests in an offline context. It checks language selection, malformed CSV rejection, CSV import, private JSON export, Python rescoring and restoration in a fresh page.

Exercise the [two-reader workflow](docs/lab.md) with `python -BS -m unittest -v tests.test_lab`. Use a new directory for the documented pause, resume and recheck sequence. Compare a clean launch from the extracted ZIP with `python -BS -m tools.lab` in the matching checkout. The practice session records real UTC dates. Compare output digests within one session and preserve the original responses when testing recovery. Never distribute a Lab project or result as a reader assignment. With Playwright and local Chromium, run `python -B -m tools.check_lab_pages` for both overviews, pair selectors and the original-reply filters.

Verify [input reuse](docs/overlap.md) with `python -BS -m unittest -v tests.test_packet_overlap tests.test_overlap_delivery`. Run `python -BS -m tools.packet_rehearsal --out runs/reuse` for two controlled copies. From the extracted **developer** folder use `python -BS -m tools.packet_catalog --release ../explore/reader-tasks --out runs/catalog`. Compare both output files with **../overlap/**. The checker uses only the reader packets and the public request digests. Keep the evaluator’s separate checks for absent selectors.

The [paired comparison](docs/paired-review.md) is verified by `python -BS -m unittest -v tests.test_compare_pairs tests.test_reader_language_pairs` and the optional offline browser test `python -B -m tools.check_pair_pages` with local Playwright and Chromium.

Run `python -BS -m experiments.values.verify --out runs/values-check` for the public Values-96 exercise. Add `--inference` with NumPy 2.3.5 and drop the Python `-S` flag to regenerate both sets of replies in isolated directories. Keep the two scripted controls separate from the local model records. Check a trusted build with `python -B -m experiments.values.check_browser --folder ../Veritas-1.0.0/explore` using local Playwright and Chromium.

Run `python -BS -m tools.queue_demo` to recreate both [review orders](docs/queue.md) from the archived replies. The release includes the separately verified, key-free application and both language guides. Add modules to the explicit allowlist only after checking the original engine reconstruction.

Run `python -B -m tools.public_release --baseline ../frozen --out runs/dist` in a clean checkout after [preparing the two 0.3.0 inputs](docs/research.md#build-from-source). The release is built from a single Git commit. The toolkit produces 1.0.0 dashboard reports and can recover every supported report from 0.2.0 through 0.9.0. Study plans, assignments, sessions and study reports use `STUDY_VERSION`. The distribution and dashboard use `__version__`. The builder checks the original study sources against the pinned ZIP after accounting for the version fields, dashboard compatibility list, localized dialog links and the two JUnit output calls. Those calls write UTF-8 bytes directly to keep the archived line endings identical on Windows and Linux. Both original modules must still match their pinned source hashes. A future scoring change requires a new study version and separate evidence.

Run `python -BS -m tools.recheck` to verify the whole research supplement without optional packages. Use `--collection` inside the extracted ZIP's **developer** folder to compare all 200 outputs with the delivered files. The [reproduction guide](docs/research.md#verify-a-trusted-extraction) explains the receipt, how to verify the manifest separately and when to use `--inference`. The test suite also rebuilds the evidence and checks a digest recorded from a separate extraction. Review individual changes before accepting an updated digest.

For [Names](experiments/names/README.md), run `python -BS -m unittest experiments.names.test_names experiments.names.test_page tests.test_names_review`. The offline browser test uses `python -B -m experiments.names.check_browser --file docs/demo/Names.html` with local Playwright and Chromium. It checks both interface languages, the exact 240 prompts, the first 960 replies including controls and both downloads.

For [Beroun](experiments/cells/README.md) and [Placement](experiments/placement/README.md) run `python -BS -m unittest experiments.cells.test_cells experiments.placement.test_placement experiments.placement.test_page`. The optional Node check reconstructs the exact prompts and independently grades 4,032 stored replies. To exercise both languages, generate a fresh Czech page with `python -BS -m experiments.placement.page --out runs/Beroun.cs.html`, then use `python -B -m experiments.placement.check_browser --file runs/Beroun.cs.html` with local Playwright and Chromium.

The [citation sensitivity audit](docs/criteria.md) is retrospective. Run `python -BS -m experiments.criteria --out runs/criteria` to replay the eight archived reader pairs and verify the corresponding diagrams. The results are separate from the 200 files reconstructed by **tools.recheck**. Full archive and private workflow checks live in **tests/test_compare_checks.py** and **tests/test_fresh_study.py**.

Run `python -BS -m unittest tests.test_key_review tests.test_key_sheet` for the [offline review sheet](docs/key-review.md). Tests reconstruct labels only as fixtures. Node checks resume, export and the private parser on 548 requests. The ZIP includes a practice form built directly from the Signal-48 packet. It is separate from the archived model results.

To check the [matched tables and word-order follow-up](docs/filters.md), run `python -BS -m unittest experiments.filters.test_page tests.test_filtered_tables`. Node.js, when available, reconstructs the exact bytes of all 2,268 prompts, checks every displayed pair and independently verifies agreement with the recorded counts. The two studies add 4,536 neural replies and 3,024 deterministic controls. The original Filters registration predates Order. Preserve both sets of pinned records.

Reconstruct [Districts-576](experiments/districts/README.md) and [Signal-48](experiments/signal48/README.md) separately. These checks require no model download. Keep their original records and the frozen wheel intact. For an inference replay use the pinned environment described with each experiment.

~~~sh
python -BS -m experiments.signal48.verify --out runs/signal-check
python -BS -m experiments.districts.verify --out runs/district-check
python -B -m unittest discover -s experiments -t . -v
~~~

Standard discovery from the repository root includes the research tests. The last command above runs them in isolation. Archive checks work without extra libraries. Numerical model checks skip when NumPy is unavailable. The JavaScript parity test skips when Node is unavailable. The GGUF tests check the operator and Signal-48 aggregates and [rescore the 20 public Qwen3 replies](experiments/gguf/corrections.md#recheck-without-a-model) without running either external model.

The [shared error audit](docs/agreement.md) pins a keyless comparison of six historical pairs. The [row removal follow-up](docs/omission.md) adds two modified public prompts per retained number. These commands require no site packages or credentials.

~~~sh
python -BS -m experiments.agreement.verify --out runs/agree
python -BS -m experiments.agreement.page --replay runs/agree --lang en --out runs/Agreement.html
python -IBS experiments/omission/audit_inputs.py
python -BS -m experiments.omission.verify --out runs/omissions
python -BS -m unittest tests.test_agreement tests.test_omission tests.test_research
~~~

Compare the page with **docs/demo/Agreement.html**. An inference replay of the omission probes requires the original NumPy setup and **--inference**. The local replay checks the original decisions and each modified-table response separately. The one-ID rule needs no extra probes.

## Offline companion to 0.3.0

Start with the [complete collection](docs/collection.md), [citation audit](docs/citations.md) and [assignment walkthrough](docs/assignments.md). The companion keeps the benchmark package and all stored evidence unchanged. The two reader-only ZIPs build with `python -BS -m tools.package_operator --out runs/kits`. A fresh rehearsal runs under `python -BS -m tools.assignment_demo` in the extracted demo. Compare both submission files against a trusted evaluator. New measurements belong in separate runs.

## 0.3.0

Run **python -BS -m tools.portable --include-files --out runs/demo** from a clean source tree. Open **runs/demo/index.html** to follow both example questions, inspect the twelve rows in each table and choose a task. The English example is request `q-82d2bc99f590860184f7c866` and the Czech example is `q-8deba411817802fbe8958f97`. Both are the **replacement** wording. The Czech query used a different wording in the original 864-request study.

We checked both quotations against the actual reader ZIP, the two first replies against the saved decision tree outputs, and all 24 source rows against the tables and input prompts. The index has 13 links per language, including two language links. We checked the destinations and tested rejection of missing, replaced and duplicate links. The six reports remain separate from the five reader tasks.

On Linux, CPython 3.12.14 passed all 446 tests including all 441 from rc7. With site packages disabled, 3.12.14 and 3.13.5 each passed 421 tests and skipped 25 optional checks. Both built identical portable HTML. An extracted Python source distribution passed 127 targeted tests, reproduced the four public studies and had no unresolved links among 426 relative documentation links. Restoring the four rc7 starter reports preserved all scores and the 12 original prediction files. The browser checks used a simulated DOM with Node.js 24.22.3. These local checks do not establish other operating systems, real browser layout, download clicks, anonymous availability or hosted CI results.

## 0.3.0rc7

The first rc7 build rejected rc6 reports and still bundled the rc6 starter page. We reproduced both failures, restored the missing version and rebuilt the page. A regression test now checks every compatible change log entry since 0.2.0. Restoring four genuine rc6 reports preserved all scores and all 12 original prediction files byte for byte.

We ran both [English](docs/python-reader.md) and [Czech](docs/python-reader.cs.md) collection examples on Linux with CPython 3.12.14 and 3.13.5. They gave the same 80 records after a pause, a simulated interruption with recovery and a normal run. With the new Python interface, both frozen classifiers reproduced all 13,408 archived responses across four overlapping public studies. These checks used no external model or paid service.

CPython 3.12.14 passed all 441 tests, including the 420 from rc6. Without site packages, 3.12.14 and 3.13.5 each passed 416 and skipped 25 optional checks. The portable HTML was identical across these interpreters. The Python source archive passed 115 targeted tests and reproduced the four studies. Node.js verified 5,184 visible prompts and 10,368 replies in the bilingual review using a simulated DOM. These checks leave browser layout, device downloads and hosted CI unverified.

## 0.3.0rc6

The [Czech pilot](docs/territories.md) uses 16 rows from two Czech Statistical Office publications. We checked the projected totals, ages, codes and names against the two page images and their text layers. A second implementation rebuilt the 80 prompts and answer keys from the selected data. It agreed on all 160 first-attempt verdicts. Repeated inference with the two archived classifiers matched every original response byte for byte. Neither a generative model nor a paid service was used for these measurements.

On Linux, CPython 3.12.14 passed 420 tests, retaining all 396 tests from rc5. Without site packages, CPython 3.12.14 and 3.13.5 each passed 395 tests and skipped 25 optional checks. Both produced the same portable HTML. Restoring rc5 preserved all four scores and all twelve original prediction files. An extracted Python source archive passed 95 targeted tests and reproduced all four studies. We ran the five example commands in each language of the pilot guide.

We checked all 7,204 records in the five task ZIPs against the corresponding downloads inside the portable HTML. They contain 6,340 distinct prompts and 5,860 different question texts. The 864 Depots prompts occur in the wording study too. The Czech pilot page contained the same 640 row instances, reader inputs and first responses as the checked data. The XML report recorded all 60 reader errors and the separate check detected an altered XML fixture. Node exercised all four table views and translation round trips in both interface languages. These simulated checks leave device layout, browser download clicks, public availability and hosted CI unverified.

## 0.3.0rc5

The [six-table study](docs/tables.md) kept both fitted classifiers and their decoder fixed. The original plan and first attempts were recorded with rc4. The independent standard-library calculation recovered all 576 requests from CSV. Repeating both readers on the now public data reproduced all 1,152 raw replies. The public plan example gave the same case verdicts. Versions and exposure declarations distinguish this replay from the original experiment.

On Linux, CPython 3.12.14 passed 396 tests including all 368 from rc4. With site packages disabled, both 3.12.14 and 3.13.5 passed 371 and skipped 25 optional tests. Restoring the four rc4 reports preserved their scores and all 12 prediction files. The extracted Python source distribution passed 72 targeted tests, all three study reproductions and the portable page build.

Each Python version generated the same combined HTML. We matched all four reader downloads to their packet files, verified all 7,124 records and found 864 identical requests shared by Depots and the wording study. A separate comparison checked every table review question, all 4,608 displayed rows and both sets of decisions and citations against the evidence. Node.js exercised 1,152 table changes and translation round trips in a simulated DOM. These checks do not establish browser layout, mobile behavior, anonymous downloads or hosted CI status.

## 0.3.0rc4

We used temporary copies of genuine rule outputs to test a false **unseen** declaration. On rc3, planning and contribution review rejected it, but **study check**, **study score** and **study explain** accepted all 500 public prompts without a plan. All five now reject it. Additional controls cover Czech names written with decomposed accents and a public question reused with different annotations and rows. The [overlap check](docs/plans.md) can flag known reuse. It cannot establish the provenance of a new run.

On Linux, CPython 3.12.14 passed 368 tests, including all 357 from rc3. Without site packages, 3.12.14 and 3.13.5 each passed 343 and skipped 25 optional tests. Both produced byte-identical portable pages and comparison files. A fresh extraction of the Python source archive passed 45 targeted tests and reproduced both classifier experiments and the portable page. All 12 rc3 prediction files and the scores in four starter reports matched.

We checked 5,184 prompts, 10,368 replies and their verdicts against the original records. Node.js exercised the bilingual comparison, single-reader review, public rules and all four change filters in a simulated DOM. Browser layout, mobile downloads and hosted CI for this candidate remain unverified.

## 0.3.0rc3

On Linux, CPython 3.12.14 passed all 357 tests including the 350 from rc2. Without site packages CPython 3.12.14 and 3.13.5 each passed 332 and skipped 25 optional tests. Both versions produced identical portable pages and identical files for the planned six-wording comparison with **--html**. We recovered all 12 prediction files and all scores from the four rc2 starter reports. Both classifier replays, the portable page build and 34 targeted tests passed in a clean Python source archive.

For the [bilingual review](docs/explain.md#review-in-a-browser), a separate CSV and JSON check matched every question, cited row, requested selector, decision and reply for all 5,184 requests. In a simulated DOM we checked 10,368 views of the comparison, another 10,368 of a single contribution and 1,000 views of the public development rules. Every request ID in all four change filters matched **changes.json**. To repeat the controls check on trusted, locally generated output, add **--html** to the [CI example](docs/study-checks.md#reproduce-a-failing-ci-check) and run **node tests/review.cjs path/to/changes.json < path/to/review.html** in a shell that supports input redirection.

Node.js 24 also exercised 6,936 combined, 3,000 starter and 8,328 extended views. These tests check the data and interactions. Browser layout, download clicks and mobile file handling need separate verification.

## 0.3.0rc2

On Linux, CPython 3.12.14 passed all 350 tests, including all 344 from rc1. With site packages disabled, CPython 3.12.14 and 3.13.5 each passed 325 and skipped 25 optional tests. The two portable pages matched byte for byte. Node.js 24 exercised 6,936 combined, 3,000 starter and 8,328 extended case views in a simulated DOM. Browser layout, download clicks and mobile file handling still need a separate check. Restoring all four rc1 starter reports preserved the 12 prediction files and every score.

The [case explanations](docs/explain.md) matched the original table rows, prompts, raw replies and archived verdicts across 864 groups, 5,184 requests and 10,368 classifier outputs. We checked text and JSON in both interface languages. The two saved comparison plans reproduced the public rule scores and every archived classifier reply. These are local reproductions on public data. Both classifier replays, the portable page build and 27 focused tests also passed in a fresh extraction of the Python source distribution.

## 0.3.0rc1

On Linux with CPython 3.12.14 all 344 tests passed, including every dev17 test. Without site packages CPython 3.12.14 and 3.13.5 each passed 319 and skipped 25 optional tests. Both built identical portable pages. Node.js 24 exercised 6,936 combined, 3,000 starter and 8,328 extended case views in a simulated DOM. This does not check browser layout, real download clicks or mobile file handling. The four dev17 reports restored all 12 prediction files byte for byte and retained every score.

Both study replay commands failed in a separately built dev17 Python source distribution. Its first missing input was **examples/study/depots/CASES.sha256**. The full Veritas ZIP had all the inputs. The corrected manifest restores all 11 missing project files. In a fresh extraction of the candidate Python source distribution, both replays, 27 focused tests and the combined page build passed. The [download verifier](docs/downloads.md) checked the 20 files kept locally for dev10 through dev17 and the three trial build files. No remote availability check is implied.

The Czech and English introduction examples are checked against the archived question text, decision and cited source rows. For the classifier replay we verified a recorded six-wording plan, regenerated all 10,368 replies and matched every archived case verdict. The repeated public experiment uses the same frozen weights and data.

## 0.3.0.dev17

On Linux, CPython 3.12.14 passed all 335 tests including the 325 from dev16. With site packages disabled CPython 3.12.14 and 3.13.5 each passed 310 and skipped 25 optional tests. Their portable HTML files matched byte for byte. Node.js 24 checked 6,936 combined, 3,000 starter and 8,328 extended case views in a simulated DOM. Real browser layout and download clicks remain unverified for this version. Restoring all four dev16 starter reports recovered all 12 prediction files and every score. Only the version and presentation labels differed.

The [planning exercise](docs/plans.md) checked a separately saved digest, reproduced 162 and 213 passes out of 500 and rejected reversed readers before writing scores. Tests change the hidden selector and answer separately while preserving every visible prompt. Both changes invalidate the plan. A second plan fixed the reader order, six wordings and development checks before a public replay of both frozen classifiers. All 10,368 replies matched the archive. Neither local exercise establishes an external timestamp or an independent evaluation.

## 0.3.0.dev16

Linux and CPython 3.12.14 passed 325 tests, retaining all 313 from dev15. With site packages disabled CPython 3.12.14 and 3.13.5 each passed 300 and skipped 25 optional tests. The portable page and standalone JSON audit output were byte-identical across these interpreters on this host. Node.js 24 checked 6,936 combined, 3,000 starter and 8,328 extended case views in a simulated DOM. Browser layout and actual download clicks still need verification.

The isolated checker recomputed 27 counts for each reader, overall and per language, using plain CSV and the original replies. It rejected a changed table value, a changed Czech pass count, substituted replies and an altered histogram. Running the two CI checks on the original wording submissions produced 77 new unsupported replies and 70 newly affected queries. Reversing the runs gave 197 and 0. Every failed test ID matched the corresponding changes list and case verdicts. Recovered all four dev15 starter reports, preserving the twelve prediction files, and verified the one deliberately introduced disagreement among 30 translated pairs in the revision exercise.

## 0.3.0.dev15

Linux and CPython 3.12.14 passed 313 tests, including all 301 from dev14. With site packages disabled, CPython 3.12.14 and 3.13.5 each passed 288 and skipped 25 optional tests. Both interpreters produced byte-identical Veritas.html on this host. Node.js 24 exercised 6,936 combined, 3,456 wording, 3,000 starter and 8,328 extended case views in a simulated DOM. The tests compare every wording card with its raw output and verify the three embedded task archives. Browser layout and actual download clicks for this version still need testing.

The [wording replay](docs/wordings.md#reproduce-both-readers) reproduced all 10,368 recorded replies, including the 1,728 original replies. Running **study score --require-wordings 6** separately wrote the same five score files. Both two-file submissions matched after collection from raw JSONL. The data-only reviewer verified both classifiers without running them. Requesting groups of five rejected all 864 groups of six before writing a packet. All 12 earlier prediction files still match byte for byte. The four earlier reports differ only in version.

## 0.3.0.dev14

Linux and CPython 3.12.14 passed all 301 tests, retaining the 281 dev13 tests. With site packages disabled both CPython 3.12.14 and 3.13.5 passed 276 and skipped 25 optional tests. The portable HTML matched byte for byte between these interpreters on this machine. Node.js 24 checked 6,936 views in the combined report, 3,000 in the starter and 8,328 in the extended replay. These tests simulate the DOM. Real browser layout and download behavior for the combined viewer still need verification.

The local file reader stopped after 147 of 500 replies and resumed with the remaining 353. Both submission files matched a single uninterrupted rule run. Tests also interrupt a pending request and verify that resuming cannot silently retry it. The review tool reproduced the original counts and recognized byte-identical public replications of both classifiers. The 12 earlier prediction files and all four historical report payloads are unchanged apart from report versions.

## 0.3.0.dev13

On Linux, CPython 3.12.14 passed 281 tests with the optional readers and training libraries. CPython 3.12.14 and 3.13.5 each passed 256 tests with 25 skips without site packages. All 247 dev12 tests remain in the suite. The 12 historical prediction files matched byte for byte, and four report JSON files matched apart from the version. Node.js 24 checked 3,000 starter, 8,328 extended and 3,456 study views in a simulated DOM. Browser layout for this revision still needs a separate check.

The complete output directories of **python -BS -m tools.reproduce_study --rerun --out runs/study** matched across both Python versions on the same source. All 1,728 replies matched the archived bytes. A separate standard-library calculation from the staged prompts, CSVs, query annotations and raw replies checked 18 aggregate counts per classifier and the four paired changes. This was a project cross-check, with no independent external review. See [the study](docs/study.md) for the limits and [the contributor guide](CONTRIBUTING.md) for the release checks.

## 0.3.0.dev12

Linux and Python 3.12.14 passed 247 tests with both optional readers, or 223 with 24 skips using only the standard library and Node.js. The 12 original predictions matched byte for byte and the four JSON reports matched except for the version. Node.js 24 checked 3,000 views in the starter and 8,328 in the extended replay, including the bilingual CSV controls in a simulated DOM. This revision has no separate browser layout check.

The largest **tools.recovery_demo --paired** exercise interrupted a local lookup rule after 40,002 and 50,001 of 60,000 replies. The recovered 234 batches and six scoring files matched the uninterrupted run byte for byte. Its 30,000 CS/EN matches comprised 10,000 answers, 10,000 conflicts and 10,000 missing terms. The original **--lang both** matched 20,000 queries on the same rows. Its 20,000 localized missing-term questions remained unmatched as expected.

On this machine, three runs of **check --require-full-pairing** on the same 60,000 cases took a median of 10.69 seconds before and 5.62 seconds after changing the literal search. These timings include interpreter startup. They describe one environment and provide no general speed guarantee.

## 0.3.0.dev11

On Linux, Python 3.12.14 passed 236 tests with both optional readers and 213 with 23 skips without site packages. All 12 fixed predictions matched the dev10 snapshot byte for byte. The four report JSON files matched after removing only the version field. The seven-suite replay passed 8,328 simulated case views with Node.js 24. The two examples in CS-EN.html passed 480 views.

The revision check found one new price difference, one resolved difference and five persistent differences despite identical scores. The JUnit export had one failure among 30 candidate pair tests. Reversing the comparison in offline Chromium changed the selected new disagreement from C19 to A12. Checks at seven widths from 320 to 1280 CSS pixels verified that changing the displayed baseline keeps the download relative to run 1. Physical devices and other engines remain untested.

## 0.3.0.dev10

The starting snapshot passed all 217 tests on Linux with Python 3.12.14, pdfplumber 0.11.9 and openpyxl 3.1.5. After adding bilingual coverage all 228 tests passed. The standard-library run passed 205 with 23 skips. The 12 prediction files and four report JSON files from the fixed suites matched the starting snapshot byte for byte. PDF extraction matched all five tables. [CI for the implementation](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/51702803084) also passed on Linux with Python 3.10 and 3.12 and Windows with Python 3.13.

Node.js 24 exercised 3,000 case views in the standard page, 8,328 in the seven-suite replay and 240 in the separate language exercise. The recovery example matched 48 batches and five scoring files. In the language example, the deliberate consistency failure produced 60 JUnit tests and six failures with exit status 1.

The optional browser check ran offline in Chromium 156 at 320, 390, 768, 840, 841, 1024 and 1280 CSS pixels. It checked switching suites, filtering to c017, expanding evidence, navigating both sides of each kind of difference and downloading the same counts as Python. It loaded trusted HTML in memory. This test does not cover physical phones, OS file handlers or other browser engines.

## 0.3.0.dev9

Windows checks passed on Python 3.10, 3.12 and 3.13. Of 217 tests, the two filesystem checks skipped on 3.12 with the optional readers and 25 skipped on each core-only interpreter. All three builds reproduced START.html. The extended seven-suite page passed 8,328 case inspections in a simulated DOM using Node.js 22.

The authored exercise includes 24 answer–conflict pairs and 12 missing-term questions, equally divided between Czech and English. The ID-only and two-field rules scored 26/60 and 38/60 on plain text, or 32/60 and 60/60 on structured input. The CLI verified 60 one-question chat prompts. A local browser preview showed both text scores, found the extended label “Rodina Extra” and fit a 320-pixel viewport. These public examples were written for development. They provide no independent model evaluation.

## 0.3.0.dev8

On Windows, 207 of 209 tests passed on Python 3.12 with the optional readers. The two filesystem tests skipped. Core Python 3.10 and 3.13 passed 185 with 24 skips. All three builds reproduced START.html. The Excel and CSV exercises generated identical HTML. Node.js 22 compared every prompt byte with Python across the four fixed suites and the two-month exercise in both tracks and both instruction languages.

The local browser preview at 320 pixels accepted one fenced response, rejected an overlapping import, accepted 119 more, undid the file import, and retained the first answer after closing and reopening the dialog. Importing the remaining replies again gave the same 120/120 as the offline two-field rule. The saved first TXT and partial JSONL matched Python. These are local workflow checks using deterministic replies. No external model was tested. The clipboard fallback was checked in a simulated DOM.

## 0.3.0.dev7

On Windows, 197 of 199 tests passed on Python 3.12 with the optional readers. The same two filesystem tests skipped. Core-only Python 3.10 and 3.13 passed 175 with 24 skips. All three builds reproduced START.html. Node.js 22 checked the four historical reports and the generated two-month exercise through a Python → browser → Python round trip, including changed stored scores.

The browser rejected a changed reference and recomputed 58/72 from a report claiming 72/72. Saving a generated 18-question suite, reloading the page and reopening that JSON restored the third case and the selected second run at 320 pixels. The command-line restore reproduced all items and changes from that file. These browser checks used a local HTTP preview.

## 0.3.0.dev6

Python 3.12 with the optional readers passed 189 of 191 tests on Windows, with the same two filesystem skips. Core-only Python 3.10 and 3.13 passed 168 with 23 skips each. Replays matched START.html on all three versions. Node.js 22 exercised 8,088 case views and the sample builder.

The browser code produced the same questions, references, IDs and suite digest as Python on 30 valid input combinations. The tests verify each generated ZIP with the Python packet checker. Additional local runs compared 4,998 cases each, using 833 bilingual rows and 1,666 Czech rows.

In the Windows browser, the two CSV files were selected together, reordered and restored. At a 360-pixel viewport, the page and dialog fit without horizontal scrolling. Python verified the downloaded 72-question ZIP. The browser accepted the Python predictions for the January-only rule and reproduced its 58 passes and eight source matches. A duplicate upload was rejected and reselecting a file cleared the message. These checks used a local HTTP preview, without a physical phone.

## 0.3.0.dev5

On Windows, 185 of 187 Python tests passed with both optional readers. The two filesystem tests for FIFOs and symbolic links skipped. Python 3.10 and 3.13 with site packages disabled passed 164 tests and skipped 23. All three builds reproduced START.html. Node.js 22 exercised 8,088 case views across the four published suites and two separate examples.

The price example checks two CSV header orders, Czech column names, decimal commas, independent case IDs and repeated labels. The January-only rule made 14 errors, eight of which matched a different table, including two conflicts. The assigned-month rule made none. These are deterministic rule results. On the original 500 questions, 18 have alternative rows and none of the 12 historical runs has a failed answer satisfying the diagnostic.

In the browser, the eight matches remained selected when switching languages. At a 320-pixel viewport, the changed currency, source label and evidence fit without horizontal page scrolling. An overlapping submission produced a file and line number. Changing the selection now clears the message and cancels outstanding reads.

## 0.3.0.dev4

This preview includes the earlier 0.3 development work. See the [usage guide](docs/usage.md) for all commands and [contributor checks](CONTRIBUTING.md) to reproduce them. The 500 fixed questions and the recorded assistant responses remain unchanged.

Local checks on Windows used Python 3.10, 3.12 and 3.13, Node.js 22 and 24, openpyxl 3.1.5 and pdfplumber 0.11.9. Of 174 Python tests, 172 passed with optional readers and two skipped because the test environment lacked FIFO and symbolic link support. Core-only runs skipped an additional 20 optional checks. The installed wheel ran outside the checkout with no optional libraries.

- A fresh replay matched START.html on each Python version. All 12 prediction files matched dev3 exactly. Each of the four JSON reports matched the previous evaluated data after ignoring only the version.
- The browser evaluator matched Python on all twelve included runs and 120 seeded variations of the 20 correction cases. Cases with invalid JSON, duplicate keys, missing IDs, long decimals and incompatible predictions are covered separately.
- The 10,000-row train exercise was interrupted after 40,002 and 50,001 of 60,000 replies. All 234 recovered batches and all five score files matched a continuous run. This exercise used local deterministic rules.
- The five-panel demonstration passed 7,800 simulated case inspections. Browser checks on Windows covered file selection, downloads, the decision matrix, reversed baselines and translated controls at narrow and desktop widths. No physical phone was used.

## 0.3.0.dev3

See [working in batches](docs/usage.md#working-in-batches) for packet layout and exit codes. The progress command checks only response format and coverage against the supplied question files. The original source suite is still required for scoring.

Verified on Linux with Python 3.12.16 and Node 24.24.0.

- All 147 Python tests passed with optional dependencies. With site packages disabled, 128 passed and 19 optional tests skipped.
- An isolated installation verified all four suites and scored 48 batches of 25 synthetic questions. The entire result directory, including HTML, JSON, predictions, breakdown and JUnit, matched scoring the two complete files. A separate interrupted run returned 82 of 120 replies and identified all 38 missing cases.
- A clean replay preserved every stored response and score relative to dev1 and dev2. The report version changed. A first comparison of summaries from two different builds stopped at the version field. Comparing CSV and XLSX with the same build gave identical results.
- Tested the optional five-panel view with 7,800 case inspections in the simulated DOM. An older Qt WebEngine exposed missing replaceChildren and Object.hasOwn methods. The rendering code now avoids both, and the simulated DOM checks guard against reintroducing them.
- Checked the local HTML in Qt WebEngine at 390 and 1,260 pixels. A temporary instrumented test page exercised English controls, paging, search and expanded evidence at 320 and 768 pixels. No instrumentation is part of the shipped HTML. This was an offscreen Linux test, with no physical phone or Windows run.

## 0.3.0.dev2

The four recorded suites, their data and their predictions are unchanged. The train example is a synthetic workload generated on demand. See the [change log](CHANGELOG.md) for user-facing changes and [contributor checks](CONTRIBUTING.md) to reproduce them.

Verified locally on Linux with Python 3.12.16 and Node 24.24.0.

- All 119 tests passed with the optional readers installed. With site packages disabled, 100 passed and 19 optional tests skipped.
- An installed wheel verified all 500 cases outside the checkout with no dependencies. The optional reader environment verified five PDFs and imported the train workbook. The core-only environment then exported and scored that imported suite.
- A fresh replay matched START.html. The 12 prediction files matched the previous snapshot byte for byte. Simulated DOM tests covered both interface languages. Visual layout on physical devices remains unverified.
- A separate 10,000-row import exercise produced 60,000 bilingual cases. This is a scale check. Real workbooks must satisfy the [input contract](docs/usage.md#excel-worksheets).
- During validation, a shared-string reader altered a literal ID containing x005F_. Tests now cover both storage forms. Ambiguous escape sequences and numeric values requiring rounding are rejected.

## Next development priorities

Check the report on a physical phone and run the cross-platform CI matrix before a stable release. Keep historical scores reproducible. Keep the optional Excel reader pinned until worksheet XML compatibility has been verified.
