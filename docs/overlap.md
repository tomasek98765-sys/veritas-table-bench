# Check for reused inputs before collecting replies

[Česky](overlap.cs.md) · [Register a new study](fresh-study.md) · [Compare runs](paired-review.md)

A changed document name can give an old question a new ID. Check the visible prompts before accepting a new test set. No answer key, model call, account or network is needed. Use Python 3.10 or later. Run the first two commands from the repository root or the full ZIP’s **developer** folder. Choose a new output directory each time.

## Catch a deliberate copy

~~~sh
python -BS -m tools.packet_rehearsal --out runs/reuse
~~~

This creates three reader packets from the same 96 questions on four fictional rows. The two controlled copies change the document name. One also reverses every table. The questions, languages, values and units stay fixed.

| Candidate against original | Exact prompts | Same ordered content | Same content in any order |
| --- | ---: | ---: | ---: |
| Renamed documents | 0/96 | 96/96 | 96/96 |
| Renamed and reversed | 0/96 | 0/96 | 96/96 |

~~~sh
python -BS -m veritas.review.packet_overlap --candidate runs/reuse/reversed.zip --against runs/reuse/original.zip --out runs/review --details --fail-on content
~~~

**Expect exit 1** because the example deliberately reuses all 96 questions with their tables. Open **runs/review/OVERLAP.md**. In **matches.jsonl**, use the candidate and witness IDs to find the corresponding entries in each packet’s **requests.jsonl**. This optional file contains one entry per candidate request. Keep it with the evaluator. No prompts or labels appear in the report.

## Check a new packet against the collection

Use the **developer** folder in the extracted ZIP for the next two commands. The first example checks the public Values-96 practice input against all twelve earlier task packets. It finds no matches under the six rules. That says nothing about other versions or the model’s training data.

~~~sh
python -IBS ../overlap/Veritas-Overlap.pyz --candidate experiments/values/frozen/registration/reader-1/Reader.zip --release ../explore/reader-tasks --out runs/prior --fail-on any
~~~

Replace the candidate with a reader ZIP or a three-file reader packet folder. Add `--against other.zip` for each additional source. The twelve-task registry does not include Values-96 or your previous private studies. Supply those packets explicitly. Keep the required credit files with any source packet you distribute. The standalone app works offline on a copy of the input files. The wheel also provides `veritas-overlap`.

## Count the original tasks correctly

The twelve public packets have **11,680** request occurrences and **10,816** distinct complete prompts. The 864 repeated occurrences are intentional. The six-form Wordings study includes all Depots questions. Two more pairs of studies reuse tables without repeating entire prompts.

| Task pair | Shared distinct prompts | Shared distinct tables | Shared row identities |
| --- | ---: | ---: | ---: |
| Depots and Wordings | 864 | 12 | 144 |
| Filters and Order | 0 | 54 | 55 |
| Beroun and Placement | 0 | 12 | 48 |

~~~sh
python -BS -m tools.packet_catalog --release ../explore/reader-tasks --out runs/catalog
~~~

The outputs match **overlap/catalog.json** and **overlap/comparisons.tsv** in the complete ZIP. The 132 rows in the TSV are directional. For example, 864 of 5,184 Wordings requests appear verbatim in Depots, while 864 of 864 Depots requests appear in Wordings. The catalog checks the counts again using literal strings and set intersections. Keep related tasks together when designing a split and document deliberate reuse. A count of unique prompts alone cannot establish independence.

## Choose a failure rule

- `exact` compares the complete prompt bytes including IDs.
- `ordered` compares the language, literal question and row strings in order, ignoring the document and request IDs.
- `content` also ignores row order. Both question and table must match a single prior request.
- `question` matches normalized question text across tables. It uses Unicode NFC, case folding and collapsed whitespace.
- `table` matches the displayed row strings in any order. Numeric spelling matters.
- `row` finds a common displayed row ID and normalized name. ID case matters. A missing selector in a question can escape this check.
- `any` triggers when one or more rules match.

Repeat `--fail-on` to select several rules. Exit 0 means no requested condition triggered, 1 means a requested match was recorded and 2 means invalid input. Without a failure rule the command reports all counts and exits 0 on valid input. Save the printed SHA-256 separately. Append `--sha256` and that digest to the same options with a new output path to verify the report. The order of reference packets matters for witnesses.

Each column counts candidate requests. In the union, one candidate counts once per rule even if it matches several sources. Do not add columns. A hit can be intentional. Paraphrases and prior exposure can escape every check. Retain the [trusted study checks](fresh-study.md), including the check of hidden selectors, and review the task design before drawing conclusions.
