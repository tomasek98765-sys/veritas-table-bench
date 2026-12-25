"""Identify the public Czech pilot and credit the underlying data without revealing answers."""

PACKET = "025cb59dfc76f0caae141b4012ec802f8e56e170ff2f631e96e3293546abfdc4"
REFERENCES = "3141f007fbbe559a85c630428bc28776b3dbb20f02f5af533fc0369009ffb032"
INDEX = "373e6923c4d22e1ae6d3e7c55ac71f8ece7d0f46cb22bdd95aceda72d80e760e"

CREDIT = """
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
"""
