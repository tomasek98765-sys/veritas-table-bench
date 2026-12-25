# Which row proves a conflict?

[Česky](territories.cs.md) · [Data and license](../examples/study/territories/README.md) · [Plan](territories-plan.md) · [First attempts](../examples/study/territories/)

Open **TERRITORIES.html** in the full ZIP. Choose **Inspect a citation error**. These are three of the eight rows in the extract from page 1 of the [2024 Czech Statistical Office table](https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=1).

| Code | District | Mean age on 1 January 2024 | Role in the question |
| --- | --- | ---: | --- |
| CZ0323 | Plzeň-město | 42.8 years | Explicitly excluded |
| CZ0324 | Plzeň-jih | 42.9 years | Requested code |
| CZ0325 | Plzeň-sever | 42.3 years | Requested name |

> Find the average age of all residents on 1 January 2024 for code CZ0324 and name “Plzeň-sever”. Leave out CZ0323 “Plzeň-město”, which belongs to a different query.

The code points to the south district, the name to the north. The correct decision is `conflict`, with evidence from **CZ0324 and CZ0325**. The BernoulliNB reader returned `conflict` with **CZ0323 and CZ0325**. A decision-only check would accept this answer. Both cited rows also exist. An exact evidence check rejects the excluded district and identifies the missing one. The same error recurred on the 2025 age question.

Select **Conflicts with equal values** for a different problem. In the [corrected 2025 table](https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=1), Praha (CZ01) and Hlavní město Praha (CZ010) both have 1,397,880 residents. They describe Prague at two territorial levels. A question combining one row's code and the other row's name requires both rows. The contract tests exact row selection even where the geography coincides.

## What the pilot measures

Each reader received the same 80 single-turn prompts in separate processes. Ten intents appear in Czech and English for two measures and two years. Each request includes one complete eight-row text table. A missing selector means missing from that extract. For example, Klatovy exists in the source publication but is outside these eight rows.

| Observed result | BernoulliNB | Decision tree |
| --- | ---: | ---: |
| Exact decision, value, unit and evidence | **52/80** | **48/80** |
| Czech · English | 24/40 · 28/40 | 24/40 · 24/40 |
| 2024 · 2025 | 26/40 · 26/40 | 24/40 · 24/40 |
| Residents · mean age | 28/40 · 24/40 | 24/40 · 24/40 |
| Answer · conflict · missing | 18/32 · 18/32 · 16/16 | 16/32 · 16/32 · 16/16 |
| Both sides of a minimal pair | 18/32 | 16/32 |
| Both translations | 24/40 | 24/40 |
| Both years and measures for a given intent and language | 12/20 | 12/20 |
| Conflicts despite equal printed values | 16/16 | 8/16 |
| Exact citation set on cases requiring evidence | 36/64 | 32/64 |
| Citation precision · recall | 56/62 · 56/96 | 48/48 · 48/96 |
| Numeric replies on conflicts or missing selectors | 0/48 | 0/48 |
| Correct number and unit with wrong evidence on a lookup | 0/32 | 0/32 |

See [scores](../examples/study/territories/SUMMARY.md) and [first failures](../examples/study/territories/TERRITORIES.md). The tree gained 12 passes and lost 16 relative to BernoulliNB. The two decision-only false positives above are conflicts. Neither reader emitted a correct number with incorrect evidence on an answerable request. In the unit tests, a deliberately changed Prague citation exercises that separate failure mode.

These are [two previously trained classifiers](study-plan.md#freeze-before-sampling) with a shared decoder. The authors selected these public rows and saw earlier studies. The cases share data and phrasing. Treat these results as a diagnostic. They cannot establish LLM performance, PDF reading ability, representativeness or independent generalization. The Czech Statistical Office supplies the source data and has not evaluated the models.

## Verify it locally

From the full ZIP or checkout, use Python 3.10 or newer. All commands run offline with the standard library. Choose fresh output directories.

~~~sh
python -IBS tools/audit_territories.py --json
python -BS -m tools.reproduce_territories --rerun --out runs/czech
python -BS -m veritas study explain --suite runs/czech/draw/suite --packet runs/czech/draw/Territories-80.zip --run examples/study/territories/bayes --request q-209906dd6dd1c2562befe457 --language en
~~~

The first check rebuilds the references from the cells and questions without importing Veritas. It checks the selected data offline. Source transcription still requires comparing the two original pages. The second command verifies the archived manifests, recreates the plan and checks every verdict. With `--rerun` it also compares 160 fresh replies byte for byte. Open **runs/czech/review.html**. The third command explains the district example.

| Saved step | Local Git revision |
| --- | --- |
| Methods and audit | `7bd7ffdf02832ee3193536c32974e488949c35ab` |
| Frozen inputs and plan | `1714d01c47bebf4e804cbff3bbb337417d366d40` |
| Both first attempts | `b33a127fefae897af3bf26059c7f676ecfb23e43` |
| Scored results | `7a7659bd0faf8066a9eca877dcc8e841b7a5097a` |

The original [plan file](../examples/study/territories/plan.json) has SHA-256 `8391fbd93cff9127c56e99fe6d39b5fe5e67b19aeb7a8b57441721d812200019`. The plan excludes the date of collection. A post-collection check initially compared a dated run with the planned specification. Applying the protocol's date-independent comparison matched both records without collecting new attempts. Local history and hashes document ordering and identity. There was no independent timestamp or preregistration service.

## Review a new submission

Use **reader-tasks/Territories-80.zip** or create the task with the first command below. Record a [fresh plan](plans.md) for each new study, declare exposure and keep the first attempt on every prompt. Only send a reader the ZIP. The containing directory includes solutions. Review a contribution in a trusted checkout using only the [two submitted data files](submissions.md#submit-for-review). The second command uses an existing record to demonstrate the check.

~~~sh
python -BS -m tools.territories --out runs/task-cz
python -BS -m tools.review_run --task territories-80 --submission examples/study/territories/bayes --html --out runs/check-cz
~~~

The receipt should flag the identical archived output. For new submissions, check provenance and settings even if the file checks pass. Share the [source attribution and adaptation notice](../examples/study/territories/README.md) with any redistributed extracts. The underlying Czech Statistical Office data are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
