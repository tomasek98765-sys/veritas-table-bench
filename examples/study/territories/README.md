# Territories-80 · source and reuse

A small bilingual pilot on Czech public statistics. The numbers and territorial names are real. Veritas selected the rows, transformed the tables, wrote the requests and assigned expected answers. The Czech Statistical Office did not author or endorse the benchmark.

## Data credit

**Source** · Czech Statistical Office (Český statistický úřad, ČSÚ), *Population of Municipalities*, 1 January 2024 and 1 January 2025, first table, “Population of cohesion regions, regions and districts of the Czech Republic”, PDF page 1 in each edition. Accessed 25 December 2026.

| Reference date | Product and release | Table used |
| --- | --- | --- |
| 1 January 2024 | [130072-24, 17 May 2024](https://csu.gov.cz/produkty/pocet-obyvatel-v-obcich-9vln2prayv) | [1300722401, version 1.0, page 1](https://csu.gov.cz/docs/107508/5a525c55-b2fb-c915-3305-ec5a23a32e90/1300722401.pdf?version=1.0#page=1) |
| 1 January 2025 | [130072-25, 16 May 2025, corrected 6 June 2025](https://csu.gov.cz/produkty/pocet-obyvatel-v-obcich-rlm0s92pwn) | [1300722501, version 1.1, page 1](https://csu.gov.cz/docs/107508/7697943c-dedb-c8a1-4446-2864def14a14/1300722501.pdf?version=1.1#page=1) |

Both product pages point to the [ČSÚ terms for reuse](https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu). The source data are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the credit, links, license and description of changes with copies or derivatives. This is an adapted extract. It must not be presented as an unmodified official statistical release. The project's MIT license covers its original code and questions. The source PDFs and spreadsheets are not bundled.

**Česky** · Zdroj dat je Český statistický úřad, publikace *Počet obyvatel v obcích*, první tabulka, strana 1, stav k 1. lednu 2024 a 2025. Jde o upravený výběr ze statistik ČSÚ pod licencí [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Zachovej uvedení zdroje, odkazy, popis úprav a [podmínky užití dat ČSÚ](https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu). Výběr řádků, přepis, převod sloupců, otázky a kontrolu odpovědí připravil projekt Veritas. Pilot není oficiálním výstupem ČSÚ.

## Cell map and transformations

Read [cells.csv](cells.csv) with this map. The reference date picks the publication above. The `level` section and `id` select a row on page 1. Read across to the column below. These rows have no additional cell-specific footnote. The correction on the 2025 product page concerns the swapped numbers and ages of **CZ0323 Plzeň-město** and **CZ0324 Plzeň-jih**. We use the corrected table and make no claim about the contents of a superseded file.

| CSV | Published heading or location | Use |
| --- | --- | --- |
| year | Date in the table title | 1 January of that year |
| level | Regiony soudržnosti, Kraje or Okresy → Plzeňský kraj | NUTS2, NUTS3 or district, respectively |
| id, label | Kód území and the adjacent geographic name | Literal Czech code and name in both languages |
| people | Počet obyvatel → celkem | Persons, integer |
| men, women | Počet obyvatel → muži, ženy | Persons, independent sum check only |
| years | Průměrný věk → celkem | Years, one decimal place, decimal comma changed to a point |

We inspected both PDF pages visually, compared all 16 selected rows to their text layers and checked the population components. Do not add rows across levels. CZ01 and CZ010 represent Prague at different levels, as do CZ02 and CZ020 for Central Bohemia. Their totals and average ages coincide. A correct number cannot identify the requested source row on its own. CZ0322 Klatovy exists in each full table but was deliberately omitted from this extract. Missing here means unavailable in the assigned eight rows.

The [pilot plan](../../../docs/territories-plan.md) specifies the comparisons. The two public editions and the questions are available for inspection. This is a diagnostic using selected cells, not a representative demographic sample or a blind third-party test.
