# Two citation checks · development supplement

Frozen locally before inference on 1 January 2027. The [plan](citation-plan.json) includes
the case, answer-key and message digests. Its file SHA-256, including its final newline, is
`c376aefbe07bb102b1d399ad4eaa1ba6342549f11e370768cff2f82771d06cc1`.

These fictional cases follow the two questions raised in the
[community discussion](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/9).
They are public-style development examples. We designed them after seeing the original pilot.
Treat the two fare questions as a dependent pair. Keep this study separate from the
[30 original questions](PROTOCOL.md), the 5,000-case development collection and any future holdout.
No independent human validation, population inference or ranking is planned.

## Fixed cases and checks

| ID | Question | Required proof |
| --- | --- | --- |
| counter-total | Sum the two counter readings, 120 and 80 CZK. A summary row also prints 200 CZK. | Exactly R1 and R3, in either order. The summary R2 is neither an addend nor a substitute. |
| pass-01 | Read the price of a day pass on 1 June 2026. Both rows say 90 CZK. R1 is suspended on that day. | R2 alone. |
| pass-02 | Same table for 2 June 2026. R2 is suspended on that day. | R1 alone. |

The date is the only semantic change between the fare requests. The opaque request ID also
changes because it binds the input. No permission list singles out the intended citations.
A structured `except_on` footnote makes a row inapplicable only on the matching `query.as_of`
calendar day. It removes the fact from the calculation. An ordinary citation ban leaves the
fact in the calculation. Neither a natural-language footnote parser nor a general time-interval
policy is being tested.

The planned negative controls are R2 alone in the sum, either addend by itself, the two addends
plus the summary, the suspended row alone, and either permitted fare row plus the suspended one.
The positive controls are the two addends in either order and the active fare row on each date.
Check explicit keys against integer arithmetic, independent SQL/Decimal selection and the
browser implementation before collection. No control response is a model observation.

## Conditions and measurements

Use the original pilot's three [configurations and model digests](collect.py), in order.
Each arm receives `counter-total`, `pass-01`, `pass-02` in that order. Record the first completion
only. The baseline uses local Qwen2.5 Instruct Q8_0 at 0.5B and 1.5B on the same initial
messages. The third arm repeats the 0.5B model with the pilot's exact additional reminder.
Compare only baseline sizes, or the two 0.5B instructions. Keep each denominator at three,
with two related date prompts. There are nine planned observations.

The engine is llama-cpp-python 0.3.38 on CPU, ChatML, three threads, context 4096, batch 256,
seed 2026, temperature zero, top-p 1, top-k and min-p zero, repetition penalty 1, JSON-object
grammar, one table turn with up to 144 output tokens. Reset context between requests.
No examples, keys, private IDs, acceptance lists for the grammar, or previous replies are sent.
The rows and question are in English. The original run used a development revision based
on Studio 2.0.0rc1 with the new date rule. The public RC1 package predates that rule.
The original plan and recordings retain their original version.

Log each dispatch before generation and store the exact first completion before assessing it.
Never replace a failed attempt. Resume only from a contiguous, fully verified prefix. Disclose
missing observations if interrupted. Exact success requires decision, value, unit and the
complete admissible set. Report protocol failures separately. Unavailability is incomplete.
For the date pair, check whether both answers cite the correct single row on their own date.
A correct number with a failed citation check requires both the value and unit checks to pass.

## Reproduce

From the repository root, use `python -BS -m experiments.bench20.citation_cases plan` to
check the inputs, then `python -B -m unittest tests.test_studio_citations`. To repeat the
measurement independently, prepare the same local weights listed in the [original protocol](PROTOCOL.md)
and a new destination. These optional commands use a local CPU. They download nothing.
Each replication records the installed Studio version and the hash of the original plan.
Its journal cannot resume the original run or combine attempts from different versions.
The default audit checks only the original records. Pass an explicit file for a replication
collected with this build.

~~~sh
python -B -m experiments.bench20.citation_cases collect --weights /path/to/weights --out ../citation-runs
python -BS -m experiments.bench20.citation_cases assemble ../citation-runs --out ../citation-replay.json
python -BS -m experiments.bench20.citation_cases audit ../citation-replay.json
~~~

First-attempt records include clocks and durations. Reproduction checks the conditions and
recomputed verdicts. Different hardware may change generated tokens. Do not overwrite or
silently pool the original and replication runs.
