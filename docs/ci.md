# Catch a regression in a table reader

[Česky](ci.cs.md) · [Guided browser test](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en) · [Scoring](scoring.md)

Use Python 3.10+ in a Veritas 1.4 source checkout. These examples use the standard library and fresh output folders. For the installed wheel replace `python -BS -m veritas.world` with `veritas-languages`. The gate never calls a model.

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

For a two-reader test add `--max-regressions 0` to forbid losing a single exact pass. The population is every question in the test. On three questions, even two passes fall short of 67%.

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
| Candidate | Last reader, A alone or B in a pair |
| Exact | Default 100%. Compares integers before rounding |
| Invalid | Default zero. Invalid output, missing responses and reader failures remain in the denominator |
| Unsupported | Optional count of numeric answers to conflicts and unknowns |
| Regressions | Optional count of A’s exact passes lost by B. Requires two readers |
| Requests | Optional digest of the complete requests file. Required in the example. Practice workspaces with built-in rules cannot satisfy this option |

Exit **0** means all thresholds passed. Exit **1** means at least one threshold failed. Both emit aggregate JSON and, with **--out**, write **gate.json** and **junit.xml**. Exit **2** signals bad input, mismatched requests, unusable limits or a file error. An existing output folder is never overwritten.

The reports exclude input rows, model names and raw replies. The JSON still includes the request digest and counts. Check your disclosure rules before publishing them. Preserve inputs separately for replay. A digest checks the chosen packet. It cannot authenticate a model, prove independent evaluation or detect a substituted reply in an otherwise valid submission.
