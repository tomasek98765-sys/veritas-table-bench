# Running Veritas Table Bench

## Inputs and outputs

Use Python 3.10 or later. Run the module from the repository root or install with **python -m pip install .** in an isolated environment. The installed command **veritas-table-bench** and **python -m veritas** accept the same arguments. All four suites ship in the wheel. The recorded model responses and the tools for rebuilding START.html are in the source distribution.

| Command | Purpose |
| --- | --- |
| build | Generate a deterministic test suite and answer key from a CSV |
| check | Verify schemas, documents, pair alignment, numbers and citations |
| export | Make a reader packet with TASK.txt, documents and questions |
| demo | Compare a code lookup with a rule that also matches the label |
| score | Score submitted answer files and compute changes from the first run |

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

The generator creates three questions per row. The first is answerable. The second mixes selectors from adjacent rows. The third uses an absent ID or label. Their display order is deterministic. IDs incorporate the table contents, language and prompts so that a prediction file from a different generated suite is rejected. The generator is intended for small tables and regression tests. The missing terms are artificial. Review tasks where a code or label is itself a common word.

The full suite includes gold.jsonl and selector annotations. Give your reader only the exported directory. The CSV or PDF inside still contains the original data. Use files you have permission to share.

### Evaluate an external system

~~~sh
python -m veritas export --suite challenge --track text --out runs/prompts
python -m veritas score --suite challenge --track text --run "reader=examples/astra/challenge/predictions.jsonl" --out runs/review
~~~

The first command creates the packet. Send each question with its designated document and the included instructions to the system you are evaluating. Save responses as UTF-8 JSON Lines following [the contract](scoring.md). The second command demonstrates scoring a previously recorded batch. Substitute the path of your own responses. Names must be unique. Pass multiple **--run "NAME=FILE"** arguments to compare complete runs.

**text** exposes the case ID, document ID, language and question. **structured** includes the selected code and full label too. For external files, **--track** records the caller's declaration. Its default is **external**. Compare like inputs and disclose differences in batching or prompts. The evaluator cannot tell which inputs a remote reader saw.

### Read the report

- **report.html** lets you select the system and inspect exact evidence, errors and paired questions. Both interface languages are available offline.
- **report.json** includes the version, normalized suite digest, source, track, full evidence and per-case outcomes. A run's items are indexed by case ID. The changes array compares each later system with the first.
- **predictions-N.jsonl** contains the supplied predictions in reference order.

The digest covers normalized rows, questions and references. It identifies the suite independently of the physical path or PDF formatting. Reports contain answers and all rows. Never attach a private report to a public issue.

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
