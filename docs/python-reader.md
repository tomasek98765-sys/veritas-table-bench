# Connect a Python reader

[Česky](python-reader.cs.md) · [Runnable example](../examples/reader.py) · [Choose a task](submissions.md#choose-a-task) · [Plan the comparison](plans.md)

Bring a synchronous function that accepts one string and returns the exact text from one attempt. The collector verifies the input, saves the attempt before moving on and exports **run.json** and **responses.jsonl** when complete. It needs Python 3.10 or later and has no client or network dependency.

## Try it offline

In a trusted checkout or full ZIP, use a new directory. The following commands generate the [Czech pilot](territories.md), run a local ID-and-name rule on the first 13 questions, resume the remaining 67 and check the submission.

~~~sh
python -BS -m tools.territories --out runs/input
python -BS -m examples.reader --packet runs/input/Territories-80.zip --work runs/local --limit 13
python -BS -m examples.reader --packet runs/input/Territories-80.zip --work runs/local --resume
python -BS -m tools.review_run --task territories-80 --submission runs/local/submission --html --out runs/checked
~~~

Open **runs/checked/review.html**. The local rule passes **32/80** and abstains on 48 requests. It is a demonstration of collection. The two classifier runs in the pilot use different readers.

## Connect your own function

Install the wheel or import from a checkout. Copy [system.template.json](../examples/study/system.template.json) to **system.json** and [describe the actual system](submissions.md#describe-the-reader). Keep credentials, internal addresses and private settings out of all benchmark files. Record the date the run begins. Use an unchanged copy on resume.

For a controlled comparison, [save the plan](plans.md) with the evaluator first. Give the operator a reader ZIP, the expected **requests.jsonl** digest from a trusted record and instructions for the intended configuration. Keep the answer key, full repository and HTML reports away from the reader. The digest below is for Territories-80.

~~~python
import json
from pathlib import Path
from veritas.reader import inspect_run, run_reader

packet = Path("Territories-80.zip")
work = Path("runs/my-reader")
settings = json.loads(Path("system.json").read_bytes())
options = dict(system=settings,
               expected_sha256="025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4")

def collect(complete_one_prompt):
    first = run_reader(packet, work, complete_one_prompt, limit=1, **options)
    print(first.recorded, first.total)
    state = inspect_run(packet, work, **options)
    if state.pending is not None:
        raise RuntimeError(state.pending)
    return run_reader(packet, work, complete_one_prompt, resume=True, **options)
~~~

Pass your existing function to `collect`. The first call is part of the run. To continue an existing session, call `run_reader` with `resume=True` directly. The first argument can also be a packet directory. The collector checks the digest before invoking the function. An expected digest helps detect a swapped task. It cannot authenticate the operator or the model.

- Send the entire string including the final newline as the sole user message in a fresh context. Disable retries at every layer, including the client. Use the registered settings. No tools, examples, prior messages, extra instructions or output repair.
- Return the untouched response string, including empty text, code fences, whitespace or malformed JSON. A text refusal is still text. When there was **no text**, use a confirmed `NoReply.TIMEOUT`, `NoReply.TRANSPORT_ERROR`, `NoReply.CONTEXT_LIMIT` or `NoReply.REFUSAL` from `veritas.reader`. Each counts as a failed case.
- Use one writer per private folder and a trusted local filesystem. The Python function runs in the calling process and can access what that process can access. Only run your own trusted code. The wrapper cannot enforce client settings, context isolation, billing or a provider's retry behavior.

## After an interruption

The collector creates a marker before each call. If the callback raises an exception or the process stops, `inspect_run(packet, work, **options)` reports the pending request ID. A resume raises `PendingAttempt` before making another call. Inspect the original operation once it has stopped. Never ask the reader the same question again to fill a gap.

If you can recover the original text or a confirmed no-text outcome, record it explicitly. Confirm that the request ID matches the provider or local operation log first.

~~~python
from veritas.reader import finish_pending

def recover(request_id, original_result):
    return finish_pending(packet, work, request_id, original_result, **options)
~~~

If the outcome is unknown, preserve the incomplete workspace and exclude it from the comparison. If the directory is damaged or a previous reply cannot be verified, keep the original files for investigation. Do not delete markers or edit answers. A completed session can re-export a missing submission without additional reader calls.

`Progress` includes `total`, `recorded`, `added`, `pending`, `requests_sha256` and `submission`. Only share the two files inside **submission/** after checking [redistribution rights and provenance](submissions.md#submit-for-review). Preserve the private work folder, including the task notice, with the operator. The local checks detect accidental changes and incomplete writes. They cannot prove that a copy was never altered, rolled back or run elsewhere.
