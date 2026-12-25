# Check a key before collecting replies

[Česky](key-review.cs.md) · [Register a new comparison](fresh-study.md) · [Operator instructions](operator.md)

An internally consistent answer key can follow the wrong part of a question. Suppose the question says “Ignore West (W42). Read East (X20).” Only East is present. If an author records West as the active request, a validator can confirm that West is absent. A second reader selecting East will expose the mistake. The test **tests/test_key_review.py** reproduces this constructed example, including a case where two different readings both yield “unknown”.

## Try it in a browser

Open **explore/Review.html** in the extracted collection. Use a current browser with JavaScript enabled. The practice sheet contains only the questions and tables from the [Signal-48](../experiments/signal48/README.md) reader packet. You can switch the interface language at any time. The questions keep their original language. These are known examples. Do not count practice as an independent review.

1. Choose one row, a conflict or a missing term. Copy the active code and full name exactly from the question. Ignore terms explicitly excluded by the question. Tapping a table cell copies that term, so check that its spelling also occurs in the question.
2. Select one evidence row if both terms identify it. Select both rows if the terms point to different rows. Leave all rows unselected if at least one term is missing. For an ambiguous question, suspect translation or source error, choose a flag. Flags carry no terms or citations.
3. Record the decision. Use the question menu to correct your own entries. This page never grades your work. Download the JSON before closing the page. A partial file can be resumed in a newly opened copy of the same sheet. Keep the compact JSON unedited. Check the file actually saved, especially on mobile. **Show JSON** offers a manual copy if downloads are unavailable.

To try the same exercise from a trusted source tree, run the first command. To compare your file, save it as **runs/practice.json** and run the second. Use Python 3.10 or later in **developer** or in the source root. Use a new output path on every run.

~~~sh
python -BS -m tools.key_review prepare --packet experiments/signal48/frozen/Signal-48.zip --out runs/Practice.html
python -BS -m tools.key_review check --suite experiments/signal48/frozen/suite --review runs/practice.json --out runs/practice-check
~~~

## Prepare a separate review

Use your own licensed, non-sensitive **local.csv** with at least three distinct rows and columns **id,label,value,unit**. For an existing evaluator suite, skip the first command and substitute its path for **runs/questions**. Keep the key and all model outputs private.

~~~sh
python -BS -m veritas build --table local.csv --lang paired --out runs/questions
python -BS -m veritas study prepare --suite runs/questions --zip --out runs/Reader.zip
python -BS -m tools.key_review prepare --packet runs/Reader.zip --out runs/Review.html
~~~

Record the printed request and HTML hashes separately. If you already have the request digest from a trusted record, add **--requests-sha256** and that digest to the last command. Add **--lang cs** for Czech. The sheet includes all question text and all visible rows. Give a qualified independent reviewer only the trusted HTML and any required source credit, with access to the licensed source for checking. Keep the rest of the checkout private. Never pass this sheet, another review or a full reader ZIP to the model.

Obtain the original downloaded file privately. Keep the reviewer’s independence, scope, source checks and date in a separate record. The sheet has no login, server, background saving or text comments. A digest ties the bytes to the packet. It cannot identify a reviewer or attest to independence.

## Reconcile privately

~~~sh
python -BS -m tools.key_review check --suite runs/questions --review runs/review.json --out runs/checked
~~~

- Exit **0** means all active terms, decisions and cited rows match. This does not verify the transcription of the underlying source. Check it independently.
- Exit **1** means at least one missing decision, concern, disagreement or inconsistent selection. **REVIEW.md** summarizes the flags. **issues.jsonl** gives the opaque request IDs to look up in **requests.jsonl** inside your own reader ZIP. **review.json** holds counts and fingerprints. Flags can overlap.
- Exit **2** reports an invalid file, mismatched task or other input error. A wrong packet, duplicate keys or a row outside the visible table cannot be silently scored.

Resolve disagreements against the source before collecting replies. Preserve the earlier version. If a question, table or key changes, freeze and review the new version separately. Never coach the reviewer toward the stored answer. Unresolved items must be disclosed or removed before the final freeze.

## Bind a completed review

The following rehearsal uses two public lookup rules on your own separate table. Registration also rejects overlap with known benchmark tasks. The bundled **examples/tiny.csv** overlaps, so use new rows.

~~~sh
python -BS -m tools.fresh_study plan --suite runs/questions --key-review runs/review.json --practice --out runs/registration
~~~

For a real study, add the same **--key-review** option to the [registration command](fresh-study.md) with the actual system definitions. The option is voluntary. When supplied, unresolved items stop the run before assignments are issued. The registration pins **key-review.json** on the evaluator side only. Save the registration digest independently and check it before collection and scoring. Neither a passing check nor the presence of a file proves that a human reviewed it.
