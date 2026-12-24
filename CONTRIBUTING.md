# Contributing

For a disputed score, start with the suite name, track and case ID. Quote the
relevant words in the question and identify the source rows that justify your
answer. For a software bug, include the smallest command or sequence of clicks
that reproduces it. Use [private reporting](SECURITY.md) for security issues.

## Run the checks

From the repository root, use Python 3.10 or later. The core tests need only
the standard library. Tests that require the optional PDF reader will skip if
it is missing.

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
