# Which reply should I check first?

[Česky](queue.cs.md) · [See the original study](../experiments/districts/README.md)

A valid row and the right number can still answer the wrong question. Use the offline queue to find incompatible replies and prioritize the rest before opening a key. This demonstration reuses both sets of 576 original [Districts](../experiments/districts/README.md) replies. The order can help or hurt.

## 1. Read the whole question

Use Python 3.10+ from the repository root or the full ZIP’s **developer** folder. Use a new output directory every time. No account or package installation is required.

~~~sh
python -BS -m veritas.review screen --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --out runs/first
~~~

Open `runs/first/README.md`. There are 54 findings and 426 replies to check. The other 96 are valid unknowns for which the question contains no complete table ID or no table label. A validated Veritas question must mention its intended ID and name literally. Under that condition, between 96 and 522 of these replies are correct. A trusted key gives the actual result of 432.

- `findings.tsv` records invalid replies, abstentions, unsupported numbers, units and citations, or missing support in the text.
- `review.tsv` puts uncertain unknowns first. Finding both an ID and a label, even on different rows, leaves a possible answer or conflict. Some of these unknowns can still be correct.
- `decisions.jsonl` and `queue.json` record every decision and the receipt. The default files omit raw input and response text. Keep them private when identifiers or hashes are sensitive.

## 2. Use a declared exclusion rule

Only use this option if the question author confirms that **both intended selectors remain** after dropping a recognized instruction at the beginning or end. The supplied profile lists 24 exact sentence forms. It cannot interpret arbitrary language. Keep the whole question if in doubt. For a new task record the plan digest independently before collecting any replies.

~~~sh
python -BS -m veritas.review plan --packet experiments/districts/frozen/Districts-576.zip --profile veritas/review/excluded_rows.json --out runs/plan
python -BS -m veritas.review screen --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --profile veritas/review/excluded_rows.json --plan-sha256 d2204f35e80cb60ac31f8e7845ebad23b76e4efd1d32c77fdb2d2c9566d6345a --out runs/scoped
~~~

The first command fixes the packet, profile and retained text. The second requires that exact plan. The conditional bounds now run from 136 to 434. The review order has changed. The 432 correct replies are unchanged.

## Inspect one case

The next command recomputes the receipt and saves **raw, potentially sensitive** content in `runs/one/private-record.json`. The example uses only published material. For other tasks substitute the receipt printed by your own screen command and an ID from your TSV.

~~~sh
python -BS -m veritas.review inspect --packet experiments/districts/frozen/Districts-576.zip --run experiments/districts/original/gru --profile veritas/review/excluded_rows.json --plan-sha256 d2204f35e80cb60ac31f8e7845ebad23b76e4efd1d32c77fdb2d2c9566d6345a --queue-sha256 d0feeda1a4f48862e25c505db4e371ec4e27bd4d4fdc3616c7a3d316a19c7d35 --request q-8240254c56ef56f10625b4d7 --out runs/one
~~~

## Where the shortcut fails

Each row below represents all 576 replies. The first group and the ID baseline use the same number of manual checks among the remaining replies. The last column counts errors left after all findings and the first group. Compare rows within a reader. These are retrospective workloads on the same examples.

| Reader · step | Findings | Set aside | Review | Errors / first group | By ID | Missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GRU · 1 | 54 | 96 | 426 | 2 / 42 | 10 | 88 |
| GRU · 2 | 142 | 136 | 298 | 2 / 2 | 0 | 0 |
| Window 6 · 1 | 61 | 96 | 419 | 17 / 71 | 22 | 97 |
| Window 6 · 2 | 158 | 150 | 268 | 17 / 17 | 1 | 0 |

With whole questions the first 42 GRU checks would find only two errors, compared with ten by ID. With the verified profile, both remaining errors come first. The small Window 6 and GRU readers passed 401 and 432 cases. These figures say nothing about larger models. Never substitute review priority for a grade.

~~~sh
python -BS -m tools.queue_demo
python -BS -m tools.queue_example
~~~

The first command opens the key, verifies the retained selectors and compares every decision with the original grades. The second builds a handwritten ambiguity test. The very same four questions and responses admit two valid keys, yielding 1 or 3 correct replies. The wording must be repaired before such a task can be used to compare readers.

## Use your own run

Supply a [reader packet and complete submission](batch-responses.md). An installed wheel offers `veritas-review`. For a separate, key-free workspace copy only **review/Veritas-Queue.pyz**, the reader packet and the submission. Use `python -IBS Veritas-Queue.pyz` in place of `python -BS -m veritas.review`. For declared rules also copy the approved profile. Leave the evaluator’s files behind. The full ZIP contains the example queues in **review/gru** and **review/window**, the independently graded comparison in **review/audit.json** and the source credit in **developer/experiments/districts/CREDIT.txt**.
