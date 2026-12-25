# A correct decision can cite the wrong district

[Česky](citations.cs.md) · [Analysis plan](citation-audit-plan.md)

Open **review.html** in the citation supplement. The first example comes from the Czech Statistical Office pilot. The age question pairs **CZ0324** (Plzeň-jih) with the name **Plzeň-sever** (CZ0325). Those point to different districts. BernoulliNB identified the conflict and cited two real rows. One was **CZ0323**, Plzeň-město, which the question ruled out. Select **Full table** to verify the names. **Next** shows the other year. Both examples use English questions. Switching the interface to Czech preserves the exact inputs.

**Try a different failure.** Choose **Six phrasings**, **DecisionTreeClassifier**, **Both languages**, then **Cited number, failed answer**. Search for `q-3fb17fca98d2c67710045410`. The reader copied 228.98 USD from DP11-120. That value and its citation agree, but the user cancelled the request for that row. The replacement name “Jižní točna” is missing. The required response is `unknown` with no citations. The Czech version is `q-8deba411817802fbe8958f97`. This table is fictional.

## What stricter checks catch

The three columns are nested. **Row** checks internal consistency. A number needs a matching value and unit at the cited row. A conflict needs two distinct existing rows. An unknown needs no rows. **Answer** also checks the decision and any expected value and unit. **Exact** additionally checks which rows the question requires. The denominator for each of these three columns is the number in the task name, per classifier.

| Task | Classifier | Row | Answer | Exact | Wrong evidence / Answer | Failed / matching numbers |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Depots-864 | BernoulliNB | 864 | 622 | 574 | 48/622 | 48/238 |
| Depots-864 | DecisionTreeClassifier | 864 | 524 | 524 | 0/524 | 50/204 |
| Wordings-5184 | BernoulliNB | 5184 | 3755 | 3473 | 282/3755 | 269/1417 |
| Wordings-5184 | DecisionTreeClassifier | 5184 | 3209 | 3209 | 0/3209 | 149/1070 |
| Tables-576 | BernoulliNB | 576 | 354 | 350 | 4/354 | 2/94 |
| Tables-576 | DecisionTreeClassifier | 576 | 264 | 264 | 0/264 | 0/48 |
| Territories-80 | BernoulliNB | 80 | 54 | 52 | 2/54 | 0/18 |
| Territories-80 | DecisionTreeClassifier | 80 | 48 | 48 | 0/48 | 0/16 |

**Wrong evidence** counts replies that pass Answer but fail Exact. All such replies identified a conflict and cited the wrong pair. None involved two required rows with equal values. On Wordings, 282 of the 3,755 BernoulliNB replies accepted at Answer fail Exact (7.51%). There were 141 such errors in each language. The denominators differ, with 1,887 accepted Czech and 1,868 accepted English answers. The tree had no such errors but answered fewer questions exactly. A zero in one column does not establish a better reader.

**Matching numbers** includes only replies with a value and unit matching the cited row. Every failed number in the last column was given where a conflict or an unknown was required. The counts happen to equal the `unsupported_numbers` field for these records. They measure different properties in general.

### Limits on interpretation

- This is a retrospective recount of two local classifiers trained on 500 development questions with a shared lookup procedure. The 500 training examples are excluded. No GPT or other language model was evaluated here. We knew earlier scores and examples when we defined the [comparison](citation-audit-plan.md).
- All 864 Depots prompts and first replies recur in Wordings. The 336 records in **wrong-evidence.jsonl** correspond to 288 distinct classifier and request pairs after removing that overlap. Related observations still share wording families, tables or questions. Report the rows separately. There is no overall model score.
- The Czech pilot uses adapted, credited cells from 2024 and the corrected 2025 edition. Veritas wrote the questions, including conflicts. The failures belong to the readers. They do not indicate an error in Czech official statistics. See **DATA.txt** for source links, transformations and CC BY 4.0 credit.
- The second implementation reads the same prompts, selector annotations and replies as the benchmark. Agreement tests the calculation. It cannot establish unbiased annotations, independently collected model outputs or future performance. Public questions are unsuitable for claims of blind testing.

## Reproduce from the citation supplement

Use Python 3.10 or newer from the extracted supplement. Work offline in a trusted copy. Run `python -BS -m tools.package_citations --check` for a one-command replay and byte comparison. To inspect the results separately, use the commands below with new output paths. These use the standard library and never call a model.

~~~sh
python -IBS tools/audit_citations.py Veritas-0.3.0.zip --out fresh
python -BS -m tools.citation_review Veritas-0.3.0.zip --out fresh/review.html
~~~

The first command verifies the exact ZIP before reading any members. It checks 32 files, matches verbatim prompts to code and name annotations and independently resolves both against each table. It reads no saved scores. The second command creates the bilingual inspector. Check **fresh/summary.json**, **fresh/cases.jsonl**, **fresh/wrong-evidence.jsonl** against the files in **results/** and **fresh/review.html** against **review.html**. **SHA256SUMS** gives the expected digests. The first file includes language and expected-decision breakdowns. The case files preserve request IDs, expected and actual decisions and evidence.

To compare every verdict with the original implementation, extract the nested ZIP into this directory, keeping its top folder. Execute the following only in a trusted copy. These commands run the bundled evaluator against the recorded first attempts.

~~~sh
cd Veritas-0.3.0
python -BS -m tools.reproduce_study --out runs/study
python -BS -m tools.reproduce_wording --out runs/wordings
python -BS -m tools.reproduce_tables --out runs/tables
python -BS -m tools.reproduce_territories --out runs/territories
cd ..
python -IBS tools/audit_citations.py Veritas-0.3.0.zip --check-evaluator Veritas-0.3.0/runs
~~~

Expected result **All 13,408 individual verdicts matched the evaluator.** To also repeat local inference, use `--rerun` with each reproduction command in a fresh copy. Never send this supplement to a blind reader. It contains complete answers. For a new contribution, share only a single task ZIP from **Veritas-0.3.0/reader-tasks/** and the agreed settings.
