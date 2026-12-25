# Collect one planned set of first replies

**Python 3.10+ · no additional packages required** · [Česky](operator.cs.md)

If you downloaded the reader demo, follow **OPEN-ME.txt** for the offline exercise. Use the separate **operator** ZIP for actual collection. It contains the collection code, licenses and guides. No benchmark questions, answer keys, evaluator plan or past responses are included. Use only a copy from a trusted source. A supplied checksum tests consistency. Obtain the expected value independently to check what you received.

## Before calling a reader

1. Extract the operator ZIP. Use that directory for the commands below. Keep task data and private work in separate folders, outside the code directory. The evaluator sends **assignment.json** and **Reader.zip** together, and the expected SHA-256 of **assignment.json** separately. Leave **Reader.zip** intact. Only these two files belong in the assignment folder.
2. Obtain actual settings from your reader configuration. Keep a local **system.json** in UTF-8 using the fields in the assignment's `system` object plus the true UTC start date in `date` as `YYYY-MM-DD`. Verify the provider, model, revision, interface, exposure, conditions and parameters against the real configuration. Preserve JSON types exactly. An integer `0` and a decimal `0.0` are distinct declarations. Never put credentials, personal data or private endpoints in these records.
3. Replace `EXPECTED_DIGEST` below with the independently received value. This check makes no model calls and writes no run files. Confirm the printed plan digest with the evaluator. If a check fails, reconcile the source settings and task before proceeding. Do not edit a plan or declaration just to make it pass.

~~~sh
python -BS -m tools.assigned_reader --assignment ../task --sha256 EXPECTED_DIGEST --system ../system.json
~~~

For a generative system, record exact values for `temperature`, `top_p`, `seed`, `max_output_tokens` and `reasoning_effort`. Use `"not-applicable"` only when the setting genuinely does not apply. A planned comparison requires a known revision, exposure and settings. Report unknowns outside that comparison.

## Connect an authorized local reader

This example defines the adapter, without contacting anything. Save it as **collect.py** next to the **tools** directory. Pass a synchronous function for your own reader only after you have permission, checked costs and disabled automatic retries. The collector does not change or authenticate client settings. Use an environment with your own dependencies if needed.

~~~python
from pathlib import Path
from tools import assigned_reader
from veritas.protocol import object_from, read_file

task = Path("../task")
work = Path("../private-run")
settings = object_from(read_file(Path("../system.json"), 16384).decode(), "system")
options = dict(system=settings, expected_sha256="EXPECTED_DIGEST")

def first(complete_once):
    assigned_reader.preflight(task, **options)
    return assigned_reader.run(task, work, complete_once, limit=1, **options)

def continue_run(complete_once):
    progress = assigned_reader.inspect(task, work, **options)
    if progress.pending is not None:
        raise RuntimeError(progress.pending)
    return assigned_reader.run(task, work, complete_once, resume=True, **options)
~~~

Replace the digest in the adapter too. Call `first(complete_once)` once. Then use `continue_run(complete_once)` for the remaining requests. The first attempt counts. Keep the original start date on continuation. Use one process per private workspace.

- Pass the complete prompt string including its final newline as the only user message in a fresh context. Add no extra instructions, tools, examples, previous messages, searches, output constraints or retries. Never send the assignment, full packet or operator instructions to the model.
- Return the exact text, including empty strings, explanations, refusals or malformed JSON. If the first attempt returned no text, record only its confirmed outcome using `NoReply.TIMEOUT`, `NoReply.TRANSPORT_ERROR`, `NoReply.REFUSAL` or `NoReply.CONTEXT_LIMIT` from `veritas.reader`.
- An interrupted call remains pending. Inspect the private run with `--inspect ../private-run` added to the check command. If you recover the exact original result, use `assigned_reader.finish_pending(task, work, request_id, original_result, **options)` in the adapter, then resume. If the outcome is unknown, keep the private log and stop. Never retry, infer a failure, edit an existing response or remove a marker.

## Return only the submission

On completion, the returned `submission` directory is **../private-run/collection/submission/**. It contains **run.json** and **responses.jsonl**. Check both for sensitive information before any approved transfer. If a reply contains private data, pause and consult the evaluator. Never silently redact a benchmark response. Keep all other files private.

The evaluator verifies the plan again, checks all readers in order and scores every attempt. A passing check cannot establish model identity, execution conditions, disclosure of earlier exposure or independence. Additional review is necessary. The operator code contains shared Python utilities for validating records. Only the documented reader entry points are supported in the small ZIP.
