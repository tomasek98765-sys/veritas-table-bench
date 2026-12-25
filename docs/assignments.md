# Give each reader one checked assignment

[Česky](assignments.cs.md) · [Operator guide](operator.md) · [Study plans](plans.md) · [Design](assignment-design.md)

The evaluator checks the declared settings when the submissions come back. The assignment step catches a mismatch between the recorded plan and the operator's declaration **before the first call**. A later attempt to continue under a different plan or in another position fails even if the prompts are identical.

The code below is a companion to Veritas 0.3.0. It uses the same task ZIP, collector and submission format. The complete checkout and evaluator archive include solutions. Give operators the small **operator** ZIP and their own assignment only.

## Try it locally

Use Python 3.10 or newer in this trusted checkout. This exercise uses two deterministic local rules. The Czech pilot is public. Neither rule is a language model. No additional packages, network connection or credentials are needed.

~~~sh
python -BS -m tools.package_operator --out runs/kits
python -BS -m tools.territories --out runs/pilot
python -BS -m veritas study plan --suite runs/pilot/suite --packet runs/pilot/Territories-80.zip --disjoint-from all --example both --example id --out runs/planned
~~~

For the shortest rehearsal, extract **runs/kits/Veritas-0.3.0-reader-demo.zip** elsewhere and run `python -BS -m tools.assignment_demo` there. It saves seven attempts, checks progress and resumes the other 73. It uses a bundled digest only for this fixed exercise. This ZIP has no answer key. Its output is an example of the submission format.

To exercise both positions, stay in the evaluator checkout. Record the **plan digest** separately before collection. This exact example at 0.3.0 gives `872ec3aba9f2d568e51975a84757bf0974152484efab7cbb2206f055cdebfcfe`. Replace `PLAN_DIGEST` in each command with the recorded value.

~~~sh
python -BS -m tools.assign --suite runs/pilot/suite --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --reader 1 --out runs/first
python -BS -m tools.assign --suite runs/pilot/suite --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --reader 2 --out runs/second
~~~

The two folders each contain **Reader.zip** and **assignment.json**. In this example, the tasks are identical and the assignment digests differ. Each assignment includes only the selected specification, one-based reader position, task size, version, protocol and fingerprints. Set the two **assignment digests** below to the respective values printed by **tools.assign**. A digest of **requests.jsonl**, **Reader.zip** or the plan cannot replace one of these.

~~~sh
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --check
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --work runs/one --limit 7
python -BS -m tools.assigned_example --method both --assignment runs/first --sha256 FIRST_DIGEST --work runs/one --resume
python -BS -m tools.assigned_example --method id --assignment runs/second --sha256 SECOND_DIGEST --work runs/two
python -BS -m veritas study score --suite runs/pilot/suite --packet runs/pilot/Territories-80.zip --disjoint-from all --plan runs/planned/plan.json --plan-sha256 PLAN_DIGEST --run runs/one/collection/submission --run runs/two/collection/submission --html --out runs/evaluated
~~~

Open **runs/evaluated/review.html**. The ID-and-label rule gets **32/80** exact and supplies **0/48** unsupported numbers. The ID-only rule gets **16/80** exact and **16/48** unsupported numbers. Both abstain 48 times. The two rules are a test of collection and transfer. Keep them separate from the two trained classifiers in the [original pilot](territories.md).

**Try a safe failure.** Change `--method both` to `--method id` in the check command alone. It exits 2 without collecting a reply. Swapping the two completed submissions at scoring also fails, before any scores are written.

## Plan a real contribution

1. Prepare a trusted [task](submissions.md#choose-a-task) or a separate withheld suite. Choose the metric, exposure, readers and ordering before collecting responses. Check licensing and independence. Treat all five bundled tasks as public. The 864 original Depots requests also appear under Wordings. Keep their results separate.
2. Replace each `--example` argument with `--system` and a reviewed [system definition](submissions.md#describe-the-reader). Record the plan digest in a trusted location. Keep the plan, evaluator code, reference files, downloaded examples and private logs with the evaluator. Reuse the same `--suite`, all `--disjoint-from` options and any `--require-wordings` value when issuing and evaluating. For Wordings, include `--require-wordings 6`. For the development suite itself, use `--suite all` and omit the comparison with itself.
3. Generate one new folder per reader using **tools.assign**. Give that operator the folder's two data files, and deliver the assignment digest independently. Use trusted code from **Veritas-0.3.0-operator.zip**. It contains no task. See the [operator guide](operator.md) for the actual declaration, single-message callback and recovery rules. For new tasks, check data rights and provide any required credits separately without modifying the prompt bytes.
4. Receive only **run.json** and **responses.jsonl** in a distinct folder for each reader. Never run submitted code. Load the original packet, supply every folder in plan order and pass the original plan and recorded digest to **study check** or **study score**. Check **study.json** for the matched plan and **expected_digest_supplied**. Use the [contribution review](submissions.md#submit-for-review) separately before accepting a public result.
5. Verify the declared client and configuration independently. The check compares exact metadata and bytes. A recorded date, digest or successful replay cannot prove the real provider, training history, authorization, absence of retries or chronology. Confirm sensitive-data handling before sharing any material. If settings must change, preserve the original record and plan a distinct run.
