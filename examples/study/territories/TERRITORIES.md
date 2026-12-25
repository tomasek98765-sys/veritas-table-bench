# Territories-80

The primary measure counts exact passes on 80 public requests. Each includes one eight-row extract.
See SUMMARY.md for reader declarations and evidence counts. The ten intents repeat in both languages,
across two dates and two measures. Treat the counts as related descriptive results.

| Run | Exact / 80 | Pairs / 32 | Translations / 40 | All four / 20 | Equal-value conflicts / 16 | Unsupported / 48 | Right value and unit, wrong citation / 32 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 52 | 18 | 24 | 12 | 16 | 0 | 0 |
| 2 | 48 | 16 | 24 | 12 | 8 | 0 | 0 |

The first five measures count successes. Pairs require both the answer and the conflict. Translations require both languages. All four requires both years and both measures for one query in one language. The last two columns count errors.

## Run 1

| Slice | Exact |
| --- | ---: |
| cs | 24/40 |
| en | 28/40 |
| 2024 | 26/40 |
| 2025 | 26/40 |
| people | 28/40 |
| years | 24/40 |

- First failure in request ID order · q-0a191cdaa0aead6f20440f38
- First unsupported number in request ID order · none
- First correct value and unit with wrong citation in request ID order · none

## Run 2

| Slice | Exact |
| --- | ---: |
| cs | 24/40 |
| en | 24/40 |
| 2024 | 24/40 |
| 2025 | 24/40 |
| people | 24/40 |
| years | 24/40 |

- First failure in request ID order · q-05e0fe2e0e4b28b133edddb5
- First unsupported number in request ID order · none
- First correct value and unit with wrong citation in request ID order · none

## Sources

Data credit for the evaluator and operator. Do not append this text to prompts.

Czech Statistical Office (Český statistický úřad, ČSÚ), Population of Municipalities.
First table, page 1, 1 January 2024 and 1 January 2025, products 130072-24 and 130072-25.
https://csu.gov.cz/produkty/pocet-obyvatel-v-obcich-9vln2prayv
https://csu.gov.cz/produkty/pocet-obyvatel-v-obcich-rlm0s92pwn
https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=1
https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=1

Veritas selected eight rows, separated population and age into two tables per year,
changed decimal commas to points, added units and wrote the questions. This is an
adapted extract. The 2025 edition includes the correction of 6 June 2025.
The source data retain the CC BY 4.0 license. Preserve these credits.
https://creativecommons.org/licenses/by/4.0/
https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu

Upravený výběr z publikací ČSÚ Počet obyvatel v obcích k 1. lednu 2024 a 2025.
Veritas vybral osm řádků, oddělil údaje o počtu a věku, změnil desetinnou čárku
na tečku, doplnil jednotky a napsal otázky. Při šíření zachovej zdroj a licenci.
