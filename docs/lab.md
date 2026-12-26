# From one CSV to a verified comparison

[Česky](lab.cs.md) · [Reader instructions](operator.md) · [Input overlap](overlap.md) · [Verify returns](returns.md) · [Compatibility](compatibility.md)

Extract the complete ZIP. Run these commands in the folder containing **Lab.py** using Python 3.10 or later. A source checkout uses `python -BS -m tools.lab` in place of `python -IBS Lab.py`. For a source checkout, keep all inputs and outputs outside version control, for example under **runs/**. If Python is called `python3` or `py -3` on your system, use that name. No package installation, network access or credentials are needed. Choose a new output folder each time.

## Run the whole example

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html** and select **Inspect original replies**. Use **Explore the CS/EN pairs** to find cases where a system fails in both languages. These two rules use the visible table and question only. Neither is an AI model.

| Check | A · ID only | B · ID and label |
| --- | ---: | ---: |
| Ordinary lookups | 8/8 | 8/8 |
| Conflicting ID and name | 0/8 | 8/8 |
| Missing selector | 4/8 | 8/8 |
| All requests | 12/24 | 24/24 |
| Both languages correct | 6/12 | 12/12 |

Rule A returns a number whenever the ID exists, even if the name contradicts it or is missing. In each of its 12 failures, the number appears in the cited row. Try checking the ID and name in that row against the entire request. A number-only test on the eight ordinary lookups misses every failure.

## Pause, resume and reproduce

Start another exercise. Save the **project SHA-256** printed before the first attempt outside the project. Replace each `PROJECT` below with those 64 characters. This is different from the registration digest and each assignment digest.

~~~sh
python -IBS Lab.py practice --out paused --limit 7 --lang en
python -IBS Lab.py status --project paused --sha256 PROJECT --lang en
python -IBS Lab.py resume --project paused --sha256 PROJECT --lang en
~~~

Expect seven recorded replies per rule and 17 more per rule after resuming. Save the **result SHA-256** separately. Replace `RESULT` below. The verifier checks the practice logs, rebuilds every result file from the original replies and compares all bytes. It makes no new calls. If the run spans midnight, the original session dates stay attached to the replies.

~~~sh
python -IBS Lab.py verify --project paused --sha256 PROJECT --result-sha256 RESULT --lang en
~~~

Use one writer at a time. If an attempt was interrupted after the call marker, `status` shows its request ID and `resume` stops before running either rule. Preserve the folder. For a disposable rule rehearsal, start a new one in a different folder. For an actual reader, use the [operator recovery procedure](operator.md) to record only a known original outcome. Never replace a first attempt with a retry.

## Try your own data

Use a small non-sensitive UTF-8 CSV with this exact header, distinct IDs and names, periods in decimal numbers and at least two rows. Double quotes in names are reserved for the questions. This example uses a different table from the supplied exercise. Save it as **local.csv**.

~~~csv
id,label,value,unit
R-11,Quartz,18.5,g
R-12,Opal,18.5,g
R-13,Beryl,6.4,g
~~~

~~~sh
python -IBS Lab.py practice --table local.csv --out local-demo --lang en
~~~

Each row produces three decisions in two languages. Each request includes the full table. Use a CSV up to 1 MiB and keep the resulting packet within 64 MiB. Keep all rehearsed tables in development. If you have existing reader packets, [check for reuse](overlap.md) before registration as well.

## Plan two separate readers

1. Use distinct authorized rows in **fresh.csv**. Verify the source, units, translations and permission to disclose each table. Prepare one [system description](../examples/study/system.template.json) per reader. Omit the date while planning. Declare the actual provider, model, revision, interface, settings and exposure. Use the same evaluation conditions. The first file is the baseline.
2. Run the review command. Give an authorized independent reviewer only **forms/Review.html**. Compare their saved **review.json** with the trusted reference. Keep their review record privately. See the [review guide](key-review.md) for what it can establish.

~~~sh
python -IBS Lab.py review --table fresh.csv --out forms --lang en
python -IBS Lab.py plan --table fresh.csv --system a.json --system b.json --key-review review.json --disjoint-from local-demo/suite --out study --lang en
~~~

For development without a reviewer omit `--key-review review.json` and record that limitation. Supply each extra development suite with `--disjoint-from` in the same order at every step. The example uses **local-demo/suite**. The registration checks the twelve earlier tasks, built-in development data, the bundled practice example and Values-96. A match can stop registration even when only selectors overlap. A pass cannot prove independence, ownership, prior exposure or timing.

3. Save the project digest outside **study** before giving anyone the tasks. Use this new digest for `STUDY` below. Each operator receives only **study/registration/reader-1** or **study/registration/reader-2**, plus their separate assignment digest over a trusted channel. The folders contain identical reader ZIPs and distinct assignment records. Never share **study** itself. It includes the source table and reference key.
4. Use the [assignment instructions](assignments.md) with a separately authorized implementation. Use a fresh context for each exact user message. Keep the first response even if malformed. Record missing replies explicitly. Lab never calls a provider. Return only **run.json** and **responses.jsonl** per reader, outside the project, in folders **one** and **two**. Do not execute code from a contributor.
5. To bind submissions to independently saved digests, follow [Verify returns](returns.md) before transfer. For a comparison without these optional receipts, score the two folders in registration order. Save the result digest as `SCORED` and recheck it. The saved result includes both original submissions. Protect it like the source data.

~~~sh
python -IBS Lab.py score --project study --sha256 STUDY --disjoint-from local-demo/suite --run one --run two --out scored --lang en
python -IBS Lab.py verify --project study --sha256 STUDY --disjoint-from local-demo/suite --result scored --result-sha256 SCORED --lang en
~~~

## Read the result

- **index.html** opens the summary. **audit/review.html** shows the questions, references and replies. **Pairs.html** traces gains, losses and language switches. Each pair counts once. The two questions are related.
- **audit/criteria/CHECKS.md** compares three citation requirements. Only the exact rule is the benchmark score. **audit/junit.xml** includes every failure, even in a verified result.
- Add `--fail-on regression` or `--fail-on new-unsupported` to `score` or `verify` to flag any lost pass or newly unsupported number in B. Exit 0 means the requested step succeeded, including an intentional pause. Exit 1 means a selected check triggered after a valid comparison. Exit 2 means invalid input or an unsuccessful step. Keep the first saved report.
- Use the [registration guide](fresh-study.md) for other question designs. Use [the contribution guide](submissions.md#submit-for-review) before sharing any authorized evidence. No command here uploads data.
