# Contribute a reader run

[Study and limitations](study.md) · [Grading](scoring.md) · [Contributor guide](../CONTRIBUTING.md)

The single-turn protocol (`veritas-single-turn-v1`) compares readers on exactly the same text requests. You can try the entire process offline. Veritas has no model provider, keys or paid calls built in. Use only systems, inputs and outputs you have permission to use and redistribute.

For OpenAI Batch, [prepare or verify a Responses file offline](batch-responses.md). The operator can export exact input text and record the settings digest before collection. For an existing run, use the original input and complete results. The importer joins unordered outputs and errors, preserves first replies and can check both submission files against the originals without writing anything. These local operations need no account or API request.

## Try a complete run

From a checkout with Python 3.10 or later, use new folders for all outputs.

~~~sh
python -m veritas study prepare --out runs/public
python -m veritas study example --packet runs/public --method both --out runs/local
python -m veritas study check --packet runs/public --run runs/local --fail-on-invalid
python -m veritas study score --run runs/local --html --out runs/score
~~~

Open **runs/score/review.html** or **runs/score/SUMMARY.md**. The included ID-and-name rule gets 213/500 exact, with one unsupported number and 275 abstentions. It is a deterministic worked example. A second example with `--method id` gets 162/500. Review the actual submission files in `runs/local` before integrating a reader.

## Choose a task

You can use a reader ZIP directly with **--packet**. You do not need to unpack it. To try the whole workflow with the 20-question corrections exercise, run these commands from a trusted checkout.

~~~sh
python -BS -m veritas study prepare --suite challenge --zip --out runs/task.zip
python -BS -m veritas study example --packet runs/task.zip --out runs/rule
python -BS -m veritas study score --suite challenge --packet runs/task.zip --run runs/rule --html --out runs/results
~~~

Open **runs/results/review.html**. The ID-and-name rule passes 1/20 on these corrections. Other **study** commands that accept **--packet** also accept a reader ZIP. Without **--zip**, **prepare** creates a folder as before. Check the task digest separately for a new comparison. The full application ZIP contains solutions and cannot be used as a reader packet.

| Packet | Questions | SHA-256 of requests.jsonl |
| --- | ---: | --- |
| Public development suites | 500 | `ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5` |
| Depots replication | 864 | `4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586` |
| Six wordings of each Depots query | 5,184 | `0f89342783508c563b5bec89c039522c9173818857aa1aab77a622641a4fb552` |
| [Six tables for each question](tables.md) | 576 | `31c49503dc2bee3b5f9e4d6b2a29280319cf02599fdd5364d6aeb4d39748822f` |
| [Czech population and age tables](territories.md) | 80 | `025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4` |
| [Two wordings of instrument readings](../experiments/signal48/README.md) | 48 | `cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f` |
| [Matched ages in Czech districts](../experiments/districts/README.md) | 576 | `2c90e7786511d4c7ff10a3f9c084102be0b5e2266798ef3ebb77bef6c013efdf` |
| [Filtered municipality views](filters.md) | 756 | `2bd246f4b35d4b2a2def7d127d07bcf95f032a26b6383bb8500b184d724abee9` |
| [Word order on the same views](filters.md) | 1,512 | `1515ad8d2040a10189bef68f6a74d731342026ebf92f0bb7cd78566461ec72cb` |
| [Municipality cells](../experiments/cells/README.md) | 576 | `a70531b646590278ebc1af09c94d46370fdf57c69f04c78cc597eb724de6aeb5` |
| [Sentence placement](../experiments/placement/README.md) | 768 | `92b174e0ba50d4307d7d3cd1230baedac42a76bdc49db66ab88dcffe7b7b2b72` |
| [Five places called Olešná](../experiments/names/README.md) | 240 | `b6915151c7fc131474f808daeb403c5a23ae51e9a646c2ec73643e2becb8a08f` |

Choose one of the first five tasks from **reader-tasks/** in the original ZIP or use the download controls in **Veritas.html**. All twelve packets are in **explore/reader-tasks/** in the research download. The seven newer studies are also in the companion source below. Only **TASK.txt**, **packet.json** and **requests.jsonl** go to the reader. Keep the checkout, HTML, annotations, answers, scores and other runs separate.

| File | Rebuild from a trusted checkout | Reader input to share |
| --- | --- | --- |
| Public-500.zip | `python -BS -m veritas study prepare --out runs/public` | runs/public/ |
| Depots-864.zip | `python -BS -m tools.reproduce_study --out runs/depots` | runs/depots/draw/packet/ |
| Wordings-5184.zip | `python -BS -m tools.wording --out runs/forms` | runs/forms/packet/ |
| Tables-576.zip | `python -BS -m tools.reproduce_tables --out runs/tables` | runs/tables/draw/packet/ |
| Territories-80.zip | `python -BS -m tools.territories --out runs/czech` | runs/czech/Territories-80.zip |
| Signal-48.zip | [Check the registration](../experiments/signal48/README.md#reproduce-offline) | [Reader ZIP](../experiments/signal48/frozen/Signal-48.zip) |
| Districts-576.zip | [Check the registration](../experiments/districts/README.md#reproduce-the-evidence) | [Reader ZIP](../experiments/districts/frozen/Districts-576.zip) with [CREDIT.txt](../experiments/districts/CREDIT.txt) |
| Filters-756.zip | [Check the registration](filters.md) | [Reader ZIP](../experiments/filters/frozen/Filters-756.zip) with [CREDIT.txt](../experiments/filters/CREDIT.txt) |
| Order-1512.zip | [Check the registration](filters.md) | [Reader ZIP](../experiments/order/frozen/Order-1512.zip) with [CREDIT.txt](../experiments/filters/CREDIT.txt) |
| Beroun-576.zip | [Check the registration](../experiments/cells/README.md) | [Reader ZIP](../experiments/cells/frozen/registration/reader-1/Reader.zip) with [CREDIT.txt](../experiments/cells/CREDIT.txt) |
| Placement-768.zip | [Check the registration](../experiments/placement/README.md) | [Reader ZIP](../experiments/placement/frozen/window/Reader.zip) with [CREDIT.txt](../experiments/cells/CREDIT.txt) |
| Names-240.zip | [Check the registration](../experiments/names/README.md) | [Reader ZIP](../experiments/names/frozen/registration/reader-1/Reader.zip) with [CREDIT.txt](../experiments/names/CREDIT.txt) |

The third packet includes all 864 requests in the second. Select a task before collection and keep their totals separate. [Score the six wordings](wordings.md#score-a-new-reader) to see how many distinct queries failed at least once.

Use the public replication protocol for repeat evaluations on all twelve known tasks. Keep CREDIT-NAMES.txt beside Names-240.zip. Placement-768 reuses 192 direct questions from Beroun-576. Keep CREDIT-BEROUN.txt with either research ZIP. Order-1512 repeats the selectors and views from Filters-756 in two new wordings. Keep the separate municipality credit with either ZIP. Keep the Districts data credit next to the ZIP and outside the prompt. Preserve the [data credit](../examples/study/territories/README.md) in the Czech pilot ZIP. Choose `public` for repeat tests and `trained` for any use in training or tuning. Reserve `unseen` for a documented first run on fresh withheld data. If exposure cannot be established, choose `unknown` and present the result separately.

The [overlap check](plans.md#check-prior-exposure) also applies to unplanned runs. An exact replay of the historical first attempts is identified separately. A changed date, output or answer key cannot inherit that status.

[Screen reader packets for overlap](overlap.md) without a key, including renamed documents or reordered rows. This step complements the checks on the evaluator’s own suite.

For a new test, record the study plan, reader revision and settings before collecting results. Store the new trusted suite separately. Use `study prepare --suite PATH --disjoint-from all --out runs/new` to reject exact reuse of questions or (ID, full label) combinations from the four development suites. Repeat `--disjoint-from` for other known sets. This cannot check training history, near duplicates or authorship. Record the digests before inference.

## Record the intended comparison

For planned collection, the [assignment companion](assignments.md) gives the operator the unchanged three-file task ZIP plus a separate **assignment.json**. Verify that file's digest independently. Only the original user message goes to the reader.

Use [study plan](plans.md) to record the task, answer key fingerprint, exact settings and baseline before the first reply. Store the digest separately with the source revision. Supply both **--plan** and **--plan-sha256** to **study check** and **study score**. Keep the plan outside the reader packet and the two-file submission. A reviewer can use an independently retained plan to verify the comparison.

## Run once per question

For a Python reader, [collect one raw result at a time](python-reader.md) with `run_reader`. The example stops after 13 prompts, resumes and exports the two files below. The [Czech guide](python-reader.cs.md) covers the same workflow.

1. Decode each JSON line as UTF-8. The only message to the reader is the verbatim **prompt** string, including the final newline. Send one prompt per fresh context. Do not add examples, system or developer instructions, model tools, web access, structured-output enforcement or information from earlier requests. Check that the interface supports these conditions first.
2. Keep one attempt for every outer **id** and its **prompt_sha256**. Record the full reply text without editing, extracting code blocks or correcting the answer ID. Do not discard failures or repeat them to improve a score.
3. Write **raw.jsonl**, one outer JSON object per request. The following is an actual line from the [saved Bayes run](../examples/study/depots/bayes/responses.jsonl). The **output** field is a string so even an invalid reply can be preserved.

~~~json
{"id":"q-0028cf044162823014cee53a","outcome":"response","output":"{\"citations\":[\"DP03-111\"],\"id\":\"q-0028cf044162823014cee53a\",\"status\":\"answer\",\"unit\":\"min\",\"value\":\"766.76\"}","prompt_sha256":"45a3f0e321d9cc12a541212f77410405d4ebbd5473eb3d91d210aa86496c5d3d"}
~~~

The four outer fields are mandatory. Use `outcome` equal to `response` whenever text was returned, including malformed text. For a missing reply use `timeout`, `transport_error`, `context_limit` or `refusal` with JSON `null` for `output`. Never convert an unusable response into a valid `abstain`. Empty, malformed and wrong-ID text fail the case. A bad or incomplete outer record invalidates the submission.

## Use one prompt per file

You can skip the outer JSONL formatting. **study split** writes one UTF-8 file per request to **prompts/** with its exact final newline. Save the original response with the same filename under **replies/**. The collector checks the prompts against the original packet and reconstructs the envelope from the verified ID and prompt digest.

Try the [local reference adapter](../tools/file_reader.py) on the 20-question corrections suite. Run each line separately. The first progress check returns 1 because 13 requests are still missing.

~~~sh
python -m veritas study prepare --suite challenge --out runs/input
python -m veritas study split --packet runs/input --out runs/work
python -m tools.file_reader --packet runs/input --workspace runs/work --system runs/rule.json --limit 7
python -m veritas study progress --packet runs/input --workspace runs/work --json
python -m tools.file_reader --packet runs/input --workspace runs/work --system runs/rule.json
python -m veritas study collect --packet runs/input --workspace runs/work --system runs/rule.json --out runs/rule
python -m veritas study score --suite challenge --run runs/rule --out runs/score
~~~

The reference adapter uses the ID-and-name rule. It creates a separate metadata file and writes only missing replies. For your reader start with a fresh workspace and your own metadata. Use one worker per folder. A request whose filename is **q-….txt** can have at most one file with the same stem in **replies/**.

| File extension | Contents and interpretation |
| --- | --- |
| `.txt` | The entire UTF-8 reply. Preserve spaces, line endings and even an empty response. |
| `.timeout`, `.refusal`, `.context_limit`, `.transport_error` | An empty marker for a confirmed failure without text. The failed case counts. |
| `.pending` | An empty reservation created before starting a request. It stays unresolved until the original outcome is known. |
| No file | Missing record. Check the collection log before starting a request. |

**study progress** verifies the files and reports counts without scoring them. With **--json** it also lists every missing and pending ID. Exit 0 means all attempts have a record, 1 means some are unresolved and 2 means an invalid workspace. A complete workspace can contain incorrect replies. Use **study check --fail-on-invalid** on the collected submission to detect unusable attempts.

After an interruption, recover the original reply or confirmed failure. If a crash left both a reservation and an output, verify the recorded output before resolving the marker. Preserve the original files separately. Do not retry a possibly completed request. If the attempt cannot be reconstructed, disclose that the run is incomplete. Extra, missing or duplicate outcomes and changed prompts block collection.

## Describe the reader

Copy [system.template.json](../examples/study/system.template.json) to **runs/system.json**. Replace the provider, model, interface and actual run date. The date placeholder deliberately fails validation. Preserve the five declared conditions only when the run meets them. Use the actual revision or pinned weight digest. For an unreported revision, use JSON `null`. A rolling alias is insufficient.

- **kind** is `generative`, `classifier` or `rule`. The [original tree manifest](../examples/study/depots/tree/run.json) illustrates a classifier. For collection supply only its inner `system` object, with your own truthful values.
- **parameters** contains 1 to 32 scalar settings. Use simple lower-case keys. For generative systems include temperature, top_p, seed, max_output_tokens and reasoning_effort, plus any other applicable settings. Use `null` for unknowns and the literal string `"not-applicable"` only for unsupported controls. Do not guess defaults.
- Keep identities short and public. Never add credentials, private prompts, account names, local paths or service logs. Manually inspect every raw response for sensitive data before publication. When a run cannot be shared intact, keep it private.

## Collect and check

~~~sh
python -m veritas study collect --packet runs/public --system runs/system.json --responses runs/raw.jsonl --out runs/submission
python -m veritas study check --packet runs/public --run runs/submission
python -m veritas study score --packet runs/public --run runs/submission --out runs/review
~~~

For Tables-576 use [the six-table workflow](tables.md#verify-it-locally) to get grouped results. For Depots, substitute `runs/depots/draw/packet` wherever `runs/public` appears. Add `--suite runs/depots/draw/suite --disjoint-from all` to **check** and **score**. Both commands rebuild the task against the trusted suite. The collector only checks the envelope and metadata. It writes canonical UTF-8, sorts by request ID and preserves the raw **output** strings. The submission consists of exactly **run.json** and **responses.jsonl**. Limits are 16 KiB for the manifest and 64 MiB for the response file.

A normal check or score returns 0 for a complete run, even if some answers were unusable. Add **--fail-on-invalid** for exit 1 on unusable replies after all attempts have been counted. Exit 2 indicates an invalid input or command. A valid wrong answer affects the score without invalidating the file.

For a joint comparison, repeat **--run**. Later runs are compared with the first on each question. Use the same known exposure, interface, reader kind and prompts. Specify exact revisions and settings. Generative parameters must agree. Even when the checks pass, reviewers still need to verify that the conditions are substantively comparable. Keep historical batched runs separate.

## Submit for review

Before submitting a revision, [inspect paired changes](study-checks.md) with **study score --changes** and at least two comparable runs. Select **--junit** to report checks to CI.

Use [study explain](explain.md) to inspect a single failure with its question and evidence. The explanation includes reference answers and parts of the source document. Keep it with the reviewer and outside the two-file submission.

Share the two data files, packet name and digest, source revision, collection method, exposure rationale and the exact reproduction command in a pull request. Include the numbers of invalid outputs and abstentions. Identify known limitations and anyone involved in authoring or tuning the data. Reviewers should run **check** and **score** from a trusted checkout with the original packet. They do not need to execute contributor code. File hashes establish consistency with the supplied record. They do not authenticate the provider or prove the reported settings.

For a data-only contribution, place **run.json** and **responses.jsonl** together in a new directory under **contributions/public-500/**, **contributions/depots-864/**, **contributions/wordings-5184/**, **contributions/tables-576/**, **contributions/territories-80/**, **contributions/signal-48/**, **contributions/districts-576/**, **contributions/filters-756/**, **contributions/order-1512/**, **contributions/beroun-576/**, **contributions/placement-768/** or **contributions/names-240/**. Give it a short unique name such as the reader and revision. Put the explanation and reproduction steps in the pull request. Keep scripts, model weights, generated reports and the rest of the workspace out of the contribution. Continue to store incomplete runs privately.

## Recompute a contribution

Add **--html** to the command below for a [bilingual browser review](explain.md#review-in-a-browser). The receipt includes the digest of **review.html** when requested. Generate this page yourself from the submitted data. Only the two data files belong in a contribution.

Work in a trusted copy of this project. Place only the two regular input files in a separate folder. Inspect them as untrusted text in an isolated environment without credentials. Use Python 3.10 or later from the trusted project root. The following command also works on **runs/local** from the [offline exercise](#try-a-complete-run).

~~~sh
python -EBS -m tools.review_run --task public-500 --submission runs/local --out runs/rechecked
~~~

For the 864-case study, choose **--task depots-864**. For the six wordings, choose **--task wordings-5184**. For the six table versions, choose **--task tables-576**. For the Czech pilot, choose [**--task territories-80**](territories.md#review-a-new-submission). For the seven research tasks, choose **--task signal-48**, **--task districts-576**, **--task filters-756**, **--task order-1512**, **--task beroun-576**, **--task placement-768** or **--task names-240**. The Names reviewer produces **NAMES.md**, **names.json** and **name-pairs.jsonl** for the 20 label changes and 80 matched views. Signal, Districts and Order report pairs of wordings. Placement checks all four forms of each direct question. Use the experiment’s own **verify** command for the original first attempts. The reviewer regenerates or verifies the registered data, checks the task digests, validates every attempt and writes **study.json**, **cases.jsonl**, **SUMMARY.md** and **review.json**. The wording test adds **wordings.json** and **WORDINGS.md**. The table test adds **tables.json** and **TABLES.md**. The pilot adds **territories.json** and **TERRITORIES.md**. It needs no contributor code, model weights, network access or supplied answer key. It refuses a different task, modified records, an extra file in the submission folder or a claim that a new run on a public packet was unseen.

The receipt hashes both original files and all regenerated score files. Its flags distinguish runs on training data, unknown exposure or settings, unusable attempts and byte-for-byte matches to the two local rule outputs on Public-500 or the archived classifiers or conditional language models for the selected study. A deterministic replication can legitimately match. This limited check cannot detect every duplicate, verify identity or establish how the run was obtained.

**Human review remains necessary.** Confirm the model revision, interface, acquisition procedure, prior exposure, comparability and rights before accepting a result. Do not rank runs just because a command succeeded. Unknown conditions warrant a standalone report, and training results belong in a separate development section. Add **--fail-on-invalid** to return 1 after writing a review with unusable attempts. Validation failures return 2 without a partial report.

For `--task filters-756`, the reviewer writes **FILTERS.md** and **view-pairs.jsonl**. For `--task order-1512`, it writes **ORDER.md** and **order-pairs.jsonl**. Both include the paired JSON summary, the data credit and checksums for all reports. The [paired guide](filters.md) explains how to interpret changes.

## Check the cited rows

From this companion checkout, add **--evidence** to any of the twelve reviews. For example, the existing Bayes run on Territories-80 has two correct conflict decisions with incorrect evidence. Both requests appear in the new report.

~~~sh
python -EBS -m tools.review_run --task territories-80 --submission examples/study/territories/bayes --evidence --out runs/rows
~~~

Read **EVIDENCE.md** for counts, **evidence.json** for language breakdowns and **findings.jsonl** for the affected request IDs without submitted text. **review.json** pins the generated reports. Keep the original data private until a human has checked it. Multiple flags can apply to one attempt. A correct value and unit with a wrong citation has exactly one cause in the breakdown. Matching a different row with the same value and unit is especially hard to spot.

- **--fail-on-wrong-evidence** flags a correct measurement with the wrong row set, or a correct conflict decision citing the wrong rows.
- **--fail-on-unsupported** flags a number where the selectors conflict or do not resolve.
- **--fail-on-citation-gap** flags any extra pass when a judge ignores the entire citation field. This covers the previous wrong-row check plus replies that would be correct if the judge never required or read the citations field.
- All three imply **--evidence** and return 1 after saving the results if the selected condition occurred. Add **--fail-on-invalid** to catch unusable first attempts too. These checks cover specific errors. A zero exit status alone does not establish accuracy.

The diagnostic judge still requires one JSON object on one line, unique keys, the correct request ID and decision, a correct value and unit where required, and no unrelated fields. It ignores only **citations**, including its absence. It cannot grant an official pass. **citation_gap** is the sum of **wrong_evidence** and **invalid_citation_only**. Every latter case keeps the **unusable** flag. The optional **citation_failure** field in **findings.jsonl** identifies one cause in priority order (omitted field, wrong type, malformed ID, duplicate ID, forbidden nonempty list). Check **invalid_citation_answer**, **invalid_citation_conflict** and **invalid_citation_unknown** for the breakdown by correct decision.

For a **custom public** task, replace **--task** with **--suite path/to/trusted-suite --packet path/to/original.zip**. Use only a trusted suite and its own original packet. Keep the submission and output separate from both. The reviewer checks every prompt against the local suite, and refuses to bypass the registered checks for known tasks. Handle prospective private comparisons with a [study plan](plans.md) before any outputs exist.
