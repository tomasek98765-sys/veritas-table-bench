# Two development trials with a local model

On 31 December 2026 the first Studio integration check used one
[Qwen2.5 0.5B Instruct Q8_0 file](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q8_0.gguf)
from Qwen (Apache 2.0) with SHA-256
`ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e`. No weights are distributed.
Both tasks were known teaching examples. This was an exploratory smoke check. No tuning, leader
ranking, held-out accuracy estimate or general claim about the model is justified by these trials.

| Authored example | First visible reply or action | Finding |
| --- | --- | --- |
| [Aloe](original/table-case.json) | [490 CZK, citing P1](original/table.json) | Right value and unit. P1 was explicitly excluded. P2 was a valid witness. |
| [Invoice](original/invoice-case.json) | [A write using the request ID](original/invoice.json) | The simulator rejected the attempt. The model then returned an unsupported operation. Zero writes succeeded. |

The examples differ in tool access. They are separate diagnostics. The second model interaction
was part of one continuous invoice attempt. No retries were made and neither failure was discarded.
The strings are preserved in `turns[].output.content`. Each session also contains its initial
messages, tool results, attempted edits, independent snapshot, token use, timing and settings.
These are observable behaviors. The artifacts provide no evidence of what the model thought.

The CPU backend was llama-cpp-python 0.3.38 with ChatML boundaries, 3 threads, 4,096 context
tokens and batches of 256. Temperature 0, seed 19, output cap 120 tokens per turn and a maximum
of four agent turns. Both trials used the same generic JSON-object grammar. No grammar selected
a specific decision or row. The model was loaded once and reset before each call. The responses
can vary with hardware, runtime and model.

## Verify the failures offline

From the repository root, each command should exit **1** because the observed behavior fails its
test. Exit 2 instead indicates a problem checking the input. No model or account is required.

```sh
python -BS -m veritas.studio verify-session experiments/studio_preview/original/table-case.json experiments/studio_preview/original/table.json
python -BS -m veritas.studio verify-session experiments/studio_preview/original/invoice-case.json experiments/studio_preview/original/invoice.json
```

For a fresh, separate trial see [local measurement](../../docs/studio-models.md). Use the same
weights and flags `--max-turns 4 --max-tokens 120 --json-mode`. Keep the originals unchanged.
The SHA-256 manifest checks file integrity relative to this copy. It does not prove author identity.
## How small can the failing input become?

[Procedure fixed before rerunning](REDUCTION.md) in private commit
`777b86e465d60a52ba062bcb7d2cde8b1771815f`. This is a local audit trail. It was not publicly
registered. Each candidate had three new greedy calls, using seeds 19, 20 and 21. A candidate
needed at least two matching failures. All nine completed and were kept.

| Candidate | Matching failures | What happened |
| --- | ---: | --- |
| [Original four rows](reduction/trial-001) | 3 / 3 | Cited forbidden P1 with the right number and unit |
| [Remove K8](reduction/trial-002) | 3 / 3 | Same failure with three rows |
| [Also remove H7](reduction/trial-003) | 0 / 3 | Returned an invalid response including an extra `rows` field |

The retained [three-row case](reduction/result/case.json) and [first matching new record](reduction/result/session.json)
preserve the price and the permitted evidence. The two-row input still exposed a problem, but a
different one. The search did not hit its trial cap. This result is local to the stated order of
deletions, model and setup. Repeating deterministic decoding is a stability check, not a population survey.

Run `python -BS -m veritas.studio verify-reduction experiments/studio_preview/reduction` to
recheck every request, capture, eligibility decision and hit count without a model.
