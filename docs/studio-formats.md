# One table, six physical representations

Start with the [table exercise](studio-tables.md). The optional extras for this check are openpyxl
3.1.5, pdfplumber 0.11.9, reportlab 4.4.9, Pillow 13.0.0 and fonttools 4.61.1. The visual profile
also needs the local DejaVu Sans, Sans Bold and Sans Mono Bold TrueType faces in a standard
installation directory or `VERITAS_FONT_DIR`. OCR uses the local `tesseract` executable with
the `eng` language data. No document text goes to an external service. CSV, JSON and SQLite
need only the Python standard library.

```sh
python -m veritas.studio formats exercise/case.json --out formats
python -m veritas.studio formats exercise/case.json --kind csv --from-dir formats/reader/csv --out reread
python -m tools.studio.format_pilot
```

Repeat `--kind` to limit a generated run. Use exactly one kind for `--from-dir`, which expects
a directory containing only the corresponding table files. Use this with trusted local inputs
matching the profile. A directory can contain personal data. Only the files under `share/` are
designed for sharing. No files are sent or executed on behalf of the user.

## Check the input before scoring

The command renders each format and independently reads the resulting bytes. It compares all
mapped cells and their order. A blank is different from zero. Even the spelling of a decimal
must match. Equivalent inputs must match the initial case exactly, including any distractors.
Only matched generated sources for an answerable task enter `reader/`, next to one common
`question.json` that has no tables or solution. The grid-specific source files are the only
observations for that question. A reader must get one format at a time. Neither the answer key
nor the other formats should be accessible to it.

`audit/` is private. Each entry binds a byte hash, tool versions, stage, per-cell match flags and
locators. A cell such as `facts/P1/value` has the same logical name in every format. The file and
physical position identify the source. Mismatches carry both strings in the private record. The
share report shows counts and stages only. An imported file stays in `evidence/` even when it
matches. A blocked question returns 2. A completed check that withholds any format returns 3.

| Kind | Reader profile | Location |
| --- | --- | --- |
| CSV | UTF-8, comma, one line per record. Potential formula prefixes in text block export. | One-based line and column including the header |
| Excel | One visible worksheet, plain text cells, no formulas, hidden cells, macros or external relationships | Sheet and A1 address |
| PDF | Text in a fixed, flat table. Extract actual glyphs. | Page and box in points |
| JSON | `veritas-grid-v1`, ordered columns and text arrays | JSON Pointer |
| SQL | One SQLite table with fixed text columns, opened read-only. Only fixed queries are used. | Table, one-based row in rowid order and column |
| PNG | Visible table at 216 dpi. Segment cells, recognize pixel crops with Tesseract. | Page and box in pixels |

Boxes use left, top, right, bottom from the upper left. PDF and PNG split after 16 records per
sheet. Each sheet is a separate file. Unsupported glyphs, complex text direction, or cells too
wide for the visible profile stop export. These are controlled experiments with plain grids.
Arbitrary report layouts, formulas, scans and photographs are outside this profile.

`formats.check_response` accepts a bound table response and the source files. A read, OCR,
conversion, equivalence or task failure leaves `result` null. A difference from a known,
byte-matched rendering can be attributed to OCR when the OCR reader is used. A newly supplied
file with different cells may itself have changed. The audit withholds the grade without
assuming an OCR fault. A matched input permits the normal decision and citation checks.
File hashes establish integrity relative to a trusted record. They do not authenticate an author.

## A reproducible failure

The [first image](../examples/studio/ocr-first.png) preserves an early rendering of the fictional
Aloe price list. Under Tesseract 5.5.0 with English data the price 490 survived, but `P1` became
`Pl` (lowercase L). Nineteen of twenty cells matched. The test withheld the answer grade. This
is a reader error. It is not evidence about the quality of any language model.

A development check tried ten font and size combinations on 32 example IDs. The selected ID face,
DejaVu Sans Mono Bold at 16 points, recognized 30 of those 32 in that check. `A1` and `L01`
were still confused. The new rendering of this particular task matched all 20 cells. A linked
aggregate matched 26 cells. Across the two tasks all six representations matched on this system,
for 12 renderings and zero model calls. This is a small, deliberately calibrated integration check.
OCR builds, language data and fonts can change the result. The first attempt is preserved rather
than corrected by substituting expected IDs.

### Česky

Příkaz `formats` zkontroluje shodu údajů v šesti formátech. Hodnocení odpovědi se při rozdílu
pozastaví. V soukromé složce `audit` najdeš konkrétní buňku i její polohu v souboru. Do složky
`share` patří jen souhrn. Původní obrázek ukazuje, proč je kontrola potřeba. Číslo 490 přečetlo
OCR správně, ale ve zdrojovém ID zaměnilo číslici 1 za malé písmeno L. Vlastní PDF a obrázky
musí odpovídat popsané mřížce.
