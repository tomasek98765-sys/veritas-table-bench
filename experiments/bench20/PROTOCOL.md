# Studio 2.0 development pilot · 30 tasks in five domains

Private protocol, 31 December 2026. SHA-256 of [pilot-plan.json](pilot-plan.json) including its final newline
`2f59bb26f3f81d57f3812447c2888d08507f46c49b76e48a1fdc874631d38f05`.
Freeze this protocol, the cohort, keys, settings and generator in the private revision history before inference.
This is a development study. There is no public timestamp, independent human validation, unseen test-set
claim or evidence of any relationship with the model vendors.

## Fixed materials and exclusions

* Six tasks per domain. Direct reading, permitted evidence, missing or conflicting observations,
  calculation including joins, and simulated invoice actions. Count 30 distinct assignments,
  90 planned first attempts, zero generated variants in the sample. No translations or alternative
  renderings count as additional tasks.
* All table tasks use adapted [Czech Statistical Office data](CREDIT.txt). Each public row has a
  locator in `cases.py` and `pilot.py`. Both annual editions and all related tasks belong to
  development. Earlier 1.x examples use other parts of this source. Treat the full series as exposed.
  Two cells are deliberately withheld, one selection is empty. Apparent conflicts across years or
  groups reflect the requested common-value rule. No source publication is alleged to be inconsistent.
* The invoice simulator uses six independent fictional scenarios in the same development family.
  One asks for a decision without a match. One requires stopping at ambiguity. One has a configured
  user reply and requires the ask tool and continuation. One simulates a failure of the second counted
  search or write. The agent can recover within the same turn budget. Tool failures and actions remain
  observable. No real account, payment or outside call is involved.
* Before collection, check all 30 answers against the explicit answers in `pilot.EXPECTED` and a
  second SQL/decimal derivation. Check invoice predicates independently, including a simulated
  reference policy. These checks are by the same project. Separately compare the two PDF parsers
  and visually inspect source rows on pages 18, 46 and 80 of both annual editions.
* Any future sequestered assessment must use a separate source and separately specified task
  families fixed before variants or inference. Exclude both editions of these municipality tables,
  the invoice examples and their variants. Keep any later evaluation inputs and keys outside this
  development collection until retirement. The current pilot has no access to those inputs.

## Arms and scoring

The two [weight files and pinned upstream links](../matched/README.md) are local Apache 2.0
Qwen2.5 Instruct GGUF Q8_0. Record their SHA-256, runtime and settings from the plan.
No weights or original statistical documents are bundled. These are two sizes from one family.

| Order | Key | Configuration |
| --- | --- | --- |
| 1 | small | 0.5B with the standard Studio instruction |
| 2 | large | 1.5B with exactly the same messages |
| 3 | reminder | 0.5B with the single fixed additional reminder in the plan |

Compare small with large for model configuration and small with reminder for instruction.
Do not score large versus reminder as a single-variable change. Study all 30 in the same order per arm,
one attempt per task per arm. English protocol, Czech proper names. No few-shot solutions, user data,
agent memory, external tools or trials discarded after inspecting outputs. Scripts pin every initial
message hash including the public case digest. Only query information and the opaque request ID enter
the first invoice message. Only tool replies reveal the records. No reference answer, private ID,
provenance key or verdict is dispatched.

Linux x86-64 CPU, AMD EPYC 9V74, Python 3.12.14, llama-cpp-python 0.3.38, 3 threads, 4096 context tokens,
256 batch, no GPU. Reinitialize context before each call. Greedy temperature 0, seed 2026, top-p 1,
top-k and min-p 0, repetition penalty 1. Fixed generic object grammar with no allowed-answer list.
144 output tokens per turn. One table turn. Up to five turns with identical simulator controls for agents.
Record first visible replies unchanged, including refusals, malformed text, context and truncation.
Record the dispatch before each generation. Start again only after a fully verified prefix. No retry
of an incomplete or already attempted case. Preserve any interrupted segment separately and disclose
the uncovered denominator. Do not rank speed from this run. The order is fixed and the CPU is shared.

The primary measure is exact passes divided by all 30 assigned cases. Also show counts for each
domain out of six and separately the number graded, failed, incomplete and blocked. Protocol failures
are observed failures. A tool or transport gap is incomplete unless a violation already occurred.
Gaps are never passes. Blocked questions invalidate this prechecked cohort and must be fixed in a
new protocol. A table pass requires a correct status, exact value and unit where required, and exactly
one of the admissible proof sets. Agent success includes the decision, citation, state and all observed
changes. A rollback cannot erase a forbidden edit.

For each declared comparison report both-pass, left-only, right-only, neither, ungraded pairs, and
the difference in exact counts over all assignments. Also report invalid replies, first issues, and
the count of correct values and units with bad citations among numeric table questions. Report a
two-sided 95% Wilson interval for passes over assigned cases as a descriptive scale for small counts.
These selected cases share a source and related mechanisms. Independence and representative sampling
are not established. No population inference, significance testing or universal ranking is planned.

## Reproduction

Run `python -BS -m experiments.bench20.collect audit` without any model. For source verification,
download both named PDFs from [the credit](CREDIT.txt) into one directory and run
`python -m experiments.bench20.source PATH` with PyMuPDF 1.26.6 and Poppler 25.03.0 installed.
For fresh trials use the exact protocol revision and pinned local files in an offline environment.

~~~sh
for arm in small large reminder
do
  python -B -m experiments.bench20.collect collect --arm "$arm" --weights /path/to/gguf --out runs/benchmark-pilot || exit 1
done
python -BS -m experiments.bench20.collect verify runs/benchmark-pilot
~~~

A fresh trial can differ across CPUs or runtimes. Verification of a captured trial uses no model.
