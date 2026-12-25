# Contributing

For a disputed score, start with the suite name, track and case ID. Quote the
relevant words in the question and identify the source rows that justify your
answer. For a software bug, include the smallest command or sequence of clicks
that reproduces it. Use [private reporting](SECURITY.md) for security issues.

## Run the checks

From the repository root, use Python 3.10 or later. The core tests need only
the standard library. Tests for optional PDF or Excel imports skip when their
reader is missing.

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

## Build the download locally

The version in the guides describes the current source. Keep the public ZIP, wheel and checksum links on the last verified download until the new files are available. When updating the download links, update the visible version in both guides and `PUBLISHED` in `tests/test_downloads.py` together.

From a clean Git checkout, run **python -m tools.package_release --out runs/dist**. Use a Python environment with pip, setuptools 77.0.3 or newer and wheel already installed. The tool rebuilds the main report using only the committed source, checks its bytes and generates a separate CS-EN.html. It packages the source, both offline pages, a standalone wheel and SHA-256 checksums. It makes no upload or repository changes. To compare builds, use the same Python, compression and build tool versions.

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
