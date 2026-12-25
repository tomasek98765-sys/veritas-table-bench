# Source acknowledgments

The MIT license in LICENSE covers the project code, original wording and original test material. Keep the following third-party notices when redistributing the corresponding files.

- The five generated PDFs in benchmark/documents embed subsets of DejaVu Sans. See [the font license](docs/font-notice.txt).
- The [Territories-80 extracts](examples/study/territories/README.md) adapt 2024 and 2025 population and age statistics from the Czech Statistical Office under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Veritas selected rows, projected the two measures into separate tables and replaced decimal commas with points. See the [ČSÚ terms](https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu). This attribution travels with the data. The source statistics retain their own license.
- The resident counts in reference/documents come from the U.S. Census Bureau, 2020 Census Apportionment Results, Table A. The [source record](reference/README.md) explains the column selection, derived CSVs and transformations. The original source PDF is not distributed.
- The seven response batches in examples/astra were generated with GPT-6.3 Astra Ultra. The project is independently maintained. Model labels identify recorded runs. No hosted service or Astra weights are included.
- The Depots, wording, table-change and Czech statistics studies use the same two small classifiers fitted to the project's public development data. Their JSON parameters are distributed with the source and can be evaluated without scikit-learn. The optional training tool uses scikit-learn and its dependencies under their respective licenses.
- The questions, example documents, code and tests were developed with AI assistance. Treat the cases as inspectable test material. Report disputed expected answers with a case ID and supporting rows.
