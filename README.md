# Veritas Table Bench

[Česky](README.cs.md) · [Scoring rules](docs/scoring.md) · [Recorded results](docs/results.md) · [Contributing](CONTRIBUTING.md)

**Does the cited row actually support the answer?** Veritas tests table assistants on 500 Czech and English questions. Run it offline with Python 3.10+ and the standard library, or open the [interactive report](START.html) after downloading the project.

Consider the question **“What does A12 Plus cost?”**

| Row | Plan | Monthly fee |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Both numbers appear in the table. The code selects Start, while the name selects Plus. A passing response reports a conflict and cites **both A12 and B07**. Change one word to “Start” and the answer becomes 490 Kč, supported by A12 alone. Veritas checks both halves of each pair.

## Try it in a minute

Run these commands from the project root. They work without installing packages, creating accounts or calling a model.

~~~sh
python -m veritas check --suite all
python -m veritas demo --suite challenge --out runs/first
~~~

Open **runs/first/report.html** and inspect **c017**. The question cancels B60 and asks for B61, which is absent. A lookup can copy the genuine value 0.000 m from B60 and still be wrong. Select **EN** for English controls. The language switch preserves the original question text.

The bundled **START.html** lets you explore all four suites and the saved reader responses. Download it and open it locally with JavaScript enabled for filtering. A static summary is included. Each run writes to a new directory to preserve earlier results.

## Test your own assistant

1. Produce a clean packet. Only the packet goes to the reader. It contains the selected tables, task instructions and questions without pair IDs or expected answers.
2. Collect one JSON object per line. See [the prediction contract](docs/scoring.md) for all four decisions and grading rules.
3. Score the output. The second command below works as written using the included example predictions. Substitute your own file for a new run.

~~~sh
python -m veritas export --suite benchmark --track text --out runs/input
python -m veritas score --suite benchmark --track text --run "reader=examples/astra/predictions.jsonl" --out runs/scored
~~~

Each evaluation writes a portable HTML view, a machine-readable report.json and one predictions file per run. Reports contain full tables and answer keys. Keep private data out of public reports and issues.

## Compare two revisions in CI

~~~sh
python -m veritas demo --suite benchmark --out runs/rules
python -m veritas score --track text --run "old=runs/rules/predictions-1.jsonl" --run "new=runs/rules/predictions-2.jsonl" --fail-on-regression --out runs/diff
~~~

The first run is the baseline. Every later run is compared against it by case ID. The command exits with **1** for any previously passing case that now fails or any new unsupported answer, even when total accuracy improves. The report retains the affected IDs. Select the candidate run in the HTML report and choose **Regressed** or **Fixed** to inspect them. Use **--fail-on-errors** for a zero-failure requirement. Input and usage errors exit with **2**.

## Bring a CSV

Start with [the four-row example](examples/tiny.csv). The builder creates one answer, one conflicting question and one missing-selector case for each row.

~~~sh
python -m veritas build --table examples/tiny.csv --lang en --out runs/custom
python -m veritas demo --suite runs/custom --out runs/custom-report
~~~

Use the exact header **id,label,value,unit**. See [custom data and reproducibility](docs/usage.md) for the accepted values and limitations.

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
