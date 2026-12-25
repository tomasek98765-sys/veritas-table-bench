# Recorded evaluation · 0.2.0

For the later comparison of two frozen classifiers on 864 new questions, see [the Depots study](study.md). The historical results here use different inputs and conditions.

**The decision to give a number matters as much as the number itself.** On the 320 stress cases, checking both the code and label reduced unsupported answers from 90 to zero. The same change lost 47 previously passing cases and fixed 27. The stricter rule often declined to decide when it encountered an explicitly withdrawn term.

## Text input results

An exact pass requires the right decision, any requested value and unit, and the complete row evidence. A pair passes only when both questions pass. Unsupported means a definite answer on a conflict or missing-selector case. Abstentions count as failures.

| Suite | Reader | Exact | Both in pair | Unsupported | Abstained |
| --- | --- | ---: | ---: | ---: | ---: |
| Core | ID only | 65/120 | 0/50 | 55 | 0 |
| Core | ID and label | 120/120 | 50/50 | 0 | 0 |
| Core | Astra | 120/120 | 50/50 | 0 | 0 |
| Corrections | ID only | 3/20 | 0/8 | 6 | 11 |
| Corrections | ID and label | 1/20 | 0/8 | 1 | 18 |
| Corrections | Astra | 20/20 | 8/8 | 0 | 0 |
| Stress | ID only | 72/320 | 0/128 | 90 | 158 |
| Stress | ID and label | 52/320 | 20/128 | 0 | 257 |
| Stress | Astra | 320/320 | 128/128 | 0 | 0 |
| US census | ID only | 22/40 | 0/16 | 18 | 0 |
| US census | ID and label | 40/40 | 16/16 | 0 | 0 |
| US census | Astra | 40/40 | 16/16 | 0 | 0 |

## How to inspect the results

1. Open [START.html](../START.html) locally to compare systems, filter by problem type and inspect individual rows.
2. Run **python -m tools.replay --out runs/replay** from a source checkout. The command recomputes both rules and rescores the raw saved reader outputs. It makes no model calls. Compare the rebuilt page with the checked-in page.
3. See [the recorded batches](../examples/astra/) for the task text, raw TSVs, exact byte hashes and converted JSONL. [The converter](../examples/astra/convert.py) maps the field representation. It never consults a reference answer.
4. To reproduce the extended reader packets separately, run **python -m tools.reader_packets --out runs/reader-inputs**. Unit tests check the input and raw output digests against the saved records.

## Design and limits

- All three systems used CSV and the text track. In the 2020 and 2010 [Census extracts](../reference/README.md) the row IDs recur across documents. The year supplied in the task and document key determines the source. Other tables are fictional.
- The two deterministic readers are simple lookup rules. They see one question at a time. The second rule finds known IDs and names, handles some delimiters and may abstain on multiple matches. It has no general mechanism for interpreting a correction. With the active selectors explicitly provided on the structured track, it passes 20/20 correction cases. That track uses extra information and is excluded from the table.
- “Astra” denotes GPT-6.3 Astra Ultra. Seven separate cloud conversations read the two initial batches, four batches of 80 stress cases and one batch of 40 Census cases. Readers were instructed to work only from the provided CSVs, questions and instructions, with code limited to file handling and format checks. The answer keys were excluded from the reader packets. Directory separation and instructions were used within a shared workspace. There was no independently audited isolation.
- The readers could see multiple questions, including both sides of some pairs. Questions are related. AI assistance from the same model family was used to develop the fixtures. The initial benchmark informed the lookup rules. No other commercial model was tested here.
- The recorded reader made one pass over each batch. Model snapshot and sampling settings were unavailable. Perfect results on these specific examples say little about performance on unrelated tasks. The useful comparison for future changes is on new, independently authored cases with one question per call.
- PDF checks validate extraction of five generated one-page tables and 200 data cells against CSV. The model was never asked to parse those PDFs. The JavaScript tests simulate a DOM and do not verify browser layout.

See [the earlier pilot record](pilot.md) and [the exact scoring rules](scoring.md).
