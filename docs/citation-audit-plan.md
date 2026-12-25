# Which errors survive a check of the answer and the cited values?

## Scope

This is a retrospective analysis. We have already seen the benchmark scores and specific errors, including the wrong district in the Czech pilot. This note fixes the calculation before we tally the additional comparisons. It does not establish independent registration, a new holdout or a new model run.

Use the frozen **Veritas-0.3.0.zip**, SHA-256 `93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a`, built from commit `8987f4a8a0368ae62cac5292fee4246539041774`. Include every saved first attempt from BernoulliNB and DecisionTreeClassifier, trained locally on 500 development questions and paired with the same lookup procedure. Exclude those development questions and the historical batched demonstration. No provider calls, invented predictions, edited outputs or retries.

| Task | Requests per reader | Unit of observation |
| --- | ---: | --- |
| Depots | 864 | One question on one fictional table |
| Wordings | 5,184 | One of six phrasings per question, including the original |
| Tables | 576 | One of six tables per question |
| Territories | 80 | One language, year and measure per query in the Czech pilot |

Keep all eight rows of results separate. Confirm that the Depots prompts and the corresponding first replies are repeated in Wordings. Do not add scores or treat the records as independent trials. Report descriptive counts only. Retain the request ID, language and reader with every verdict.

## Three nested checks

Read the packet and original response text as data. Recover the intended code and label from the saved reviewer annotations. Derive the reference directly from the displayed table. Either missing selector requires `unknown` with no citation. Two different rows require `conflict` with both rows, even if the values match. One shared row requires `answer` with its value, unit and ID.

1. **Row consistency** accepts a numeric reply only if it cites one existing row with that exact decimal value and unit. It accepts a conflict if two distinct cited rows exist. It accepts an unknown reply with no citations. This check has no answer key and establishes internal consistency only.
2. **Answer and row consistency** also requires the correct decision and, for a numeric reply, the exact expected value and unit. It knows what should be answered. It does not check which particular rows were required.
3. **Exact evidence** additionally requires the set of citations to equal the required set. Order does not matter. Compare every resulting pass or failure with the 0.3.0 evaluator, keeping the independent calculation separate.

For the fixed record, verify identity, coverage, prompt digests, usable JSON, unique IDs and status-specific output structure. Unexpected data or an incomplete archive invalidates the calculation. Never discard a case to improve a result.

## Primary result and context

Report the number accepted by check 2 and rejected by check 3, out of all accepted by check 2. A zero denominator means the fraction is undefined. List every such request with its required and actual citations. Show results by language and decision. Record which required conflict rows have equal values.

Also report each check's pass count over all attempts, and how often a number that matches its cited row fails the exact check, out of all numbers matching their cited row. Report the cases that returned a number when a conflict or unknown was required separately. Include every zero. Verify that the pass sets are nested. Check the two repeated task subsets explicitly.
