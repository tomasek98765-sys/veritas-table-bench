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
