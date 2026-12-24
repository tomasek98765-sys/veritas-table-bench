# Two years, one row ID

The CSVs contain the resident population of ten states in the 2010 and 2020 US censuses. An answer can cite the expected two-letter code and still carry the count from the other year. The document field identifies the year. This suite checks whether a reader respects that boundary.

## Provenance

- U.S. Census Bureau, [2020 Census Apportionment Results](https://www.census.gov/data/tables/2020/dec/2020-apportionment-data.html), April 2021 release, [Table A, page 1](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment-2020-tableA.pdf).
- We transcribed the two **Resident Population** columns for the first ten states alphabetically, skipping the District of Columbia. We removed grouping commas, added two-letter IDs and used the unit "people". The test independently checks the counts by subtracting each overseas count from its corresponding apportionment total.
- Each year's CSV is a partial extract. Other states are deliberately outside the two documents. The task is closed book. “Unknown” means a selector is absent from the assigned extract.
- Veritas created the bilingual questions, changed selectors and references. The Census Bureau provided the underlying figures. No endorsement is implied. The original PDF is linked for inspection and is not included in the repository.

Each year has eight answer–conflict pairs and four unknown cases. The same 20 prompts appear in both years with the year changed. Report counts for 40 linked cases. They are unsuitable for estimating general performance on unstructured PDFs. Rebuild only the two JSONL files with the following command and compare them to the checked-in copies.

~~~sh
python tools/build_reference.py --out runs/rebuilt-reference
~~~
