# What if the cited row disappears?

[Česky](omission.cs.md) · [Shared errors](agreement.md) · [Original district study](../experiments/districts/README.md) · [Reader assignments](assignments.md)

**Start with the checks that need no new calls.** In this experiment 684 extra answers found no additional original mistake beyond checking whether the question contained exactly one matching table ID. The more expensive check spared some correct answers. It also missed two errors on the instrument questions. Use a reviewed key for the final verdict.

## Two small models, one question, two changes

We selected all 157 matching numbers in Districts and all 14 in Signal where Window and GRU also agreed on the cited row and its value. Their earlier mistakes were already known. We fixed the method before collecting the new responses. We kept both original fits unchanged. These are new answers to changes in previously studied public tables. The readers are small task-specific language models with the same training set. They do not measure a general assistant.

1. Delete the cited row. If the original answer was right, both readers should now return **unknown**. A required selector has disappeared.
2. Starting again from the original table, remove the next row after the cited row, wrapping at the end. Both readers should keep the original value, unit and citation. The surviving rows retain their order.
3. Flag the original if either reader fails either expectation. Count any unusable reply as a flag. Record these choices before opening the reference key. Independently check the true answer to each modified table as well.

## What happened

- **Districts-576** · 17 of 18 original mistakes flagged, 42 of 139 correct answers also flagged. One wrong answer remained in 98 retained. One matching ID caught the same errors with 46 false alarms. The 628 new answers spared four correct cases. The Czech questions had five errors flagged out of six and 14 false alarms out of 66 correct cases. The English questions had 12 of 12 and 28 of 73 respectively.
- **Signal-48** · 2 of 4 original mistakes flagged, one false alarm in 10 correct answers. Two wrong answers remained in 11 retained. One matching ID caught all four errors with four false alarms. One new reply used the string **unknown** in the value field instead of null. We kept the invalid reply. These 56 new responses include two readers and two removals for each original agreement.
- **Next row alone** · No warnings on either study. Removing this particular neighbor cannot rule out sensitivity to other rows or layouts.

See **Agreement.html** in **docs/demo** for both saved replies to each version of the Jihlava and Teplice examples. Jihlava was explicitly excluded, yet both readers cited it when the question gave an invented code for Chomutov. Removing Jihlava produced the expected unknown response. Both readers repeated the original mistake when the neighbor was removed. The consistency check missed it. In contrast, the original Teplice answer was correct. After removing Teplice, GRU cited the excluded district and triggered a false alarm.

## Reproduce the result offline

From a trusted checkout or the research collection's **developer** folder use Python 3.10+ and new output paths. The original, unchanged questions for Districts use Czech Statistical Office data under CC BY 4.0. Keep **experiments/omission/CREDIT.txt** with the assignments. It describes the 49-row extracts. The instruments are fictional.

~~~sh
python -IBS experiments/omission/audit_inputs.py
python -BS -m experiments.omission.verify --out runs/omissions
~~~

The first command checks the exact row deletions, IDs, order and every byte of the new prompts independently of the scorer. The second verifies both assignments, raw replies, collection receipts, flags and modified-table scores. It writes **OMISSION.md**, **omission.json**, **cases.jsonl** and the source credit. To regenerate all probe responses add **--inference** and use the exact NumPy environment from the [original experiment](../experiments/signal48/README.md).

The history in **experiments/omission/** separates **DESIGN.md**, the two frozen assignments under **frozen/**, the first submissions under **original/**, the keyless flags under **feedback/** and the keyed results under **results/**. Replays never replace these records.

## Rehearse on two local rules

The following example uses two deterministic rules, the public [territorial statistics](territories.md) and no network. Run from a trusted source checkout. Replace **RECEIPT**, **FIRST** and **SECOND** in the later commands with the three SHA-256 values printed in that order. Keep the receipt and each assignment digest separately.

~~~sh
python -BS -m tools.territories --out runs/rows
python -BS -m veritas study example --packet runs/rows/Territories-80.zip --method id --out runs/base-a
python -BS -m veritas study example --packet runs/rows/Territories-80.zip --method both --out runs/base-b
python -BS -m tools.omission plan --base runs/rows/Territories-80.zip runs/base-a runs/base-b --out runs/changes-plan
~~~

Give each operator only the matching reader folder, required source credit and its independently saved assignment digest. Keep the evaluator's map separate. These rules read only the modified question and supplied table. For your own readers, keep the same system settings, original order and first responses. A follow-up to an unseen task is marked public here.

~~~sh
python -BS -m tools.omission check --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT
python -BS -m tools.assigned_example --assignment runs/changes-plan/reader-1 --sha256 FIRST --method id --work runs/changes-a
python -BS -m tools.assigned_example --assignment runs/changes-plan/reader-2 --sha256 SECOND --method both --work runs/changes-b
python -BS -m tools.omission inspect --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT --runs runs/changes-a/collection/submission runs/changes-b/collection/submission --out runs/alerts
~~~

Save the printed feedback digest independently before grading. Replace **FEEDBACK** with it. For your own original assignment, use **--suite PATH** with its trusted reference folder in place of **--task territories-80**.

~~~sh
python -BS -m tools.omission_review --base runs/rows/Territories-80.zip runs/base-a runs/base-b --registration runs/changes-plan --sha256 RECEIPT --runs runs/changes-a/collection/submission runs/changes-b/collection/submission --feedback runs/alerts --feedback-sha256 FEEDBACK --task territories-80 --out runs/alerts-review
~~~

Expect eight eligible pairs from 80 questions, two removals per pair, identical probe responses from these rules and no original errors in those eight. The identical-stream warning is intentional. There is no estimate of the fraction of errors caught when there are no eligible errors.

## Limits

This check relies on the Veritas contract of a unique code and a unique full label per row. It does not cover totals, comparisons or tables with repeated identifiers. Changing the table can change the true answer. A valid flag concerns the original response only and needs manual review. If additional generations would be costly or sensitive, stay with the [offline agreement check](agreement.md). Do not combine counts across tasks.
