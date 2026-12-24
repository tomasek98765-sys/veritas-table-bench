# Change log

## 0.2.0 · 2026-12-24

- Expanded the text benchmark from 140 to 500 cases across four suites, with two time-specific Census extracts and eight new synthetic tables.
- Added a bilingual offline report with filters for changed decisions, missing evidence, unsupported answers and abstentions. Included five additional reader batches, raw outputs and reproducible packet checks.
- Added the build command for private CSVs, content-specific generated question IDs and a guide in each new export.
- Added per-case comparison with the first run and a CI exit code for lost passes and newly unsupported answers.
- Included all suites in the installable Python package. Added a GitHub Actions workflow, issue and pull request templates, contribution guidance and the MIT license.

## 0.1.0 · 2026-12-24

- Initial prototype with the core and correction suites, two lookup rules, an offline Czech report and a strict JSONL evaluator.
- Included two recorded model batches and a PDF verification path for five synthetic tables.
