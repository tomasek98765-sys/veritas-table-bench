# Contribute a reader run

[Study and limitations](study.md) · [Grading](scoring.md) · [Contributor guide](../CONTRIBUTING.md)

The single-turn protocol (`veritas-single-turn-v1`) compares readers on exactly the same text requests. You can try the entire process offline. Veritas has no model provider, keys or paid calls built in. Use only systems, inputs and outputs you have permission to use and redistribute.

## Try a complete run

From a checkout with Python 3.10 or later, use new folders for all outputs.

~~~sh
python -m veritas study prepare --out runs/public
python -m veritas study example --packet runs/public --method both --out runs/local
python -m veritas study check --packet runs/public --run runs/local --fail-on-invalid
python -m veritas study score --run runs/local --out runs/score
~~~

Open **runs/score/SUMMARY.md**. The included ID-and-name rule gets 213/500 exact, with one unsupported number and 275 abstentions. It is a deterministic worked example. A second example with `--method id` gets 162/500. Review the actual submission files in `runs/local` before integrating a reader.

## Choose a task

| Packet | Questions | SHA-256 of requests.jsonl |
| --- | ---: | --- |
| Public development suites | 500 | `ded007fe5c9e39127c08908213d554937d39b9f20ac76ef34fb0c80a20d477f5` |
| Depots replication | 864 | `4173ad666c897fcf476b72aa3f373b28700177af64be88715257213cb5042586` |

The full Veritas ZIP includes both packets in **reader-tasks/**. Extract just **Public-500.zip** or **Depots-864.zip** for the reader. From source, `study prepare` above creates the first packet. For the second run `python -BS -m tools.reproduce_study --out runs/depots` and take **runs/depots/draw/packet/**. Only **TASK.txt**, **packet.json** and **requests.jsonl** go to the reader. Keep the checkout, HTML, annotations, answers, scores and other runs separate.

The original Depots sample is now public. Choose `public` for repeat tests and `trained` for any use in training or tuning. Reserve `unseen` for a documented first run on fresh withheld data. If exposure cannot be established, choose `unknown` and present the result separately.

For a new test, record the study plan, reader revision and settings before collecting results. Store the new trusted suite separately. Use `study prepare --suite PATH --disjoint-from all --out runs/new` to reject exact reuse of questions or (ID, full label) combinations from the four development suites. Repeat `--disjoint-from` for other known sets. This cannot check training history, near duplicates or authorship. Record the digests before inference.

## Run once per question

1. Decode each JSON line as UTF-8. The only message to the reader is the verbatim **prompt** string, including the final newline. Send one prompt per fresh context. Do not add examples, system or developer instructions, model tools, web access, structured-output enforcement or information from earlier requests. Check that the interface supports these conditions first.
2. Keep one attempt for every outer **id** and its **prompt_sha256**. Record the full reply text without editing, extracting code blocks or correcting the answer ID. Do not discard failures or repeat them to improve a score.
3. Write **raw.jsonl**, one outer JSON object per request. The following is an actual line from the [saved Bayes run](../examples/study/depots/bayes/responses.jsonl). The **output** field is a string so even an invalid reply can be preserved.

~~~json
{"id":"q-0028cf044162823014cee53a","outcome":"response","output":"{\"citations\":[\"DP03-111\"],\"id\":\"q-0028cf044162823014cee53a\",\"status\":\"answer\",\"unit\":\"min\",\"value\":\"766.76\"}","prompt_sha256":"45a3f0e321d9cc12a541212f77410405d4ebbd5473eb3d91d210aa86496c5d3d"}
~~~

The four outer fields are mandatory. Use `outcome` equal to `response` whenever text was returned, including malformed text. For a missing reply use `timeout`, `transport_error`, `context_limit` or `refusal` with JSON `null` for `output`. Never convert an unusable response into a valid `abstain`. Empty, malformed and wrong-ID text fail the case. A bad or incomplete outer record invalidates the submission.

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

For Depots, substitute `runs/depots/draw/packet` wherever `runs/public` appears. Add `--suite runs/depots/draw/suite --disjoint-from all` to **check** and **score**. Both commands rebuild the task against the trusted suite. The collector only checks the envelope and metadata. It writes canonical UTF-8, sorts by request ID and preserves the raw **output** strings. The submission consists of exactly **run.json** and **responses.jsonl**. Limits are 16 KiB for the manifest and 64 MiB for the response file.

A normal check or score returns 0 for a complete run, even if some answers were unusable. Add **--fail-on-invalid** for exit 1 on unusable replies after all attempts have been counted. Exit 2 indicates an invalid input or command. A valid wrong answer affects the score without invalidating the file.

For a joint comparison, repeat **--run**. Later runs are compared with the first on each question. Use the same known exposure, interface, reader kind and prompts. Specify exact revisions and settings. Generative parameters must agree. Even when the checks pass, reviewers still need to verify that the conditions are substantively comparable. Keep historical batched runs separate.

## Submit for review

Share the two data files, packet name and digest, source revision, collection method, exposure rationale and the exact reproduction command in a pull request. Include the numbers of invalid outputs and abstentions. Identify known limitations and anyone involved in authoring or tuning the data. Reviewers should run **check** and **score** from a trusted checkout with the original packet. They do not need to execute contributor code. File hashes establish consistency with the supplied record. They do not authenticate the provider or prove the reported settings.
