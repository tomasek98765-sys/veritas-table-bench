# Test whether an answer follows a row the question excludes

[Česky](value-probe.cs.md) · [Review a key](key-review.md) · [Assign readers](assignments.md)

Use the root of the repository or the full ZIP’s **developer** folder and Python 3.10 or later. Each `--out` needs a new directory. No installation, account, model service or network is needed for the exercise and the check of saved responses.

Two small language models also ran on the [same 96 questions](../experiments/values/README.md). In the extracted ZIP open **explore/Practice.html** for the two rules or **explore/Values-96.html** for the real model outputs. The measured study is a public development example.

## Start with a known defect

~~~sh
python -BS -m tools.value_probe demo --out runs/values --inspect en
~~~

Open **runs/values/report/Inspect.html**. The first scripted rule passes 96/96. The other passes 80/96. In each of eight lookup sets it cites the requested row but copies the number from a row it was told to ignore. Both rules give correct responses on conflicts and missing names. This is a software test.

Change **A1** to **B1**. The highlighted row is excluded in both questions. In A it has the same number as the comparison row. In B it has a different number. A2 and B2 repeat the corresponding view using new request and document IDs. Every variant is a separate single-turn request. The answer key stays fixed.

## Try a table you can use privately

Save a UTF-8 CSV with the exact header below. This example is the [included fictional table](../examples/value-exercise.csv).

~~~csv
id,label,value,unit
M-11,Alder,12.4,kg
M-22,Birch,12.5,kg
M-33,Cedar,19.1,kg
M-44,Pine,23.0,kg
~~~

- Use at least four distinct IDs and four distinct names. IDs are case-sensitive. Names ignore case and extra spaces. Use printable fields without leading or trailing whitespace. Reserve the curly double quotes for the question template.
- Use plain signed decimal notation with an optional leading minus, a period for fractions, no grouping and no exponent. Every row needs another row with the same unit and a different numeric value. Quote CSV fields containing commas with straight double quotes.
- Every source row produces 24 requests per system. Each table shows three rows. The question asks for a matching code and label, a conflicting pair, or a label missing from that view. It excludes a separate row whose number changes. Both languages use the same source labels. The generated tables are simulations. Keep original sources, permissions, credits and any privacy restrictions with your study.
- Keep the data small and non-sensitive. Simulated numbers are visible to the reader. Outputs may contain your CSV, raw replies, settings and the correct answers. Use trusted folders. Do not paste credentials or export restricted data.

~~~sh
python -BS -m tools.value_probe demo --table local.csv --out runs/practice --inspect en
~~~

This copies your CSV and saves **practice-suite** for future overlap checks. Treat every rehearsal as development. To collect new evidence, start again with distinct source data in **fresh.csv**. Use **--disjoint-from runs/practice/practice-suite** at each stage below. Repeat this flag in the same order for additional development suites. The examples below assume that you rehearsed on **local.csv**.

## Register a comparison before collecting anything

1. Produce a [review sheet](key-review.md). Only **Review.html** goes to an authorized reviewer. **suite** contains the answers. Review all selectors and translations. The reviewer can save a JSON file in the page and give you the completed **review.json**. Keep the dated reviewer record privately. This is optional for development.

~~~sh
python -BS -m tools.value_probe prepare --table fresh.csv --lang en --out runs/review
python -BS -m tools.key_review check --suite runs/review/suite --review review.json --out runs/checked
~~~

2. Prepare one [system file](../examples/study/system.template.json) per reader. Omit the date while planning. Fill in the actual provider, model, revision, interface, exposure, generation settings and single-attempt conditions. Use a known revision and known settings. Matched comparisons require the same kind, interface and exposure, plus identical generation parameters for generative models. Record different conditions separately. Do not mark the supplied exercise, training data or past rehearsals as unseen.

~~~sh
python -BS -m tools.value_probe plan --table fresh.csv --system a.json --system b.json --key-review review.json --disjoint-from runs/practice/practice-suite --out runs/locked
python -BS -m tools.value_probe check --table fresh.csv --plan runs/locked --sha256 VALUE_DIGEST --disjoint-from runs/practice/practice-suite
~~~

Replace **VALUE_DIGEST** with the independently saved **private value-plan SHA-256** printed by `plan`. Retain the source bytes and evaluator folder as recorded. Check the digests before gathering replies. If there was no reviewer, omit `--key-review review.json` and record that limitation. The overlap screen checks known project data, the private Decimals study and supplied suites. An unseen declaration also triggers a check against the fictional exercise. Exact matching cannot establish independent authorship, absence from training or first use.

3. Each operator gets only the appropriate **registration/reader-N/** directory under **runs/locked**. It contains **Reader.zip** and **assignment.json**. Supply the assignment digest separately from a trusted record. Keep the rest of the tree and all evaluator outputs away from the systems. Use an isolated [operator environment](operator.md) and add the real start date to the settings file.

~~~sh
python -BS -m tools.assigned_reader --assignment reader-1 --system a-dated.json --sha256 ASSIGNMENT_DIGEST
~~~

This preflight makes no calls. Replace **ASSIGNMENT_DIGEST** with the digest of that reader’s **assignment.json**. The private value-plan and the registration use different digests. Connect the [assigned collector](assignments.md) to a permitted single-attempt function. Give each request a fresh context. Keep exact first outputs, refusals, timeouts and malformed strings. If interrupted, inspect the saved attempt before resuming. Never retry an uncertain call. No model is downloaded or queried by `plan`, `check` or `score`.

4. Collect **run.json** and **responses.jsonl** in each return directory. Only read data files from operators. Never execute submitted code. Provide every return in planned order.

~~~sh
python -BS -m tools.value_probe score --table fresh.csv --plan runs/locked --sha256 VALUE_DIGEST --disjoint-from runs/practice/practice-suite --run returns/one --run returns/two --inspect en --out runs/scored
~~~

Use **Inspect.html** for the questions, both tables, raw first returns and reference key. **observations.json** is an additional exploratory summary. Omit `--inspect en` to skip these two files. **VALUES.md** and **value-check.json** contain the planned diagnostics. **reader-N.jsonl** preserves every quartet. **standard/** contains the primary report, JUnit XML, case list, citation checks and language comparisons.

## Decide what should fail in automation

By default, the command succeeds when it computes a valid report, including one with incorrect answers. Add the desired flags to `demo` or `score`. Any triggered flag returns exit code 1 after the report is saved. Invalid arguments or a rejected input return 2.

| Flag | Condition for failure |
| --- | --- |
| `--require-exact` | Any incorrect or unusable attempt |
| `--fail-on-unsupported` | Any valid numerical answer when a conflict or missing name was expected |
| `--fail-on-loss` | Both A lookups pass and both B lookups fail, including invalid attempts |
| `--fail-on-follow` | A lookup loss with four correct target citations and valid numbers and units matching the excluded row |
| `--require-stable` | Any unusable attempt or disagreement between valid repeats within A or within B |

The alert is deliberately narrow. A system can get every ordinary lookup right while answering every missing-name question incorrectly. Use the exact score and look at the cases. Matched results establish behavior on these presentations. They cannot explain a model's internal reasoning.

## Optional local models on development data

The two original small readers and their weights are included. Use Python with NumPy 2.3.5 for collection. These commands create development records with declared public exposure. The optional preflight stages both readers without generation. Supply **LOCAL_DIGEST** from the first line of commands below and use new directories.

~~~sh
python -BS -m tools.value_local plan --table local.csv --out runs/local-plan
python -B -m tools.value_local collect --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --out runs/preflight --check
python -B -m tools.value_local collect --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --out runs/local-returns
python -BS -m tools.value_probe score --table local.csv --plan runs/local-plan --sha256 LOCAL_DIGEST --run runs/local-returns/original/window --run runs/local-returns/original/gru --out runs/local-scores --inspect en
~~~

Preserve the full operator logs and **first.json** before scoring. The development wrapper starts new runs only. Stop on any ambiguous interruption and inspect the logs with the [assigned reader](assignments.md).
