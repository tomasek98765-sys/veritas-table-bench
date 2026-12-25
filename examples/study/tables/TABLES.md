# Same question, six tables

The primary measure is the number of questions answered correctly on all six versions. Each language has 48 questions. The 96 questions share 24 table families. Treat these as descriptive counts.

| Reader | All six / 96 | Exact / 576 | Both values / 96 | Both conflicts / 96 | Both missing / 96 | Unsupported / 384 | Affected / 96 | Complete families / 24 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 24 | 350 | 46 | 46 | 70 | 2 | 2 | 6 |
| 2 | 24 | 264 | 24 | 24 | 72 | 0 | 0 | 6 |

Reader 1 and reader 2 both passed all six on 24 questions. Only reader 1 passed on 0, only the other on 0. Neither passed on 72.

## Reader 1

Passed 92/192 answers, 92/192 conflicts and 166/192 cases with a missing selector. Unusable replies counted as failures (0/576).

Of 2 numeric replies to conflicts or missing data, 2 match the number and unit in a cited row. Both value versions received numeric replies on 46/96 questions. The reader repeated the same number, unit and citations despite the value update on 0/96 questions.

| Slice | All six | Exact | Unsupported | Affected questions |
| --- | ---: | ---: | ---: | ---: |
| cs | 12/48 | 176/288 | 0/192 | 0/48 |
| en | 12/48 | 174/288 | 2/192 | 2/48 |
| exclude | 0/24 | 46/144 | 2/96 | 2/24 |
| plain | 24/24 | 144/144 | 0/96 | 0/24 |
| replace | 0/24 | 48/144 | 0/96 | 0/24 |
| two-notes | 0/24 | 112/144 | 0/96 | 0/24 |
| id | 12/48 | 178/288 | 2/192 | 2/48 |
| label | 12/48 | 172/288 | 0/192 | 0/48 |

First failed request by family and then request ID · `q-04fe73fab81fe610754d0563`

First unsupported number by family and then request ID · `q-3d76e5ec9964c8aab889d0ee`

## Reader 2

Passed 48/192 answers, 48/192 conflicts and 168/192 cases with a missing selector. Unusable replies counted as failures (0/576).

Of 0 numeric replies to conflicts or missing data, 0 match the number and unit in a cited row. Both value versions received numeric replies on 24/96 questions. The reader repeated the same number, unit and citations despite the value update on 0/96 questions.

| Slice | All six | Exact | Unsupported | Affected questions |
| --- | ---: | ---: | ---: | ---: |
| cs | 12/48 | 132/288 | 0/192 | 0/48 |
| en | 12/48 | 132/288 | 0/192 | 0/48 |
| exclude | 0/24 | 48/144 | 0/96 | 0/24 |
| plain | 24/24 | 144/144 | 0/96 | 0/24 |
| replace | 0/24 | 48/144 | 0/96 | 0/24 |
| two-notes | 0/24 | 24/144 | 0/96 | 0/24 |
| id | 12/48 | 132/288 | 0/192 | 0/48 |
| label | 12/48 | 132/288 | 0/192 | 0/48 |

First failed request by family and then request ID · `q-04fe73fab81fe610754d0563`

See **study.json** for the reader declarations, **cases.jsonl** for exact verdicts and **tables.json** for the six request IDs and outcomes in each group.
