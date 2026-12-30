# Catch a regression in a table reader

[Česky](ci.cs.md) · [Guided browser test](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en) · [Scoring](scoring.md)

Use Python 3.10+ in a Veritas source checkout (1.6 or later). These examples use the standard library and fresh output folders. For the installed wheel replace `python -BS -m veritas.world` with `veritas-languages`. The gate never calls a model.

## See both outcomes locally

Take two deterministic rules over the same 24 prompts in Czech and English. A trusts the ID and gets 12 right. B checks the name too and gets 24 right. This example tests the pipeline with synthetic predictions. It measures no AI.

~~~sh
python -BS -m veritas.world build --demo --languages cs,en --out runs/packet
python -BS -m veritas.world practice --demo --languages cs,en --out runs/controls
python -BS -m veritas.world gate runs/packet/workspace.json --answers runs/controls/practice-id.jsonl runs/controls/practice-both.jsonl --requests-sha256 43bff7a11c496fd66ef8589b51768ddc28c123e5459f4f02dc96706ae704a45f --max-unsupported 0 --max-regressions 0 --out runs/accepted
~~~

The last command exits **0**. Open **runs/accepted/gate.json**. B gains 12 exact passes without losing any. Reverse the order to check that a regression really stops the build.

~~~sh
python -BS -m veritas.world gate runs/packet/workspace.json --answers runs/controls/practice-both.jsonl runs/controls/practice-id.jsonl --requests-sha256 43bff7a11c496fd66ef8589b51768ddc28c123e5459f4f02dc96706ae704a45f --max-unsupported 0 --max-regressions 0 --out runs/rejected
~~~

Expect exit **1**, 12 lost passes and 12 unsupported numeric answers. The same 12 questions account for both counts. In **runs/rejected/junit.xml**, three of four checks fail. A raw format error is a separate failure and earns no credit.

## Anchor-72

Use series II for this example. The [first series](../experiments/anchor/interrupted/README.md) contains an unresolved attempt.

Recheck the [recorded replies](../experiments/anchor/RESULTS.md) without a model. After verifying all attempts, import the 12 English ferry pairs from configuration A (Qwen2.5-0.5B). The folder letter identifies the model. The two capture files identify the original and modified instructions.

~~~sh
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m veritas.world diagnose runs/anchor/A/ferries/en/blank.json --answers runs/anchor/A/ferries/en/captures/A.jsonl runs/anchor/A/ferries/en/captures/B.jsonl --requests-sha256 0bc8d39c52b9c504a01cefbf03495b5daa3a647eef6b3703ab654f8cf6f0f1b2 --out runs/ferries
python -BS -m veritas.world gate runs/ferries/test.json --requests-sha256 0bc8d39c52b9c504a01cefbf03495b5daa3a647eef6b3703ab654f8cf6f0f1b2 --max-regressions 0 --max-new-unsupported 0 --max-invalid 0 --out runs/ferries-policy
~~~

**Expected exit code 1.** B passes 0/12. Eleven replies are invalid. In [f08](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#en), both replies say `0 km` with no citation. Only B has the correct question ID, so only B adds to the strict count of unsupported numbers. Both replies fail.

The final command applies a deliberately strict policy. `--max-new-unsupported 0` catches that change. `--max-invalid 0` also catches replacements that disappear from the count because B is invalid. Keep **diagnostics.json** private and review aggregate outputs before sharing them in CI. [Compare your own prompts and run locally](prompt-trials.md).

## Relay-48

[Replay a pair of recorded readers](../experiments/relay/RESULTS.md) without a model or API. From the repository root, `python -BS -m experiments.relay.verify --out runs/relay` validates all five readers and creates two tests for the guide. Each language has a separate **reader/** directory with only the requests and a **captures/** directory with the original replies. The guide evaluates all five. A CI gate checks the final reader and uses the first one as the baseline for regressions.

## Meter-24

[Open four recorded tests](https://tomasek98765-sys.github.io/veritas-table-bench/meters/) · [SmolLM2 records](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/RESULTS.md) · [Qwen3 follow-up](https://github.com/tomasek98765-sys/veritas-table-bench/blob/studies/guided-meters-qwen-1.4.0/experiments/meters/RESULTS.md)

These public examples came from the released 1.4.0 guide. Two fictional meters show 8.25 kWh. A reply that gives only the number and unit can hide the difference between selecting VX-14, selecting VX-41 and missing a conflict between them.

To see an actual threshold failure, download the **SmolLM2** English test as **Meter-24-smol-en.json**. Run `python -BS -m veritas.world gate Meter-24-smol-en.json --max-unsupported 0 --max-regressions 0`. Expect exit **1**. B got zero exact passes and made eight unsupported numeric claims in 12 English questions. Neither reader lost a pass to the other. Checking only for regressions would hide the problem.

The prompt digest for this English file is `0d817212e92a8a814d4f5b9996cd65f2b69d3ae37c4590ba95b0cd5e3802da38`. The [registered request file](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/requests.jsonl) puts 12 Czech requests first and then those 12 English requests. Replay needs no model access.

## Use your own input

Save this UTF-8 sample as **readings.csv**. The first column holds two different IDs, including a leading zero.

~~~csv
Key;Reading;Location;Internal
071;99,32;Station A;skip this
71;99,32;Station B;skip this too
~~~

~~~sh
python -BS -m veritas.world build --table readings.csv --separator semicolon --columns Key Location Reading --fixed-unit kPa --decimal-comma --languages en --out runs/readings
~~~

Inspect **runs/readings/reader/requests.jsonl**. The three selected columns plus a fixed unit appear in the prompts. The internal notes are excluded. Review every row before sending the reader file to a model. Keep the workspace private. Approve the exact SHA-256 of the requests independently before collecting predictions. Pin that value in trusted configuration. Use the same prompts and settings for both readers.

For a completed browser test, use **Save private test**. Keep the first replies unedited, including failures. A test in progress can be resumed in the browser.

~~~sh
python -BS -m veritas.world gate Veritas-test.json --min-exact 90 --max-invalid 0 --max-unsupported 0 --out runs/checked
~~~

For two to five readers add `--max-regressions 0` to forbid losing a single exact pass. The population is every question in the test. On three questions, even two passes fall short of 67%.

## Optional review checks in the 1.7 preview

With a completed test, add `--min-selectors 20` to require at least 20 distinct questions. Repeated presentations and languages count once. `--max-visible-unsupported 0` also checks numbers in otherwise valid responses with wrong IDs on missing or conflicting data. `--max-new-visible-unsupported 0` compares the first and last reader for those visible numbers and requires both readers. Keep the existing strict checks alongside them. A malformed response can conceal a risk. [Read the paired review](review.md) first.

## Prepare a stability test from Python

~~~sh
python -BS -m veritas.world guide --demo --language en --mode stress --out runs/stability-en
python -BS -m veritas.world guide --demo --language cs --mode stress --out runs/stability-cs
~~~

Run the English command, the Czech command, or both. Each creates 12 prompts. Open **runs/stability-en/test.json** in the guide or use only **runs/stability-en/reader/requests.jsonl** for collection. The Czech files are in **runs/stability-cs/**. Each request has a routing ID beginning with `v-` and a request hash. Keep those fields on the outer capture record. Give the reader only the decoded `prompt` string. Its inner question has an ID beginning with `r-`. The model must echo that ID in its first reply. Keep the two IDs separate. Repeated IDs inside prompts are intentional. Never align captures by row number or by the echoed ID alone.

Use `--mode stress-six` or `--mode stress-all` to expand the larger sets. To score captured outputs, repeat the same command with `--answers A.jsonl B.jsonl`, an independent `--requests-sha256` value and a new output directory. You can supply one to five files, one per reader, in the order to compare. Each file needs complete, ordered raw captures. The output includes a private **test.json**, a detailed **report.json** with the key and **metrics.json** with count and denominator pairs in reader order.

The options `--max-citation-errors` and `--max-wrong-evidence` set separate limits on replies with citation errors and correct values with correct units but faulty citations. A stability test also supports `--max-order-flips` and `--max-wording-flips`. A change in either direction counts. Results in the gate refer to the last reader, with the first as the baseline for lost passes. Each limit is a count unless explicitly a percentage.

## Use a CI step

This example assumes a Linux runner with Python, the trusted Veritas checkout, a private blank workspace, complete predictions in the workspace format, and an independently approved digest in the environment. Keep the input files out of the public repository, untrusted pull requests and uploaded artifacts.

~~~yaml
- name: Check both readers on the approved requests
  run: |
    python -BS -m veritas.world gate private/workspace.json \
      --answers private/baseline.jsonl private/candidate.jsonl \
      --requests-sha256 "$APPROVED_REQUESTS_SHA256" \
      --min-exact 90 --max-invalid 0 --max-unsupported 0 --max-regressions 0 \
      --out "$RUNNER_TEMP/checked"
~~~

| Check | Policy |
| --- | --- |
| Candidate | Last reader, from A alone to E in a five-reader test |
| Exact | Default 100%. Compares integers before rounding |
| Invalid | Default zero. Invalid output, missing responses and reader failures remain in the denominator |
| Unsupported | Optional count of numeric answers to conflicts and unknowns |
| Newly unsupported | `--max-new-unsupported` counts cases where the last reader gives a valid number for a conflict or missing selector and A did not. This includes pairs where both replies fail |
| Citation errors | Optional count of valid replies with missing or misused evidence |
| Right value, wrong evidence | Optional count of exact values and units with a missing or incorrect citation |
| Stability | Optional maximum number of pass changes on each axis. Requires the four-variant design |
| Regressions | Optional count of A’s exact passes lost by the last reader. Requires at least two readers |
| Requests | Use the complete request file digest for a standard test. For a prompt trial, use the combined digest of the ordered prompt sets and retest targets. Built-in practice rules cannot satisfy this option |

Exit **0** means all thresholds passed. Exit **1** means at least one threshold failed. Both emit aggregate JSON and, with **--out**, write **gate.json** and **junit.xml**. Exit **2** signals bad input, mismatched requests, unusable limits or a file error. An existing output folder is never overwritten.

The reports exclude input rows, model names and raw replies. The JSON still includes the request digest and counts. Check your disclosure rules before publishing them. Preserve inputs separately for replay. A digest checks the chosen packet. It cannot authenticate a model, prove independent evaluation or detect a substituted reply in an otherwise valid submission.
