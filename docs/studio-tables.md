# Test a table without a model

From the repository root, run these offline commands with Python 3.10 or later. Each output
directory must be new. The four rows are fictional. Both offers for Aloe show CZK 490. Only P2
is an approved source. The price for Mint is unknown.

```sh
python -m veritas.studio table examples/studio/prices.csv --selector label --match Aloe --proof one --exclude P1 --out exercise
python -m veritas.studio inspect exercise/case.json --out verified
python -m veritas.studio assess exercise/case.json --manual examples/studio/wrong-source.json examples/studio/correct-source.json --out share --private-out work
```

The last command exits **1** because the first manual response fails. Open `share/report.html`.
The redacted `share/summary.json` shows `value_ok` and `unit_ok` as true in both records. The
first `citations_ok` is false. Use `work/001/result.json` on your own machine to see the offending
row ID. The other response passes. Exit 0 means every response passed. Exit 2 indicates a bad task,
file or destination. Exit 3 indicates missing evidence in the absence of other failures.

## Keep the reference separate

- The author directory and `work` are private. Their manifests are for integrity checks.
  `case.json` binds the exact task. `key.json` contains the decision and alternative proofs.
  `check/reference.json` is a scripted, positive control. Never feed these files to a model.
- Only `reader/task.json` is intended for a reader. Review it before sharing. It still includes
  **all mapped cells**, rules and row IDs, even excluded sources. The opaque task ID is derived
  from that public input alone. No key, original filename, case name or previous reply is included.
- `assess` expects a sealed `veritas-response-v1` record bound to the exact case hash. With
  `--manual` each file instead contains one plain JSON answer. It is labelled manual and cannot
  establish which model produced it. A supplied malformed response fails. A missing capture is a
  null answer in a bound record and remains ungraded. The integrity checksum does not authenticate
  a source.

## Project a CSV

Use UTF-8, an optional leading BOM, a header, and 1–256 data rows. The separator can be a comma,
semicolon or tab. Choose `--separator semicolon` when detection is ambiguous. Quote a field using
double quotes and double embedded quotes. Each record occupies one line. Headers are distinct.
Extra columns are ignored unless mapped. Never paste secrets. Files are read as plain text.

Select column names explicitly for a custom file, for example
`--id-column code --label-column city --value-column quantity --constant people`. Use
`--unit-column currency` instead of `--constant` for mixed units. Use `--group-column region`
for grouping or a join. An empty column option disables the corresponding mapping. By default
the five standard fields match their ASCII names ignoring case. Any unnamed required roles
(label and value) use the first remaining columns. Check the projected rows before use.
Without an ID column the importer creates `r2`, `r3` and so on from original line numbers.
Freeze that projection before reordering. IDs are unique 1–64 character ASCII letters, digits,
dots, underscores and hyphens, beginning with a letter or digit.

A blank value means missing. Numbers are signed decimal strings without exponent or thousands
separators, up to 18 digits before the point and six after. `--comma` reads a decimal comma.
Zero is known. A unit is required. Text comparisons are case sensitive and exact. Labels, units
and grouping keys must have no leading or trailing ASCII spaces. No fuzzy matching or unit conversion
is applied.

## Table rules v1

The selector is `all`, `id`, `label`, `group` or `join`. Use `--match` except with `all`.
For a join pass `--links map.csv` with headers `id,key,label`. A unique mapping of label to key
and key back to label selects rows by group. Cite one permitted mapping row along with the data.
Multiple rows asserting the same mapping are alternative sources. A non-unique match is blocked.
The limit of 256 rows includes both tables. Their IDs must be disjoint.

| Operation | Decision |
| --- | --- |
| `lookup` | Use the known observations when they agree in number and unit. Report a conflict only if instructed. A blank is no evidence for a number. |
| `count` | Count matching rows, including blanks. No matches give 0. Unit `rows`. |
| `sum`, `mean`, `minimum`, `maximum`, `range` | Require one unit and complete values. Range is maximum minus minimum. Mean rounds to six places, ties to even. Arithmetic is exact before rounding. |

With no usable observation, or a gap in an aggregate, `--on-missing report` requests
`{"status":"missing","value":null,"unit":null,"citations":[]}` with the citations adjusted for
the observed rows. With disagreeing lookup values `--on-conflict report` requests `conflict`
and null value and unit. Both policies default to `block`. Blocked questions have no reader,
are excluded from the accuracy denominator and cannot yield a passing grade. A deliberate
abstention (`abstain` with null value and unit) is a submitted decision and is graded.

`--proof all` requires every matching data row, including blanks. For lookup and extrema,
`--proof one` accepts a single supporting witness, one matching blank for a missing lookup,
or two genuinely disagreeing witnesses for a conflict. With no matches use no data citations.
Exactly one complete proof is required. Order is immaterial. Extra, repeated or invented rows
fail. Repeated `--allow ID` flags constrain eligible sources. Repeated `--exclude ID` flags
forbid sources. These rules never filter the observations themselves. A task with no permitted
complete proof or over 4,096 proof alternatives is blocked.

### Python

```py
from pathlib import Path
from veritas.studio.contracts import read
from veritas.studio.tables import response, score

case = read(Path("exercise/case.json"))
answer = {"status": "answer", "value": "490", "unit": "CZK", "citations": ["P1"]}
result = score(case, response(case, answer))
assert result["value_ok"] and not result["citations_ok"]
assert result["first"]["code"] == "excluded_citation"
```

## Date exceptions and complete proofs

The [citation checks](../experiments/bench20/CITATIONS.md) can be reconstructed from two CSV files.
Run these commands from the source root or the developer directory. Each writes to a new folder.

~~~sh
python -BS -m veritas.studio table examples/studio/counters.csv --op sum --selector group --match counter --proof all --out runs/counters
python -BS -m veritas.studio table examples/studio/passes.csv --selector label --match "Day pass" --proof one --as-of 2026-06-01 --except-on R1=2026-06-01 --except-on R2=2026-06-02 --out runs/day-1
python -BS -m veritas.studio table examples/studio/passes.csv --selector label --match "Day pass" --proof one --as-of 2026-06-02 --except-on R1=2026-06-01 --except-on R2=2026-06-02 --out runs/day-2
~~~

Compare the exported `reader/task.json` files with the pilot prompts. The proof groups in
`key.json` should be `[["R1","R3"]]`, `[["R2"]]` and `[["R1"]]`, respectively.
Only the group `counter` contributes to the sum. A citation of the printed total cannot
stand in for the two inputs.

`query.as_of` is an optional calendar date. A fact row may have one `except_on` date only
when `as_of` is present. Use real calendar days in `YYYY-MM-DD` format. Time zones, date
ranges, free-form footnotes and exceptions on join mappings are outside this rule. Use one
`--except-on ID=YYYY-MM-DD` per affected data row. The importer does not infer exceptions
from unused CSV columns. In Python the respective keyword arguments are `task(..., as_of=...)`
and `row(..., except_on=...)`.

On the excluded day the row contributes nothing to selection, missingness, conflict checks
or arithmetic. Citing it raises `date_exception`, even alongside a complete proof. On any
other day the usual rules apply. Static `--exclude` and `--allow` still govern citations only.
An older evaluator that does not understand these new optional fields will reject such a case.
Use a build with date support. Undated inputs keep their original structure and prompts.

Open `case.json` in Table Studio to change the query date and run the check again. Changing
the date invalidates previous scores. With one possible proof, the private view identifies
missing and extra row IDs. Shared summaries omit the rows, dates and model outputs.

## Controlled variations

```sh
python -m veritas.studio variant exercise/case.json --recipe new_source --out moved
```

The previous reader packet and records still belong to the previous case. Test again with
`moved/reader/task.json`. The answer stays at CZK 490. The permitted source changes from P2 to
V001. A reply still citing P2 now fails. Use `validate_variant(parent, record)` from
`veritas.studio.table_variants` to repeat the transformation and verify the whole private record.
It binds the generator version, parent and expected key digests, changed fields and derived task.
The Python reference uses a separate SQLite selection and Decimal computation. The browser checks
predicted consequences against its own recalculated key. Verify exported cases independently in
Python using `inspect`. Both checks assume the input and rules are intentional.

- `reorder`, `near_name`, `same_value` and `unrelated` preserve the decision and proof options.
- `change_unit` substitutes a synthetic unit while keeping digits fixed. It performs no conversion.
  `change_price` raises every selected observation by one. A sum grows by the matching row count.
- `new_source` replaces one witness ID throughout the case. `excluded_twin` adds a forbidden
  duplicate. Extra citations still fail.
- `blank` removes observations. `conflict` adds a contradicting observation. Set the respective
  `--on-missing report` or `--on-conflict report` when authoring to make the new task answerable.

A recipe is unavailable when its preconditions fail. These are synthetic variants of one base
question. They are never counted as new independent tasks or model runs.
## Browser workflow

Generate the offline file using `python -m veritas.studio.webpage Studio.html`. In Table Studio,
choose **Try P1**, inspect the failed citation, then **Use reference**. Both are scripted. Check
the history to compare the submitted answers. Change a rule to begin a new test. **Undo** restores
the preceding in-memory task. Save before closing the tab.

For an original task, select **Import CSV**. Pick a file or paste text and click **Read columns**.
Choose the fields, select decimal comma if needed, and check the full projected data. For a join,
add a mapping table in the same form. **Use this table** starts the draft. The first matched
label is preselected. Change it, pick the operation and choose which citations are allowed.
The private answer key updates as the rules change. Blocked drafts can be saved but have no
reader export. The file menu separates a shareable summary from private task, key and record files.

`Save project` preserves the active task, optional mapping, up to 32 submissions, pasted reply text
and the current variant's parent and recipe. Unmapped CSV columns, unsent drafts and undo history
are not saved. To verify a saved project outside the browser run
`python -m veritas.studio project Veritas-table.json --out verified-report`. This also accepts a
saved invoice project. A project with zero responses writes no assessment and returns 3 for a
valid task or 2 for a blocked one. Neither runtime trusts a stored score.

When you switch away from a join, unused mapping rows and their citation bans stay in the
private project. They are absent from the active case and the reader input. Switching back
reactivates the bans, even if you changed how the permitted sources are listed. For this
combination of a detached table and a nonempty ban list, Studio writes
`veritas-table-project-v2` with `mapping_exclude`. Other projects keep their v1 format.
Older v1 projects with a detached table lack this information. Recheck the permitted mapping
rows when restoring a join from one of those files. Saving a case alone omits detached data.

### Rychlý postup v češtině

Ve **Vlastní tabulce** vyber **Zkusit P1** a potom **Použít vzor**. Obě nabídky mají stejnou
cenu. P1 je archivní nabídka a její citace je zakázaná. V historii uvidíš obě ukázkové odpovědi.
Pro vlastní úlohu zvol **Načíst CSV**, přiřaď sloupce a ověř náhled buněk. Po výběru operace
a povolených zdrojů zkontroluj soukromý klíč. Vstup pro agenta obsahuje všechna vybraná data
i zakázané řádky. Před sdílením jej proto zkontroluj. Projekt uchová data a odpovědi včetně
chyb. Ke sdílení výsledku použij **Souhrn bez soukromých dat**.

Když dočasně vypneš spojení tabulek, ulož celý projekt. Po návratu ke spojení bude Studio
dál respektovat zakázané řádky z druhé tabulky. Samotné zadání neobsahuje odpojenou tabulku.
U staršího projektu v1, který vznikl při vypnutém spojení, zákazy zkontroluj ručně.
