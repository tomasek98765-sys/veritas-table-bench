# Prepare and verify a Responses batch offline

[Česky](batch-responses.cs.md) · [Reader declarations](submissions.md#describe-the-reader) · [Verify the evidence](submissions.md#check-the-cited-rows)

Prepare an OpenAI Batch text input from local prompts and a system plan. To check a previous run, use its original input and complete results for `/v1/responses`. Both tools work offline with UTF-8 JSONL files. They need no account or API key and never upload data or retry a request.

**Validation status.** Local tests wrap actual rule outputs in API-shaped test records. They exercise the format, ordering and refusal handling. We have no live provider validation or model measurement for this adapter. Compare the supported subset below against the [Batch guide](https://developers.openai.com/api/docs/guides/batch), [Responses object](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) and [text guide](https://developers.openai.com/api/docs/guides/text).

## Prepare inputs locally

Skip this step if you already have the original input. Never substitute a rebuilt file for an earlier batch. To prepare a public replication, use a copy of the system template described below, omit the **date** field and save it as **private/plan.json**. Keep the requested model, expected revision, exposure and parameter types unchanged through collection. An unknown setting can remain `null` for a separate, exploratory run.

~~~sh
python -BS -m tools.batch_input --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --system private/plan.json --out private/prepared
~~~

The new folder holds **input.jsonl** and **prepared.json**. Each request uses its Veritas ID as **custom_id** and the exact prompt as **input**. The exporter sets **store** to false and omits unknown or inapplicable parameters. This option concerns response storage. Batch files have separate retention rules. Confirm that the chosen model supports the requested settings. Preparation sends nothing and cannot validate service availability or account permissions. Actual service use may cost money.

Save the printed **Preparation SHA-256** independently before collection. For a registered withheld study, use the operator's assignment command instead of the packet command above. Keep any credit files with the original packet. Keep the assignment digest and study registration separately. A preparation digest covers the task, undated declaration and exact input bytes. It cannot replace registration.

## Checking a prior preparation

If you prepared this batch locally, substitute **private/prepared/input.jsonl** for **private/input.jsonl** in each command. Copy the plan to **private/system.json** and add the actual UTC start date. Pass **--preparation-sha256 PREPARATION** on **check**, **collect** and **verify**, replacing **PREPARATION** with your original digest. The check binds the planned model and settings even if an option such as the expected revision never appeared in the request body. For earlier saved batches without a preparation digest, leave this option out.

## Use your own saved files

Keep the original input, success and error files unchanged in a private location. Keep their provider-side job record and collection history. Work from a trusted source tree. With no saved provider data you can run the local checks below instead.

~~~sh
python -BS -m unittest tests.test_batch_responses tests.test_batch_preparation
~~~

1. Identify the trusted packet and the [digest of its requests](submissions.md#choose-a-task). For the example below, use the public Signal-48 replication packet. The input file must contain all 48 original prompts. A changed newline matters.
2. Fill in a private copy of [system.template.json](../examples/study/system.template.json). Use `OpenAI` as provider, `OpenAI Batch Responses` as interface, `generative` as kind and the actual start date. Use the exact requested model name. Set the revision to its verified returned snapshot or JSON `null` if unknown. A null revision requires the returned model string to match the requested name and precludes a formal comparison. A matching string alone cannot authenticate a model.
3. Include exactly **temperature**, **top_p**, **max_output_tokens**, **reasoning_effort** and **seed** under **parameters**. Match the original request body. For omitted settings use JSON `null` if unknown, or `"not-applicable"` only where genuinely inapplicable. The seed must use one of those two options. The adapter checks reported settings and never fills in unknowns from guesses. Declare prior exposure truthfully. Use `public` for a public replication.

~~~sh
python -BS -m tools.batch_responses check --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json
~~~

4. Save the printed input check SHA-256 separately. It binds the exact input file, packet requests and system declaration. Replace `CHECK` below with the saved value. If there is a separate error file add **--results private/errors.jsonl** to the collection command. Include every original outcome once. If an outcome is missing or ambiguous, preserve the incomplete run privately and investigate its history.

~~~sh
python -BS -m tools.batch_responses collect --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json --check-sha256 CHECK --results private/output.jsonl --out runs/imported
~~~

5. Save the **Import SHA-256** printed by **collect** in a separate record. Substitute this value for `IMPORT` and the original input check digest for `CHECK`. Repeat every **--results** argument, including any error file. Run the following command before accepting a submission or after restoring a backup.

~~~sh
python -BS -m tools.batch_responses verify --packet experiments/signal48/frozen/Signal-48.zip --requests-sha256 cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f --input private/input.jsonl --system private/system.json --check-sha256 CHECK --results private/output.jsonl --imported runs/imported --import-sha256 IMPORT
~~~

The verifier reads the original files again and rebuilds the two submission files in memory. It compares all bytes of **import.json**, **run.json** and **responses.jsonl**. The order of the files on the command line may change. The bytes within each file must stay the same. Exit code 0 means the records match. Code 2 means the check failed. Keep the originals and investigate. The verifier never edits the saved run or retries a request. Separate digests provide a comparison point, but do not authenticate the service or the time of collection.

~~~sh
python -BS -m tools.review_run --task signal-48 --submission runs/imported/submission --evidence --html --out runs/inspection
~~~

**runs/imported/import.json** records input and result digests, outcome counts, parsing results and a separate count of incomplete responses with visible text. The importer cannot prove prior exposure, whether another batch was tried, provider identity, date or billing. Keep raw batches and the receipt private. Review **run.json** and **responses.jsonl** in **submission/** for sensitive information and redistribution rights before any sharing. Replies may themselves contain private text.

For a new withheld task, keep its original [registration](fresh-study.md) on the evaluator side. Add **--suite data/new --registration runs/new --registration-sha256 REGISTRATION** to **check**, **collect** and **verify**. Repeat any additional **--disjoint-from** checks. Use the actual packet and requests digest. The importer requires this evidence for `unseen` and rechecks the planned system and individual overlaps. Score using **tools.fresh_study score**, with the original order of all runs. A retrospective input hash cannot prove prospective registration.

## Supported inputs and outcomes

- One unique **custom_id** per exact decoded prompt. The importer joins by this key regardless of line order. A custom ID beginning with `q-` must be the Veritas request ID. The original prompt may be a string or the content of one user message, including one **input_text** part. All requests must have the same model and settings.
- Plain single-turn text only. No added instructions, previous responses, conversation, tools, automatic truncation, streaming or schema constraints. Optional **store** is a Boolean. Unknown request fields stop import. The code accepts a subset of the endpoint's options.
- A successful result needs the full model identifier and exactly one assistant message with one **output_text** or **refusal** string. The importer discards reasoning items and service metadata. It preserves empty text, refusals, malformed JSON, whitespace, wrong IDs and incomplete visible output. The evaluator grades the original text. Multiple messages, missing text or extra tool calls stop import.
- A confirmed no-text **context_length_exceeded** maps to **context_limit**. **request_timeout** and **batch_expired** map to **timeout**. **rate_limit_exceeded** and **server_error** map to **transport_error**. They count as failed attempts. An expired request may never have reached a model. Separate service failures from model errors in your interpretation. Unrecognized errors block conversion.
- Strict JSON, no duplicate keys. Input and combined results each have a 64 MiB limit. Unknown, duplicated or missing IDs, mixed revisions and modified inputs stop the import. Recovered files must preserve the original attempts. No result file can attest to acquisition on its own.
