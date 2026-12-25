# When two readers agree and both fail

[Česky](agreement.cs.md) · [Test what happens without the cited row](omission.md) · [Register a new test](fresh-study.md) · [Check a submission](submissions.md#recompute-a-contribution)

On 576 questions about district ages, Window and GRU returned 157 matching numbers in the same unit, citing the same row that contained the measurement. Both were wrong 18 times. In 12 of these cases they had the correct number and unit but named the wrong source. They gave a different measurement four times and a number twice when a required code was absent. One example asks for Šumperk in 2025 and explicitly excludes Semily. Both were 44.2 years at the published precision. Both readers cited Semily.

These are two small language models with the same training set. We reanalyzed saved first attempts. We knew individual examples before fixing this retrospective analysis. The four classifier studies use a separate pair of readers. No general assistant was evaluated here. The table values in [Districts](../experiments/districts/README.md) come from the Czech Statistical Office. The questions, including deliberately incorrect codes, are ours.

## Replay the archive

Use a trusted checkout or the **developer** folder in the research collection. The following commands need only Python 3.10 or later. Each output must be new.

~~~sh
python -BS -m experiments.agreement.verify --out runs/paired
python -BS -m experiments.agreement.page --replay runs/paired --lang en --out runs/Agreement.html
~~~

Open **runs/Agreement.html** to see all shared numeric errors. Change the interface language at the top. The questions and first replies stay in their original language. **experiments/agreement/DESIGN.md** describes the selection rule. **screens.json** in the same folder pins the first pass made without the key. The archive uses six of the nine reader ZIPs in the collection. To repeat this pass, run **python -BS -m experiments.agreement.screen --packets ../explore/reader-tasks --out runs/keyless** in **developer**. Add **--saved runs/keyless** to the verify command and use a new output directory.

Each study has its own denominator. All 24 shared numeric errors on Depots recur among the 72 on Wordings. The six lists contain 94 distinct failing numeric prompts. Repeated tables, translations and shared training also limit inference. Keep results separate. No outputs were retried, edited or removed.

## Try two public submissions

This example uses the stored Bayes and Tree classifier submissions from the [Territories study](territories.md). It makes no calls to a model.

~~~sh
python -BS -m tools.territories --out runs/pilot
python -BS -m tools.agreement --packet runs/pilot/Territories-80.zip --first examples/study/territories/bayes --second examples/study/territories/tree --out runs/screen
python -BS -m tools.agreement_review --task territories-80 --first examples/study/territories/bayes --second examples/study/territories/tree --screen runs/screen --out runs/review
~~~

The first step reconstructs the packet for this example. The second sees only that packet and the two submitted folders. Each folder must contain exactly **run.json** and **responses.jsonl**. Keep the screen separate and record the digest of **screen.json** independently before revealing answers. The last step recreates the screen byte for byte and scores both runs using the trusted references. Compare the saved digest against **screen_sha256** in **agreement.json**. A hash alone cannot establish when someone saw the key.

Open **runs/review/AGREEMENT.md**. Both classifiers agreed on 52 decisions with the same citations that met the structural checks. Both were wrong on 16. The 10 agreements on supported numbers were all correct. Numeric accuracy alone hides the other failures. **agreement.json** gives counts by language and expected decision. **checks.jsonl** joins the checks and both verdicts by public request ID without copying reply text.

## Interpret the checks

1. **decision_value** requires matching valid decisions. For answers it also requires equal decimals and identical trimmed units. Neither abstention nor any unusable attempt qualifies.
2. **same_citations** also requires equal sets of row IDs. Only from here onward can we call the result a shared error with the same evidence.
3. **row_check** additionally requires a single matching row for a measurement, two real rows for a conflict, or no rows for an unknown. This does not prove that the correct row was requested or that a value was missing.
4. **numeric_row** restricts the previous check to numeric answers. Divide both wrong by retained, then report coverage separately. No retained answers means the rate is undefined.
5. **one_id** also requires exactly one distinct table ID in the question, matching the citation. On Districts this leaves 1 error in 94 answers. It sends 17 errors and 46 correct numbers to review. On Depots it leaves all 24 errors in 120 answers. An ID in an exclusion can be the only real ID in the question.

For public runs, add **--fail-on-shared-error row_check** to the review command for a CI check. You may instead choose **same_citations**, **numeric_row** or **one_id**. It saves the report and returns 1 for any shared error under the chosen rule or for empty coverage. An input error returns 2. A successful check only covers the retained requests. Always inspect coverage, individual accuracy, evidence and refusals separately.

## Check a new pair

Use the [practice registration](fresh-study.md) first, keeping the same **REGISTRATION** digest. These two examples are deterministic rules. For actual runs keep the original planned order and all extra development checks.

~~~sh
python -BS -m tools.agreement --packet runs/registration/reader-1/Reader.zip --first runs/id --second runs/both --out runs/practice-screen
python -BS -m tools.fresh_study score --suite runs/questions --registration runs/registration --sha256 REGISTRATION --run runs/id --run runs/both --agreement-screen runs/practice-screen --out runs/practice-checked
~~~

Read **runs/practice-checked/agreement/AGREEMENT.md**. The first-pass tool checks matching conditions, distinct declared readers, known settings and complete submitted bytes. It warns if the responses are identical. These checks cannot establish independence or exclude unrecorded retries. A withheld run needs the original verified plan. The public review command rejects a new claim of unseen access to known tasks.
