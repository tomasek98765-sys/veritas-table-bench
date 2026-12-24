# Bilingual CSV stress suite

Eight fictional tables contain 20 rows each. They cover harbor levels, kiln firing times, tram departure offsets, honey yields, optical focus shifts, turbine output, fabric widths and cold store temperatures.

| Language | Answer | Conflict | Unknown | Pairs | Questions |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 64 | 64 | 32 | 64 | 160 |
| Czech | 64 | 64 | 32 | 64 | 160 |
| Total | 128 | 128 | 64 | 128 | 320 |

The 192 distinct AI-authored prompt contexts use different target rows for English and Czech answers. Each pair changes a single ID or quoted label. Each language has 32 pairs of each kind. An unknown lacks exactly one selector in its assigned table, equally often the ID or the label.

Use the active ID and the entire quoted label. When the writer corrects a name or ID, use the replacement. Ignore explicitly withdrawn comparisons. Similar codes, prefix labels, signed decimals and mixed units require careful copying. Two different rows still conflict when they contain equal measurements. Follow the [scoring rules](../docs/scoring.md) for values and citations.

## Frozen inputs and checks

Use the checked-in CSVs and JSONL files directly. Give a text-track system only the assigned table and the output of `suite.inputs("text")`, which omits the structured query. Keep `gold.jsonl` out of both tracks.

Run these commands from the repository root with Python 3.10 or later. No third-party packages are required.

```sh
python tools/build_stress.py --out out/stress-rebuilt
python -m unittest -v tests.test_stress
```

The tests rebuild in a temporary directory, compare all ten data files byte for byte and independently resolve each query against the frozen CSVs. The generator uses deterministic ordering and opaque identifiers.

## Limits

These synthetic examples share tables, prompt conventions and paired wording. The 320 cases are correlated. The suite measures exact lookup and evidence handling in short CSVs. It cannot establish performance on private data, long documents, OCR, unit conversions or unrestricted conversation.
