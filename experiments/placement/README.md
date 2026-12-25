# Placement-768 · Same score, different errors

[Česky](README.cs.md) · [Compare the first replies](../../docs/demo/Beroun.html) · [Design](DESIGN.md) · [Original study](../cells/README.md) · [Data credit](../cells/CREDIT.txt)

Window and GRU each passed **717/768** prompts. **703** passed for both, **14** only for Window, **14** only for GRU and **37** for neither. In the explorer, select **Compare the 28 disagreements**. See both replies to one input and use **See both sentence orders** to inspect the paired change.

## Try one pair

In Broumy, B011 refers to 491 women in 2024. The label in the question selects B043, 494 men in 2025. The correct decision is a conflict citing **both** cells.

> Use only the supplied table. What was the population on 1 January for “Broumy · 2025 · muži / men” (cell B011)?

Window cited B043 and B011. With the identical first sentence moved to the end, it cited B043 twice. Its decision still said conflict. GRU passed both. This is the first example selected by the [recorded rule](DESIGN.md). Check `q-249aea5088d2cf0ada832264` and `q-ed3c924c53a392b98874ae14` in the original [Window](original/window/responses.jsonl) and [GRU](original/gru/responses.jsonl) streams.

## Paired results

Each row compares **48 conflicts**. Counts show passes with the reminder before → after the question. Losses and gains count individual changes. The primary comparison was the English table reminder. In the third row GRU's total stays constant while two individual verdicts change.

| Language and reminder | Window | Lost / gained | GRU | Lost / gained |
| --- | ---: | ---: | ---: | ---: |
| EN · table | 48 → 42 | −6 / +0 | 48 → 47 | −1 / +0 |
| CS · table | 26 → 45 | −1 / +20 | 29 → 38 | −5 / +14 |
| EN · code and label | 48 → 48 | −0 / +0 | 47 → 47 | −1 / +1 |
| CS · code and label | 28 → 48 | −0 / +20 | 29 → 48 | −0 / +19 |

Both models passed all **384 lookups** and **333/384 conflicts**. Window gave 42 unknown decisions and 9 duplicate citations on conflicts. GRU gave 39 and 12 respectively. Across all four wordings, Window passed **163/192** base questions and GRU **166/192**. The separate ID-and-label text rule passed 768/768.

The [two local models](../signal48/MODELS.md) used the same weights, prompt protocol and greedy settings as in Beroun. We recorded the plan after seeing those results and before creating the variants. Each of 192 familiar direct questions appears with two reminders placed before and after the same question. The complete input changes in the question field and its derived request ID. The ordered rows and expected answer stay fixed. Comparing different reminders also changes their words and length. This internal follow-up describes sensitivity to sentence placement on these inputs. It cannot establish an independent holdout result, a neural mechanism, a universal prompt recommendation or a ranking of commercial models.

## Reproduce or contribute

Use Python 3.10+ from the research source root, **developer** inside the ZIP. Each output path must be new.

~~~sh
python -BS -m experiments.placement.verify --out runs/placement
python -BS -m tools.review_run --task placement-768 --submission experiments/placement/original/window --out runs/placement-review --html --evidence
~~~

The first command rebuilds the plan and all prompt pairs and rechecks every first attempt. Expect [results.json](results.json) with SHA-256 `8fd68d6be1a1c3f46bc3007a7c0272cf14cead9f9efe5148bc73a7a56a83dde3`. To repeat inference with NumPy 2.3.5, run `python -B -m experiments.placement.verify --inference --out runs/placement-repeat`.

The second command recomputes a registered contribution. The archived example should trigger a match flag and keep nine invalid replies. Use your own [two files](../../docs/submissions.md) for a new contribution. Keep [CREDIT.txt](../cells/CREDIT.txt) alongside the [reader packet](frozen/window/Reader.zip) and outside the prompts. In the research ZIP these files are **CREDIT-BEROUN.txt** and **Placement-768.zip**. Use one fresh context per exact message. Report prior exposure honestly, keep the first text even on failure and leave the checker and answer key out of the reader environment.
