# Cross-check of ČSÚ figures · Kontrola údajů ČSÚ

[Beroun-576](README.md) · [Česky](README.cs.md) · [Source and licence / Zdroj a licence](CREDIT.txt) · [Names-240](../names/README.md)

## Published figures

On 25 December 2026 a second AI assistant checked the original Czech Statistical Office PDFs visually. In Table 3, PDF page 3 of [2024](https://csu.gov.cz/docs/107508/3e00574b-cd53-1cad-359c-b74df951754d/1300722403.pdf?version=1.0#page=3) and [2025](https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0#page=3), it reported 54 matching municipalities in district CZ0202 and 108 correct sums across the two editions. It independently confirmed the Chrustenice values and the two different codes for Olešná. The latter also requires [page 20 in 2025](https://csu.gov.cz/docs/107508/14c8ceab-3376-874e-eb28-22b7c5889655/1300722503.pdf?version=1.0#page=20).

| Municipality / obec | District / okres | ID | 1 Jan / 1. 1. | Total / celkem | Men / muži | Women / ženy |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Chrustenice | CZ0202 | 533670 | 2024 | 1093 | 546 | 547 |
| Chrustenice | CZ0202 | 533670 | 2025 | 1083 | 536 | 547 |
| Olešná | CZ0202 | 531626 | 2024 | 466 | 242 | 224 |
| Olešná | CZ0202 | 531626 | 2025 | 466 | 242 | 224 |
| Olešná | CZ020C | 542199 | 2025 | 631 | 339 | 292 |

We checked these figures against the [Beroun transcription](population.csv) and [Names transcription](../names/municipalities.csv). The local tests recalculate all 108 sums and compare the two reused records from 2025, Olešná and Osek. Equal sums alone cannot detect swapped columns. The second review covered published numbers only. It involved no human adjudication, inspection of internal cell aliases or review of model outputs. No scores or reference answers changed.

## Co ověření pokrývá

Druhý AI asistent 25. prosince 2026 vizuálně zkontroloval originální tabulky ČSÚ. Na třetí straně tabulky 3 v obou letech našel 54 odpovídajících obcí okresu Beroun a potvrdil všech 108 součtů. Potvrdil také údaje o Chrustenicích a rozdíl mezi dvěma obcemi Olešná. Obec s kódem 542199 je v tabulce za rok 2025 na straně 20. Odkazy na originály jsou výše.

Uvedené údaje souhlasí s přepisy v projektu. Test ověří všech 108 součtů a porovná dva řádky z roku 2025, které se vyskytují v obou přepisech. Samotný součet záměnu sloupců neodhalí. Druhá kontrola se týkala zveřejněných čísel. Nezahrnovala posouzení člověkem, kontrolu interního označení buněk ani hodnocení odpovědí modelů. Klíče odpovědí i skóre se zachovaly.

~~~sh
python -BS -m unittest experiments.names.test_names.NamesStudy.test_reused_source_rows_and_district_collision
~~~

Adapted from ČSÚ, Population of Municipalities, Table 3, products 130072-24 and 130072-25. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The selection and annotations are ours.
