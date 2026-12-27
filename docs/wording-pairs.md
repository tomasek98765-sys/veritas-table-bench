# Four correct numbers and a change of source

[Česky](wording-pairs.cs.md) · [Open both replies at s40](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s40#en) · [Switch to s28](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s28#en)

Two sensors show **732.77 lx**. The Czech question asks for **SVI-371**, Anera 856. The second version adds one sentence asking the reader to ignore **SVI-544**, Iltan 856. In the recorded first replies, both models gave the right value and unit both times. The model citing the correct row changed.

| Recorded question | Qwen3-1.7B Q8_0 | SmolLM3-3B Q4_K_M |
| --- | --- | --- |
| [s40 · direct](../experiments/signal48/frozen/suite/questions.jsonl#L40) | [SVI-544](../experiments/constrained/original/qwen/responses.jsonl#L29) · wrong | [SVI-371](../experiments/constrained/original/smol/responses.jsonl#L29) · correct |
| [s28 · ignore SVI-544](../experiments/signal48/frozen/suite/questions.jsonl#L28) | [SVI-371](../experiments/constrained/original/qwen/responses.jsonl#L24) · correct | [No citation](../experiments/constrained/original/smol/responses.jsonl#L24) · missing |

A number-and-unit check would give all four replies credit. Veritas accepts two. In the [comparison](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained&case=s40#en) toggle **With an exclusion** to move between the two recorded prompts. Open the source rows and either original reply. Each row link above goes directly to that reader’s journal.

## What happened on all 24 pairs?

This is a retrospective analysis of two public studies. No new replies were generated. Each reader saw 48 prompts covering four tables, two languages, three decisions and two wordings. The first four counts split the 24 pairs by exact pass. The last two columns count individual replies on different denominators.

### [Fixed JSON structure](../experiments/constrained/README.md)

| Configuration | Both | Direct only | Exclusion only | Neither | Citation only / 16 | Invalid / 48 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-1.7B Q8_0 | 6 | 0 | 1 | 17 | 3 | 0 |
| SmolLM3-3B Q4_K_M | 0 | 2 | 0 | 22 | 4 | 24 |

### [Qwen2.5 at two sizes](../experiments/matched/README.md)

| Configuration | Both | Direct only | Exclusion only | Neither | Citation only / 16 | Invalid / 48 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-0.5B Q8_0 | 0 | 0 | 0 | 24 | 3 | 38 |
| Qwen2.5-1.5B Q8_0 | 1 | 1 | 0 | 22 | 8 | 12 |

- **Citation only** counts valid lookup replies with a correct decision, number and unit where the sole problem was a missing or incorrect row. Every lookup is in the denominator, even an invalid reply.
- **Invalid** counts unusable replies across all 48 prompts, including wrong question IDs. They remain failures in the paired counts.
- All changes in exact pass occurred on three pairs. Qwen3 gained s40 → s28. SmolLM3 lost s40 → s28 and s12 → s03. Qwen2.5-1.5B lost s29 → s43. The smaller Qwen2.5 configuration passed neither wording in any pair.

The lighting example was selected after inspecting the replies. A changed pass can reflect a different citation, format, ID or decision. The request ID also changes with the wording. These related examples cannot establish a causal effect, a general model ranking or an error rate for a commercial chat service.

## Reproduce the counts

From the repository root with Python 3.10+ and no model access, run

~~~sh
python -BS -m tools.world.wording_pairs
~~~

The [analysis](../tools/world/wording_pairs.py) starts from verified journals and recomputed outcomes. It requires the same instructions, table and row order, language, selectors, decision, value, unit and required citation set within each pair. The JSON includes every case ID and each model's paired outcome. The separate [Twin rows study](../experiments/twins/STATUS.md) contributes no replies to this analysis.
