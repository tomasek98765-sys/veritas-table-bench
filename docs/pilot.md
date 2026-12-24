# Initial pilot · 0.1.0 · 24 December 2026

This historical record covers the first two suites. For the expanded evaluation, see [the 0.2.0 results](results.md).

## Question

Can a table assistant detect when a code and a name disagree, cite both rows, and decline to invent a number when a selector is missing? How does that change when the question explicitly withdraws an earlier code or excludes a comparison name?

## Frozen inputs

| Suite | Source | Czech | English | Answers | Conflicts | Unknowns | Pairs |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| benchmark | 5 CSVs, 50 rows | 80 | 40 | 50 | 50 | 20 | 50 |
| challenge | 1 CSV, 10 rows | 10 | 10 | 8 | 8 | 4 | 8 |

The main suite covers mobile plans, freight limits, account entries, laboratory readings and electricity use. Each pair changes one selector while preserving wording, document and language. The main suite changes the code in 25 pairs and the name in 25. The 20 unpaired questions lack a code in ten cases, a label in five and both in five. The separate challenge uses fictional water level changes. It adds withdrawn codes, comparison labels and longer names with a familiar prefix. The challenge was authored separately after the main pilot and frozen before scoring it.

In both suites each case identifies the one document to consult. Row IDs are local to that document. A response passes only if its decision, citations and any requested numeric value and unit are correct. A whole pair passes if both cases pass. See [scoring.md](scoring.md) for precise definitions. The questions in a pair are related observations, so the 140 cases should never be treated as independent samples of real user traffic.

## Procedure

1. Validate CSV rows, question IDs, literal selector mentions, paired wording and expected row references. This catches many editing errors. A reviewer still needs to check what the wording actually means.
2. Use the text export without selector annotations, expected answers or pair IDs. The two rules process each question separately. The first finds known row IDs. The second also checks names and handles some delimiters and longer known names. Both can abstain on multiple matches. Neither implements a general understanding of instructions that revoke a previous selector.
3. For each suite a separate cloud agent configured as GPT-6.3 Astra with Ultra reasoning received the packet and task instructions in a fresh conversation. The reader was asked to read the evidence directly and write literal TSV decisions, with code limited to file handling and format checks. The challenge instructions explicitly mention corrections. Files were separated by directory and instruction within one shared workspace. Access isolation was not independently audited.
4. Preserve the reader outputs in [examples/astra](../examples/astra/) and the challenge subfolder. Each holds task.txt, answers.tsv, predictions.jsonl and a byte digest list for the exported packet and raw answers. The converter changes the field representation only. The replay verifies equality before scoring. The primary evidence is the recorded output. Sampling controls and an immutable model snapshot were unavailable.
5. The same evaluator scores all three runs in each suite. Run the replay from the source directory to regenerate the two reports. A report's suite_sha256 identifies the normalized documents and aligned questions with references. This differs from a digest of a raw input file.

## Observations

| Suite | System | Passed | Complete pairs | Unsupported answers | Abstentions |
| --- | --- | ---: | ---: | ---: | ---: |
| Main | ID | 65/120 | 0/50 | 55 | 0 |
| Main | ID and name | 120/120 | 50/50 | 0 | 0 |
| Main | Astra | 120/120 | 50/50 | 0 | 0 |
| Challenge | ID | 3/20 | 0/8 | 6 | 11 |
| Challenge | ID and name | 1/20 | 0/8 | 1 | 18 |
| Challenge | Astra | 20/20 | 8/8 | 0 | 0 |

The ID rule answers all 50 unambiguous main questions correctly. It also supplies a number on all 50 conflicts and five missing-label cases. On the challenge, checking the label reduces unsupported numbers from six to one while increasing abstentions from eleven to eighteen. The one remaining unsupported answer is c017. The withdrawn B60 exists, but the current B61 has no entry.

A separate diagnostic supplies the correct current ID and label to the rules. On the challenge, the ID and name rule then passes 20/20, up from 1/20 on text alone. This localizes the observed failures to selecting the active terms in a sentence. The structured diagnostic uses additional annotations and is excluded from the text comparison. Reproduce it with the following command.

~~~sh
python -m veritas demo --suite challenge --track structured --out runs/structured
~~~

Astra resolved both batches in full. These are small, synthetic, instruction-rich trials with one reading per suite. Both the data and the recorded readers used the same model family. The reader could see multiple questions together. The rules saw a single question at a time. The simpler suite informed rule development. No estimate of real-world accuracy, repeatability, speed, cost or superiority to other models follows from this pilot.

## File and interface checks

All five PDFs were generated from the same fixtures as the CSVs. A separate extraction step with pdfplumber compared their headers and all 200 data cells after normalizing decimal commas and minus signs. The reader saw CSV. PDF validation tests the import path only. The PDF adapter expects one ruled table on one page. It does not process scans or merged cells.

The HTML contains all report data and an offline script with a content security policy. The bundled Node test exercises filters, pairs, suite switching and 420 case and system views in a simulated DOM. Browser layout and touch interaction still require visual testing. A simple summary remains readable if the client script is disabled.

The pilot used Python 3.12.16, pdfplumber 0.11.9, ReportLab 4.4.10 for fixture creation and Node.js 24.24.0 for the optional interface test. The 0.1.0 developer package contained the library and CLI. Version 0.2.0 adds all four datasets to the wheel. To regenerate fixtures in a fresh directory, use the commands below. The full build requires ReportLab and the DejaVu Sans regular and bold TTF files. The generator accepts --font-dir.

~~~sh
python tools/build_benchmark.py --tables-only --out runs/fixtures
python tools/build_benchmark.py --out runs/with-pdf
~~~

## Follow-up from the pilot

1. Have an independent reader review the challenge wording and references. Freeze a new evaluation set from material with confirmed reuse permissions before testing more systems.
2. Compare the same solver with only one question per call, a fixed prompt and repeated runs. Keep corrected selectors, negatives and near-duplicate names as separate categories. Measure unsupported answers and abstentions together.
3. Exercise the HTML in mobile and desktop browsers. Check the filter, second member of a pair, print layout and switching to the challenge.
4. The project uses the name Veritas Table Bench and the MIT license as of version 0.2.0.
