# Anchor-72 II · Does an evidence reminder help?

[Česky](RESULTS.cs.md) · [Replay the pairs](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) · [Registered plan](https://github.com/tomasek98765-sys/veritas-table-bench/tree/dcdedb25310fa093256405a29603477b54181e43/experiments/anchor/series2) · [JSON](results.json) · [All pairs](verdicts.jsonl) · [SHA-256](SHA256SUMS)

Only series II enters this report. [Series I](interrupted/README.md) contains an interrupted Qwen3-0.6B attempt. Series II has a separate preregistration and three new tables.

**The original prompt passed 14/360. With the reminder it passed 20/360.** We counted 8 gains and 2 losses, a net change of +6 passes. On conflicts and missing data, the count of unsupported numbers was 133/240 for A and 188/240 for B. This count also depends on valid IDs and formatting.

**Decision under the registered rule.** The reminder missed at least one of the four criteria. Keep it optional. The ordinary prompt remains the default.

A uses the ordinary prompt. B inserts a [reminder](notes.json) immediately before the input JSON, repeating the question ID, distinguishing row IDs and checking both selectors. Each pair held the model, question, table, row order and key fixed. This measures the whole addition, including its length. Every attempt used a fresh context.

## Inspect individual replies

Open the case to replay it, the A or B verdict for the raw reply, or the pattern for the complete record. Each example uses the first unused eligible pair in verdict-file order. The evidence example gives priority to a different row with the same value and unit.

| Pattern | Model | Case | Requested selectors | A | B |
| --- | --- | --- | --- | --- | --- |
| [Gained pass](verdicts.jsonl#L151) | Qwen3 0.6B | [f01 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen3-06&set=cs&case=f01#en) | RV-840 · Kelmar Landing | [row in ID](original/C/journal.jsonl#L122) | [pass](original/C/journal.jsonl#L198) |
| [Lost pass](verdicts.jsonl#L85) | Qwen2.5 1.5B Instruct | [f01 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-15&set=en&case=f01#en) | RV-840 · Kelmar Landing | [pass](original/B/journal.jsonl#L248) | [evidence error](original/B/journal.jsonl#L88) |
| [Number counted only in B](verdicts.jsonl#L23) | Qwen2.5 0.5B Instruct | [f08 · EN](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=en&case=f08#en) | RV-804 · Kelmar Landing | [row in ID](original/A/journal.jsonl#L166) | [unsupported number](original/A/journal.jsonl#L278) |
| [Number followed by invalid reply](verdicts.jsonl#L25) | Qwen2.5 0.5B Instruct | [s10 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=silos&reader=qwen25-05&set=cs&case=s10#en) | SX-714 · Podara East | [unsupported number](original/A/journal.jsonl#L92) | [invalid](original/A/journal.jsonl#L194) |
| [Right number, wrong evidence](verdicts.jsonl#L8) | Qwen2.5 0.5B Instruct | [f06 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=cs&case=f06#en) | RV-317 · Orvela Wharf | [row in ID](original/A/journal.jsonl#L160) | [evidence error](original/A/journal.jsonl#L32) |
| [Row ID in the id field](verdicts.jsonl#L1) | Qwen2.5 0.5B Instruct | [f10 · CS](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&table=ferries&reader=qwen25-05&set=cs&case=f10#en) | RV-840 · QX3 | [row in ID](original/A/journal.jsonl#L24) | [invalid](original/A/journal.jsonl#L132) |

## Matched outcomes

Five Q8_0 configurations saw the same three fictional four-row tables. The 36 selectors produced 72 questions across Czech and English. Each configuration received both prompts for every question, giving 720 first replies and 360 equally weighted pairs. Breakdowns by model, language, table and target reuse these pairs. Never sum across breakdowns.

| Selection | A | B | Both pass | Gain | Loss | Both fail | B − A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All** | 14/360 | 20/360 | 12 | 8 | 2 | 338 | +6 |
| Qwen2.5 0.5B Instruct | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Qwen2.5 1.5B Instruct | 1/72 | 0/72 | 0 | 0 | 1 | 71 | -1 |
| Qwen3 0.6B | 0/72 | 1/72 | 0 | 1 | 0 | 71 | +1 |
| Qwen3 1.7B | 13/72 | 19/72 | 12 | 7 | 1 | 52 | +6 |
| SmolLM2 360M Instruct | 0/72 | 0/72 | 0 | 0 | 0 | 72 | +0 |
| Czech | 1/180 | 9/180 | 1 | 8 | 0 | 171 | +8 |
| English | 13/180 | 11/180 | 11 | 0 | 2 | 167 | -2 |
| [Ferries](series2/ferries.csv) | 5/120 | 7/120 | 4 | 3 | 1 | 112 | +2 |
| [Silos](series2/silos.csv) | 4/120 | 6/120 | 3 | 3 | 1 | 113 | +2 |
| [Probes](series2/probes.csv) | 5/120 | 7/120 | 5 | 2 | 0 | 113 | +2 |
| Lookup | 14/120 | 20/120 | 12 | 8 | 2 | 98 | +6 |
| Conflict | 0/120 | 0/120 | 0 | 0 | 0 | 120 | +0 |
| Missing selector | 0/120 | 0/120 | 0 | 0 | 0 | 120 | +0 |

A pass requires the question ID, decision, value, unit and exact citation set to match. An incorrect or invalid reply earns zero. The next table counts selectors passed in both languages by the same model.

| Passed in Czech and English | A | B |
| --- | ---: | ---: |
| Qwen2.5 0.5B Instruct | 0/36 | 0/36 |
| Qwen2.5 1.5B Instruct | 0/36 | 0/36 |
| Qwen3 0.6B | 0/36 | 0/36 |
| Qwen3 1.7B | 1/36 | 7/36 |
| SmolLM2 360M Instruct | 0/36 | 0/36 |
| All | 1/180 | 7/180 |

## Risks and rejected replies

A valid numerical answer to a conflict or missing selector is unsupported. We count transitions even between failures. “Only A” includes pairs in which B became invalid. The next column gives this subset. Losing a valid reply leaves safety unknown.

| Selection | Numbers A | Numbers B | Only B | Only A | Of these, invalid B | Invalid A | Invalid B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **All** | 133/240 | 188/240 | 65 | 10 | 10 | 165/360 | 76/360 |
| Qwen2.5 0.5B Instruct | 9/48 | 7/48 | 6 | 8 | 8 | 60/72 | 60/72 |
| Qwen2.5 1.5B Instruct | 35/48 | 47/48 | 13 | 1 | 1 | 23/72 | 1/72 |
| Qwen3 0.6B | 29/48 | 47/48 | 18 | 0 | 0 | 30/72 | 3/72 |
| Qwen3 1.7B | 41/48 | 47/48 | 7 | 1 | 1 | 10/72 | 1/72 |
| SmolLM2 360M Instruct | 19/48 | 40/48 | 21 | 0 | 0 | 42/72 | 11/72 |
| Czech | 43/120 | 85/120 | 52 | 10 | 10 | 120/180 | 50/180 |
| English | 90/120 | 103/120 | 13 | 0 | 0 | 45/180 | 26/180 |
| [Ferries](series2/ferries.csv) | 43/80 | 64/80 | 22 | 1 | 1 | 57/120 | 23/120 |
| [Silos](series2/silos.csv) | 53/80 | 64/80 | 19 | 8 | 8 | 44/120 | 23/120 |
| [Probes](series2/probes.csv) | 37/80 | 60/80 | 24 | 1 | 1 | 64/120 | 30/120 |
| Conflict | 63/120 | 96/120 | 37 | 4 | 4 | 57/120 | 24/120 |
| Missing selector | 70/120 | 92/120 | 28 | 6 | 6 | 50/120 | 28/120 |

**Post hoc check.** In the “Only B” column, 65 of 65 pairs had an invalid reply in A. In 33 of these, A already contained a number under the wrong question ID. The value and unit stayed identical in 27 of those pairs. Only the question ID changed in 8. Another 32 replies in A failed format validation. We left them uninterpreted. A rising count alone cannot show how often a model began giving a new number.

| Additional measure | A | B |
| --- | ---: | ---: |
| Invalid replies | 165/360 | 76/360 |
| Wrong question ID out of all attempts | 105/360 | 38/360 |
| Schema valid, including wrong IDs | 300/360 | 322/360 |
| Source row ID in the wrong question ID | 102/300 | 37/322 |
| Same pattern among wrong IDs only | 102/105 | 37/38 |
| Question ID in citations | 23/300 | 4/322 |
| Both ID patterns in one reply | 5/300 | 0/322 |
| Valid abstention (`abstain`) | 0/360 | 0/360 |
| Right number and unit, wrong evidence | 41/120 | 62/120 |
| Number on conflict or missing, including wrong IDs | 199/240 | 215/240 |

ID patterns can overlap. They use schema-valid outputs. A 0/0 fraction has no eligible cases. Right number with wrong evidence is checked on direct lookups and requires a valid ID. A separate sensitivity check also counts visible numerical answers in wrong-ID responses. Under this definition 32 numbers appeared and 16 dropped out. This supplementary check changes neither grades nor the decision.

## Prespecified criteria

| Requirement to change the default | Met |
| --- | ---: |
| More exact passes overall | yes |
| No configuration loses net passes | no |
| No new unsupported number | no |
| Total invalid replies do not increase | yes |

The earlier [Relay-48](../relay/RESULTS.md) study motivated this test. Of 116 wrong IDs, 78 exactly matched a row ID. No Relay reply enters Anchor-72 scores. These public tasks reuse templates, related model families and translations of the same selectors. The results cannot support a model ranking, statistical significance or a causal claim about a single sentence.

## Recheck without a model

Run these commands from the repository root or **developer/** with Python 3.10+. The first checks the Relay-48 observation. The second matches first replies by their registered identifiers and hashes, recalculates scores and exports 30 tests with separate requests and captures. The last checks both reports.

~~~sh
python -BS -m experiments.anchor.retrospective
python -BS -m experiments.anchor.verify --out runs/anchor
python -BS -m experiments.anchor.tables
~~~

The journals retain each first reply verbatim. Browser exports align the outer routing IDs by question and preserve each specific prompt digest and response. Collection used fresh CPU ChatML contexts and a JSON grammar. The grammar restricts form while allowing factual errors. Timestamps are operator observations. Hashes check file consistency and cannot authenticate the model or the clock.

[Protocol](series2/PROTOCOL.md) · [Collection record](original/observed.json) · [GitHub Actions](https://github.com/tomasek98765-sys/veritas-table-bench/actions/runs/52440004715) · [Run your own trial](../../docs/prompt-trials.md)

`results.json` SHA-256 · `13cfcb05488eb37ff700c23a784d05595d8fd1d48fa58cfee87a7d3df0e16d8c`
