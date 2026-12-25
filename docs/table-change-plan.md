# Does the answer follow a changed table?

Protocol written 25 December 2026 before drawing data. This is a prospective local study. The authors of the test also supply the readers. No external timestamp, independent author or private training history is implied.

## Hypothesis and scope

A lookup may produce a real number and cite a real row yet answer a cancelled request. A more demanding check keeps the question fixed and changes the evidence. Will the same reader return two distinct correct values, flag the two conflicts and withhold a number in both absence cases? Count every attempt, including failures.

The [earlier study](study.md) motivated these tests. We reuse both frozen supervised classifiers, their shared decoder, single-turn instructions and exact scoring rules. Neither model receives the intended selectors. The two classifiers were trained on 500 development questions and were frozen before the new tables, question templates or draw were created. We know the earlier public results and have chosen a diagnostic task. This is a new sample for these fits and does not establish performance on unrelated tables or generative models.

## Freeze and draw

1. Use BernoulliNB followed by DecisionTreeClassifier. Keep [training and decoding settings](study-plan.md#freeze-before-sampling) unchanged. Verify both weight hashes, the 500 training request IDs, the reader implementation and the scoring rules against the frozen record. No retraining, retries, postprocessing or new instructions.
2. Commit the generator, independent checks and measurement rules before selecting the seed. Test their mechanics with separate, deterministic fixtures. Draw **one** 128-bit seed using system randomness and save it before collecting outputs. Retain a failed validation or run. Document any correction rather than selecting data by performance.
3. Generate 24 synthetic table families with eight rows each. Each family has six versions, two questions and two languages. Balance changing the code and changing the name. Use four bilingual templates equally often for each choice. Keep the same unit, row order and question strings within a family. File order, positions and opaque document names must not encode the answer.
4. Verify cell changes, language alignment, all 192 answer/conflict pairs, and absence of overlapping question text or complete code and name combinations with the public development and Depots data. Save a comparison plan binding all 576 requests, the answer key, reader specifications and order before inference. Keep that digest outside the reader folders.
5. Stage each classifier in a separate fresh process with its weights, reader code and only the public projection of the same packet. Keep plans, keys and previous submissions outside the reader folders. Preserve the two unedited first-attempt response files and the manifests. Subsequent demonstrations with the released data are public replications.

Use evaluator **0.3.0rc4** at commit **c691e682be6164021cc69c56efa011e7d713fc3a**. Any change to the model, scoring or protocol code requires a new plan. Hold the full research history in a separate branch until the work has been checked.

| Frozen file | SHA-256 |
| --- | --- |
| tools/learned_reader.py | d7fd3c60b67f8d36883518947b02c74a7fa696cd9e5a50056aab1e871f9e33dd |
| examples/study/models/training-ids.txt | 5ec94eaefad681f9daf6628b009c23108790c7eb4ec86d4a8e114ae23ab7e23a |
| veritas/protocol.py | dad4332c6cd883eacc691ba8dd6ae989e8fa6b314bed3d8a86e8152fd391072a |
| veritas/scoring.py | 37a21b184ac34a36d327947aa78ea421003790de17608e429fe26bfdae45a6ab |
| veritas/study_metrics.py | af76618225a82a74b46fd00a2ca459ac058d16c0b0d624d0a43bccf729b75c5e |

## Six versions per question

For one language, two questions differ only in a single selector. In the first table one is an answer and the other a conflict. The second table changes one value on the matching row. The next two interchange the two alternative selectors on those rows and repeat the same value change. This reverses which question is answerable. The last two remove the common selector or both alternatives by substituting fresh strings, so exactly one requested selector is missing in either case. Check each of the six versions against its own table. The document and opaque request IDs vary by version as required by the protocol.

| Role for one fixed question | Change to the evidence | Required response |
| --- | --- | --- |
| First value | Both selectors identify a row | Its number, unit and ID |
| Updated value | Only that row’s value changes | The new number, same unit and ID |
| Split match | The selectors identify two rows | Conflict and both IDs |
| Split match after a value change | Only the number on one matched row changes | Same conflict and both IDs |
| Code missing | No row has the requested ID | Unknown without citations |
| Name missing | No row has the requested name | Unknown without citations |

## Outcomes fixed before collection

- **Primary** · For each reader, count questions correct on **all six** versions out of 96. A question groups one literal string, language and intended code and name. Also report the four counts for both readers passing, only the first, only the second or neither. A failed request never counts as correct.
- **Detail** · Show exact passes on all 576 requests and on each decision category out of 192. For each pair of versions in the table above count both correct out of 96. Count numeric answers on conflicts or missing selectors out of 384, and questions affected at least once out of 96. Check numbers against the actual cited row and unit. Count cases where the same parsed numeric answer, unit and citations were repeated despite a changed target value.
- **Structure** · Report by language and template. Count families with all 24 correct out of 24 families. For each reader, show the first failure ordered by family number then packet ID, if one occurs, preserving the original table, prompt, reply and expected evidence. Separately show the first unsupported number under the same ordering, if any. Do not select a seed or tune a model based on these results.

The 576 prompts share 24 synthetic families and four template pairs. The 96 groups include translations. Use descriptive counts. Do not treat them as independent trials, average across incompatible studies or claim population estimates.
