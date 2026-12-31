# Contributing

For a disputed score, start with the suite name, track and case ID. Quote the
relevant words in the question and identify the source rows that justify your
answer. For a software bug, include the smallest command or sequence of clicks
that reproduces it. Use [private reporting](SECURITY.md) for security issues.

## Reproduce a Studio result

For a [development task](experiments/bench20/COLLECTION.md), include the collection ID, task ID,
Studio version and the disputed value, unit, source or tool event. State the expected outcome and why.
For your own data, rebuild the example with fictional cells first. A [redacted report](docs/studio-comparison.md)
can show the failure class. Keep originals, complete traces, journals, private test cases and observer
notes off the issue tracker. An integrity digest alone cannot establish what model ran.

For a [replication](experiments/bench20/REPLICA.md), report the frozen plan hash, settings, hardware,
first attempts and ungraded cases. Separate replays, fresh runs and later corrections. For a first-use
observation, describe the interface obstacle on a clean example and omit all details about the volunteer.

## Comment on a single question

Open [a case with conflicting evidence](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en). Under **Feedback on this question**, choose scoring, translation or navigation. Check the public example, open the GitHub draft and describe one thing that was hard to understand. Any language is welcome. GitHub publishes only after you submit. To keep the example private, use [the offline commands](docs/replay-case.md) instead.

For [Relay-48](experiments/relay/RESULTS.md), open a case in the public demo and copy the address after selecting the question. Include the model letter (A–E), the question language and the case number. For an order or wording change, include both case numbers. You can compare the first replies with the [recorded verdicts](experiments/relay/verdicts.jsonl) without running a model.

For a problem with your own table, reproduce it with fictional rows before sharing. Saved tests can include prompts and replies. History exports include timestamps, series labels and request fingerprints. Keep those files private.

## Report a prompt comparison

For [Places-72](experiments/places/RESULTS.md), pick a public case, such as [a12](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a12#en), and specify the selected model, question language and instruction A or B. Link the original journal line and the expected source rows. Include the SHA-256 printed by `python -BS -m experiments.places.replay`. If a number appears under the wrong question ID, it remains a failed reply. Note whether your observation concerns the strict or visible count.

Open [Anchor-72](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) and select the model, table, question language and case. Copy its public URL. Specify which instruction and field you dispute. A row ID in the question field and the right number with a wrong citation are distinct failures. Include the relevant input row and the expected interpretation.

For an independent [prompt trial](docs/prompt-trials.md), document the exact model and runtime, any format constraint, both instructions, the two packet digests, the combined trial digest, counts for every outcome and any interruptions. Separate a replication from a selected subset of past failures. Never submit private journals, credentials or sensitive rows. A local receipt verifies file consistency and cannot attest to model identity.

For a local check of the results, use the [group review](docs/review.md) or [český návod](docs/review.cs.md). Report how many distinct questions and tables you used, any conflicting changes by subgroup and any failed attempts. Keep private test files on your computer. Even an aggregate report can reveal sensitive counts.

## Review a translation

Choose a language at the top of the [README](README.md) or open [Veritas-Languages.html](Veritas-Languages.html) locally. The full ZIP includes **languages/REVIEW.html** with side-by-side examples. Try the three questions first. Check that the ID, name, unit, missing field and contradiction mean the same thing in the two languages. Pay special attention to Arabic and Urdu numbers, commands and table direction.

For a correction, include the language and region, the file or screen, the original phrase, your proposed wording and how it changes the reader’s interpretation. Give a public example from the sample table. Omit private workspaces, responses, clipboard contents and personal data. Say which parts you reviewed. Structural checks alone cannot establish fluent wording or equivalence.

The translated guides live in **docs/readme/**, with English and Czech at the root. Edit interface labels in **tools/world/interface/** and prompts in **veritas/world/languages/**. The Signal-48 replay uses **tools/world/recording.json** and shared labels from **tools/world/hosted.json**. Check the original question and the explanation separately. Keep all archived prompts and replies intact. The review sheet covers the app, recorded examples and hosted labels with one revision hash per language. Rebuild the page with `python -BS -m tools.world.page`. Follow the [language checks](DEVELOPMENT.md) before proposing a change. Never replace archived prompts or use a changed translation to update a recorded result.

## First contribution

Try [three questions](docs/demo/FirstSteps.html) or the [Czech version](docs/demo/FirstSteps.cs.html) in a browser. For an offline comparison run `python -BS -m tools.lab practice --out runs/first` from the source checkout. Start with an empty destination. Both rules pass all eight ordinary lookups. Find one of the twelve failures of the ID-only rule in **runs/first/result/index.html** and explain which selector fails.

A useful first change could clarify that case, add a regression test for an uncovered edge case or improve a translation. Keep examples small and authorized for public release. For new language tasks document the translators, question pairing, source licenses and review. Keep results separate until the inputs and protocol have been reviewed.

## Contribute a measured result

For a planned two-reader comparison follow the [Lab guide](docs/lab.md) and [return checks](docs/returns.md) ([česky](docs/returns.cs.md)). Keep both operators’ checksums before transfer. Document any missing evidence. Do not commit full project folders, receipts, pending logs or private data.

Before collecting replies, [check for overlapping inputs](docs/overlap.md). Describe the prior packets you checked and which repeats are deliberate. Retain the report checksum. Keep witness IDs private. A clean report alone cannot certify training history.

For comparable public runs, [check for regressions by request](docs/paired-review.md) before sharing totals. Include the input hashes and explain partial language coverage. Keep the evaluator’s files separate from the two submission files.

For a new study, [screen all twelve tasks before collection](docs/fresh-study.md) or follow the [Czech walkthrough](docs/fresh-study.cs.md). For a planned comparison, use the [assignment walkthrough](docs/assignments.md) and [operator guide](docs/operator.md) to check the task and one system definition before collection. The [Czech instructions](docs/assignments.cs.md) run the same example. Share the data-only assignment separately from trusted code. The practice ZIP is a local exercise.

A [review sheet without the key](docs/key-review.md) ([česky](docs/key-review.cs.md)) lets another person check the active terms and supporting rows before collection. Retain the private review file and any identifying information outside the contribution. Describe unresolved items and exposure honestly. Include the review digest only where permitted.

For a Responses batch, [prepare requests or check existing files offline](docs/batch-responses.md). Retain the preparation digest if you used the exporter. Save the input check and import digests separately and run **tools.batch_responses verify** against your private originals before sharing the two submission files. Disclose service failures and keep provider records private.

Try the [single-turn submission guide](docs/submissions.md) or [connect a Python function](docs/python-reader.md) with the offline example first. For an actual run, preserve the first reply to every request, including malformed text and failures. Record the exact model revision and known settings, how the inputs reached it and any prior exposure. Score public replications separately from the [first test of the frozen classifiers](docs/study.md).

Reviewers should use a trusted checkout and the original packet to verify the two submitted data files, **run.json** and **responses.jsonl**. Recompute the summary and inspect failures. No scripts, serialized Python objects, accounts, API access or contributor-supplied score tables are needed. Reject personal data or credentials. Ask the author about missing disclosures before comparing results.

Use the [one-command reviewer](docs/submissions.md#recompute-a-contribution) to recreate a trusted packet and write a receipt. Choose **public-500**, **depots-864**, **wordings-5184**, [**tables-576**](docs/tables.md#verify-it-locally), [**territories-80**](docs/territories.md#review-a-new-submission), [**signal-48**](experiments/signal48/README.md), [**districts-576**](experiments/districts/README.md), [**filters-756** or **order-1512**](docs/filters.md). Include the [municipality credit](experiments/filters/CREDIT.txt) with either of those last two reader packets. Their matched-pair reports are generated automatically. For [**beroun-576**](experiments/cells/README.md) and [**placement-768**](experiments/placement/README.md), include the [Beroun credit](experiments/cells/CREDIT.txt). Placement groups four forms of each direct question. For [**names-240**](experiments/names/README.md), include the [Names credit](experiments/names/CREDIT.txt). The reviewer checks both the label change and the two-table comparison. Add [**--evidence**](docs/submissions.md#check-the-cited-rows) for a breakdown of correct measurements with incorrect sources. Run it from your trusted checkout with the two incoming files stored separately. Keep data-only and code changes in separate pull requests. A flag for identical response bytes can indicate a successful replication.

For two comparable runs, [check how the citation rule affects their difference](docs/criteria.md) ([česky](docs/criteria.cs.md)). Keep the official exact grades and the exploratory counts separate.

To see which failures a judge ignoring citations would accept, add **--fail-on-citation-gap**. The report distinguishes valid replies naming the wrong rows from otherwise correct replies rejected for the citation field alone. [Reproduce the 42 missed errors on Order-1512](docs/filters.md#what-does-an-answer-only-check-miss).

To check the existing study, run **python -BS -m tools.reproduce_study --rerun --out runs/review-study**. Both sets of raw responses must match the archived bytes. Changes to the scoring contract or reader inputs need a separate record. Keep the original materials available for replication.

Check the counts a second way with **python -IBS tools/audit_study.py**. The [standalone checker](docs/audit.md) must remain usable with the four data folders and the Python standard library alone. It does not import the package. The [comparison exercise](docs/study-checks.md) checks two readers on the same prompts and separates failures by request and by query.

For a prospective comparison, [record the plan](docs/plans.md) before collecting answers. Retain the digest and evaluator commit separately. Explain how a reviewer can recover them. Keep public replays separate from any newly held-out task.

To inspect a contribution in a browser, add **--html** when regenerating the report. Open only a page you built from a trusted checkout. The [answer review](docs/explain.md#review-in-a-browser) contains reference data. Keep it separate from the model input and submission.

## Run the checks

The [research collection guide](docs/research.md#build-from-source) explains how to regenerate the study pages, check the research tests and assemble the single ZIP. Keep the frozen studies and the original wheel intact.

From the repository root, use Python 3.10 or later. The core tests need only
the standard library. Discovery includes the research tests. Tests for optional
PDF and Excel readers, NumPy or Node skip when their dependency is absent.

```sh
python -m unittest discover -v
```

For PDF changes, run these commands in a virtual environment. Installing the
reader may require internet access.

```sh
python -m pip install -r requirements-pdf.txt
python -m veritas check --source pdf
python -m unittest discover -v
```

For Excel changes, install **python -m pip install ".[xlsx]"**. The reader uses
a private worksheet accessor in openpyxl 3.1.5 to check the stored values and
metadata. Check the raw XML tests before updating that pin. Verify the same
source checkout without site packages using **python -BS -m unittest discover**.

~~~sh
python -m unittest tests.test_workbook tests.test_workbook_cli tests.test_scale_demo
python -m tools.scale_demo --xlsx --out runs/stations
node tests/dashboard.cjs --stdin < runs/stations/report.html
~~~

For a dashboard or scoring change, rebuild the page in a **new** directory.

```sh
python -m tools.replay --out runs/review
```

Inspect `runs/review/START.html` and explain any score changes. If the page
changed intentionally, copy that file to the repository root as `START.html`.
CI compares its bytes with a fresh replay. Test the checked-in page with
Node.js 22 using `node tests/dashboard.cjs`. The test simulates the DOM.
For layout changes, also open the page in a browser and try switching suites,
filtering cases and expanding the source table on a narrow screen.

Run **python -m tools.prices --out runs/months** and **node tests/dashboard.cjs --stdin < runs/months/report.html** for the separate cross-document exercise. In the first run, eight failed answers match January, including two conflicts in February. Selecting the second run with that filter should leave zero cases. The unfiltered score for that run is 72/72.

For reader and batch changes, try **python -m tools.recovery_demo --out runs/recovery**. This command checks original packet integrity and compares every batch and score output after two interruptions. Add **--lines 500 --batch-size 257** for the larger exercise.

For bilingual diagnostics, run **python -m tools.language_demo --both --out runs/pairs** and **node tests/dashboard.cjs --stdin < runs/pairs/CS-EN.html**. Both exercises use the same 30 matched queries. The second moves one disagreement between questions without changing total accuracy. See [the expected results](docs/usage.md#compare-czech-and-english-responses).

For an optional layout and download test, install Playwright in a separate development environment with its Chromium browser. Run **python -m tools.browser_check** or supply **--chromium /path/to/chromium**. Add **--screenshots runs/screens** to capture the two example pages at desktop and mobile widths. Only run the tool on trusted code. The browser uses a fresh offline context.

For a preview without running any models, use `python -B -m tools.ci_suite --workers 2 --archive-only`. This prints the deferred tests. Pass `--archive-only` to the local builder below for the same scope. The complete checks remain the default.

## Build the download locally

The version in the guides describes the current source. Keep the public ZIP, wheel and checksum links on the last verified download until the new files are available. When updating the download links, update the visible version in all 14 guides and `PUBLISHED` in `tests/test_downloads.py` together.

In a clean Git checkout, place the [two 0.3.0 inputs](docs/collection.md#rebuild-from-the-companion-git-checkout) in **../frozen/**, then run **python -B -m tools.public_release --baseline ../frozen --out runs/dist**. Use an environment with pip, setuptools 77.0.3 or newer and wheel installed. The builder checks every non-hidden project file in the Python source distribution against the Git snapshot. Include new charts, checksums and other replay inputs in **MANIFEST.in**.

Use the [compatibility checks](docs/compatibility.md) before changing report readers, saved results or the registered study format. Run the offline tutorial and delivery tests in [Development checks](DEVELOPMENT.md). Keep a clean copy of each earlier release for replay.

The builder regenerates the core dashboard and verifies the study collection from recorded outputs. It stages the full ZIP, the small one-page multilingual ZIP, a standalone dashboard, a Python wheel and SHA-256 checksums. The standalone dashboard carries the five original tasks. The ZIP carries all twelve. See the [rebuild guide](docs/research.md#build-from-source) for the version boundaries. To compare builds, use the same Python, compression and build tool versions.

The builder runs **python -IBS tools/verify_release.py** before making the output directory available. To [verify the files again](docs/downloads.md) after copying them, run **python -IBS tools/verify_release.py runs/dist** from a trusted checkout. Record the manifest digest separately before distribution.

## Propose a change

- Add a regression test for a bug fix. Include the commands you ran and their
  results in your pull request.
- Prefer fictional data. For external data, document its origin, your permission to redistribute it
  and any required attribution. Keep private documents, personal details, API
  keys and local run outputs out of commits, issues and screenshots.
- Preserve the original inputs and recorded answers for published comparisons.
  If a reference is wrong, identify the affected cases and show how the
  correction changes the result. Keep the original run reproducible.
- Distinguish text input from structured input when reporting results. Never
  include reference answers in a solver's input. See the [scoring rules](docs/scoring.md).
