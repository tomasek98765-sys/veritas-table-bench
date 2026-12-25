# Record a comparison before collecting replies

[Run a reader](submissions.md) · [Check regressions](study-checks.md) · [Read the original study](study.md)

Which system is the baseline? Are the same questions, answer key and settings still in use? Save a **study plan** while the answers are still unknown, then check every submission against that plan. The plan describes the experiment. It contains no replies, reference answers or paths to open.

For new studies in the companion checkout, [register the whole comparison](fresh-study.md) to include Signal-48 and Districts-576 in the overlap checks and produce individual assignments. The core 0.3.0 commands below preserve the original comparison rules.

## Try it offline

Use Python 3.10 or later from the project root and new output folders. These two small rules use the 500 public development questions. No key, network connection or model is needed.

~~~sh
python -BS -m veritas study prepare --out runs/input500
python -BS -m veritas study plan --packet runs/input500 --example id --example both --out runs/plan
~~~

Read **runs/plan/PLAN.md**. Save the **Plan SHA-256** from the terminal separately. In both commands below replace `SAVED_DIGEST` with those **64 characters**, without quotes or spaces. Check before collecting the first reply, then score both runs in the same order.

~~~sh
python -BS -m veritas study check --packet runs/input500 --plan runs/plan/plan.json --plan-sha256 SAVED_DIGEST
python -BS -m veritas study example --packet runs/input500 --method id --out runs/id
python -BS -m veritas study example --packet runs/input500 --method both --out runs/both
python -BS -m veritas study score --packet runs/input500 --plan runs/plan/plan.json --plan-sha256 SAVED_DIGEST --run runs/id --run runs/both --changes --out runs/compared
~~~

Open **runs/compared/SUMMARY.md**. Expect **162/500** exact for ID only and **213/500** for ID and label. The change of 51 comes from **101 gains and 50 losses**. The lists in **changes.json** identify those requests. Try swapping the two `--run` arguments with a fresh output path. Veritas exits 2 before writing scores because that would reverse the baseline.

[Check each assignment before the first call](assignments.md) · [Česky](assignments.cs.md)

## Prepare a new comparison

1. **Task author.** Keep a new [suite](usage.md#write-your-own-questions) and answer key separate from all readers. Have another person check each intended answer, any ambiguous wording and each citation before collection. Record who wrote the material, how it was sampled, which data were used for development and when the readers were frozen.
2. **Reader owners.** Supply one [system JSON](submissions.md#describe-the-reader) per reader. Remove the `date` field for planning. Use a known revision, all applicable settings and a truthful exposure declaration. Plans require these details even for one reader. When a detail is unavailable, document it and [score that run separately](submissions.md#collect-and-check).
3. **Evaluator.** Set the baseline first. Use the same protocol, kind, interface and exposure for every reader, and identical parameters for generative systems. With the trusted suite in **data/new** and the two systems in **runs/a.json** and **runs/b.json**, run the commands below. Add `--require-wordings 6` throughout if every query in each language has six phrasings. Repeat `--disjoint-from` for additional development suites.

~~~sh
python -BS -m veritas study prepare --suite data/new --disjoint-from all --out runs/task
python -BS -m veritas study plan --suite data/new --disjoint-from all --packet runs/task --system runs/a.json --system runs/b.json --out runs/locked
python -BS -m veritas study check --suite data/new --disjoint-from all --packet runs/task --plan runs/locked/plan.json --plan-sha256 SAVED_DIGEST
~~~

Keep the exact evaluator source revision and the digest of **plan.json** in an independently retained, dated record before collection. A reviewer can keep that record without seeing the questions. Recalculating a digest from an incoming plan only checks that copy against itself. Keep your scoring and disclosure rules with the record, including any [CI policies](study-checks.md) chosen in advance.

4. **Collector.** Give each reader only **runs/task/**. Use one message per request in a fresh context, with no additional instructions, tools, retries or edits. Preserve every first attempt, including refusals, timeouts and invalid text. Add the actual `date` to a copy of each system description and [collect the two submissions](submissions.md#collect-and-check) in **runs/first** and **runs/second**.
5. **Reviewer.** Check the original plan digest and all runs in the original order. Use the trusted source, suite and packet. Keep the same development and wording options.

~~~sh
python -BS -m veritas study score --suite data/new --disjoint-from all --packet runs/task --plan runs/locked/plan.json --plan-sha256 SAVED_DIGEST --run runs/first --run runs/second --changes --out runs/results
~~~

The primary score counts exact passes over **every request**. It requires the right decision, all required citations and the correct number and unit where applicable. Unusable replies fail. Report invalid replies, missing-data and conflict results alongside accuracy. Keep exploratory analyses separate. If a setting or task needs to change, retain the original plan and outputs, document the deviation and create a separate plan for a new run.

## What a match establishes

| Check | Scope |
| --- | --- |
| Task | Exact request bytes and a separate fingerprint of the hidden questions, selectors and answers. A new answer key changes the latter even if all visible prompts match. |
| Protocol | Veritas version, protocol identifier, primary metric, baseline, required number of wordings and checked development sets. Keep the source commit separately to identify the exact code. |
| Systems | All declared settings and identities, including order. A valid collection date is required on the submission and excluded from the plan. |
| Overlap | `--disjoint-from` rejects repeated question text or the same ID and full label anywhere among rows and selectors. Text and labels ignore case and whitespace differences. IDs are case-sensitive. Overlap checks apply Unicode NFC to all three fields. Prompts and grading retain the original text. |
| Unseen | Plans and completed submissions marked `unseen` are checked against 500 development questions, 5,184 public Depots wordings, 432 Depots ID and label combinations, 96 Tables-576 questions, 312 Tables-576 ID and label combinations, and the 80 questions and 14 code/name combinations in [Territories-80](territories.md). The checks include absent selectors. |

The evaluator reconstructs the canonical plan from local data. The result in **study.json** records the plan digest and `expected_digest_supplied`. Without `--plan-sha256` the local match has no separately supplied digest. A mismatch fails with exit 2 before writing results. A successful check without runs only validates the setup.

These checks cannot establish when a plan was made, who authored a dataset, whether a reader saw related material, or which model actually answered. Near duplicates and training exposure require separate investigation. Replaying an archived run today cannot retroactively register the original experiment.

## Check prior exposure

The 864 original Depots requests occur again in the six-wording task. [Tables-576](tables.md) adds 96 questions, each repeated across six tables. The Czech pilot adds 80 questions. The overlap check covers **5,860 distinct public questions** in total. It checks the question even if a contributor has attached different rows or annotated a different target. For example, removing “II” from a selector while retaining the original “High Depot II” question still reuses the text.

**study collect** preserves the attempt data and checks its format. Use **study check** with the trusted suite, packet and each **--run** to check exposure. **study score** and **study explain** perform the same check, even without a plan. An overlapping `unseen` declaration exits 2 before writing results. Preserve the original files, investigate and correct the declaration if necessary. Use `public` for a replication, `trained` for data used in training or tuning, or `unknown` when exposure cannot be established.

For a submission marked `unseen`, inspect **exposure_check** in **study.json**.

| Status | Meaning |
| --- | --- |
| `no_known_overlap` | No exact match against the registered data under the comparison rules above. Verify authorship, independence and any prior access separately. |
| `archived_replay` | The entire task, references and supplied run files match the original Depots-864 or Tables-576 records. See `archive` to identify the task. The historical label describes those first attempts. These data are public now. |

Both statuses require human review. Only the two exact archived records per original task can be replayed with their original declaration. A new plan or a contribution to the public task cannot claim that exception. A new evaluation with the same systems should use the public setting and a fresh run record.
