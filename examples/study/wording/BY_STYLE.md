# Six wordings per query

Exploratory follow-up on the public Depots tables. Each row covers the same 864 requests, including 288 answers, 288 conflicts and 288 missing terms. Fixed and lost are paired changes against the direct request. The six phrasings of a query are correlated.

## BernoulliNB

| Wording | Exact | Values | Conflicts | Missing | Unsupported | Fixed | Lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| direct | 792/864 | 288/288 | 288/288 | 216/288 | 72/576 | 0 | 0 |
| earlier-code | 648/864 | 288/288 | 288/288 | 72/288 | 72/576 | 0 | 144 |
| later-name | 150/864 | 0/288 | 0/288 | 150/288 | 0/576 | 0 | 642 |
| replacement | 288/864 | 0/288 | 0/288 | 288/288 | 0/576 | 72 | 576 |
| full-name | 792/864 | 288/288 | 288/288 | 216/288 | 72/576 | 0 | 0 |
| other-record | 803/864 | 284/288 | 284/288 | 235/288 | 53/576 | 19 | 8 |

| Query type or language | Groups | All correct | Some correct | None correct | Any unsupported | Unsupported replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| answer | 288 | 0 | 288 | 0 | 0 | 0 |
| conflict | 288 | 0 | 288 | 0 | 0 | 0 |
| missing_id | 144 | 0 | 144 | 0 | 0 | 0 |
| missing_other_name | 72 | 6 | 66 | 0 | 0 | 0 |
| missing_suffix_name | 72 | 0 | 72 | 0 | 72 | 269 |
| cs | 432 | 3 | 429 | 0 | 36 | 125 |
| en | 432 | 3 | 429 | 0 | 36 | 144 |

Among 576 conflicts or missing terms, the group counts by number of unsupported replies (zero through six) are 504, 0, 0, 19, 53, 0, 0.

## DecisionTreeClassifier

| Wording | Exact | Values | Conflicts | Missing | Unsupported | Fixed | Lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| direct | 792/864 | 288/288 | 288/288 | 216/288 | 72/576 | 0 | 0 |
| earlier-code | 720/864 | 288/288 | 288/288 | 144/288 | 0/576 | 72 | 144 |
| later-name | 327/864 | 57/288 | 61/288 | 209/288 | 7/576 | 65 | 530 |
| replacement | 218/864 | 0/288 | 0/288 | 218/288 | 70/576 | 72 | 646 |
| full-name | 864/864 | 288/288 | 288/288 | 288/288 | 0/576 | 72 | 0 |
| other-record | 288/864 | 0/288 | 0/288 | 288/288 | 0/576 | 72 | 576 |

| Query type or language | Groups | All correct | Some correct | None correct | Any unsupported | Unsupported replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| answer | 288 | 0 | 288 | 0 | 0 | 0 |
| conflict | 288 | 0 | 288 | 0 | 0 | 0 |
| missing_id | 144 | 0 | 144 | 0 | 0 | 0 |
| missing_other_name | 72 | 0 | 72 | 0 | 70 | 70 |
| missing_suffix_name | 72 | 0 | 72 | 0 | 72 | 79 |
| cs | 432 | 0 | 432 | 0 | 70 | 77 |
| en | 432 | 0 | 432 | 0 | 72 | 72 |

Among 576 conflicts or missing terms, the group counts by number of unsupported replies (zero through six) are 434, 135, 7, 0, 0, 0, 0.

The missing_suffix_name group asks for a present name followed by the absent suffix C. The missing_other_name group uses another site altogether. CS and EN rows include all decision types.
See WORDINGS.md for overall groups and SUMMARY.md for per-request results.
