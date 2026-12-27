# Relay-48 · Does the answer survive a change of wording or row order?

[Česky](#česky) · [Plan](plan.json) · [Four fictional relays](relays.csv) · [Requests](requests.jsonl) · [Reference](reference.jsonl)

R-17 and R-71 both read 4.60 kW. Can a reader cite the right one when the name comes first? Does a change of row order affect the decision when the two selectors disagree?

**[Results and replay](RESULTS.md) · [Výsledky a přepočet](RESULTS.cs.md)** · [Five recorded models](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#en) · [Pět modelů česky](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=cs#cs)

All five readers completed the registered run. The [original plan](https://github.com/tomasek98765-sys/veritas-table-bench/tree/d31d05251552544da7b3222f10ba293cf9572eab/experiments/relay) and the procedure below describe the design before collection. Each of the 480 outputs is retained.

## Registration

Freeze these files on GitHub and verify the plan digest there before the first completion. This public probe is separate from [Twin rows](../twins/STATUS.md) and Meter-24. No interrupted attempt is repeated here. The data are synthetic, deliberately small and public, with no claim of a hidden holdout.

For each of 12 selectors, present four prompts per language. The two languages cover the same selectors. Four selectors are lookups, four combine different rows and four have a missing ID or name. The correct decision, signed value, unit, required citations and visible question ID are fixed within a group of four.

| Variant | Row order | Wording |
| --- | --- | --- |
| 0 | Listed | ID first |
| 1 | Reversed | ID first |
| 2 | Listed | Name first |
| 3 | Reversed | Name first |

Only the inner question ID is visible to the model. The outer ID routes the envelope. It is derived from the exact prompt and cannot be substituted for the inner ID. A wording change tests the entire rephrasing, including the selector order. The order change is a full reversal. The 96 observations represent 12 underlying selectors in two languages, with repeated measures. They are dependent.

## Before scoring

Use the five pinned local GGUFs in the order below. File digests, code, runtime, grammar, hardware mode and decoding settings are recorded in [plan.json](plan.json). All files use Q8_0. No weight file is distributed.

| Reader | Configuration |
| --- | --- |
| A | [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q8_0.gguf) |
| B | [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q8_0.gguf) |
| C | [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf) |
| D | [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) |
| E | [SmolLM2 360M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/blob/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f/smollm2-360m-instruct-q8_0.gguf) |

Preflight all five before collecting any replies. Give each reader only the issued folder, the assigned model and an independently checked plan digest. Use the same single user message, CPU runtime, ChatML framing and JSON grammar on a new model context for every request. No system turn or access to the key. Run the first prompt once for each reader, then complete each in turn. Use the listed Czech prompts followed by English in the registered order. Every prompt begins with a durable journal entry. If a completion is uncertain, leave it pending. No guessing, repair, selection or retries. Report only completed readers and identify any incomplete one.

## Measures

1. Count exact passes per configuration out of 48 for each language and 96 together. Apply Veritas' original strict decision, value, unit and citation checks. Include invalid responses and wrong echoed IDs as failures.
2. Count selectors with all four correct, mixed results or none correct. For order compare 0 with 1 and 2 with 3. For wording compare 0 with 2 and 1 with 3. Each axis has 24 matched pairs per language. Include all pairs in pass changes, including failures from invalid records. Also report changed parsed answers on the subset where both records are valid, ignoring citation order and numerical formatting.
3. Count valid records returning numbers on conflicts or missing selectors out of 32 per language. Show malformed or missing records separately. Count correct decisions with exactly the required citations out of 32 citation-bearing questions. A lower unsupported count may reflect more invalid replies.
4. Describe each configuration. Compare A–B and C–D within their respective families. E is an additional configuration. Report no global ranking, language proficiency or general performance claim. The output grammar and these CPU settings differ from many chat products.

## Rebuild the isolated inputs

~~~sh
python -BS -m unittest -v experiments.relay.test_plan
python -BS -m experiments.relay.register --out runs/relay
~~~

Compare the printed plan digest with the original registration. To replicate under a distinct new study identity, inside each issued folder use a matching installation of llama-cpp-python 0.3.38 and the corresponding verified local model. Run `python -IB collect.py A --plan DIGEST --weights FILE --inspect` with that reader's letter. After all inspections, use `--first` and then `--resume` in the sequence above. Keep the four-variant groups intact. Even exact versions can produce different text on another machine. Checksums bind recorded files and do not authenticate an operator.

## Česky

Dva ze čtyř smyšlených měřicích bodů ukazují 4,60 kW. Správný řádek musí určit zároveň identifikátor i celý název. Každé z 12 zadání má čtyři varianty v češtině a čtyři v angličtině. Varianty mění pořadí řádků, znění otázky nebo obojí. Viditelné ID otázky i očekávaná odpověď zůstávají v každé čtveřici stejné.

Pět konfigurací dostane stejných 96 zadání. Započítáme první odpovědi včetně neplatných. Pro každou změnu zvlášť porovnáme správnost všech dvojic a obsah odpovědí u dvojic se dvěma platnými záznamy. Chybná odpověď může zůstat stejná ve všech variantách. Proto uvádíme i počet čtveřic se čtyřmi úspěchy. Opakovaná pozorování sdílejí 12 základních situací. Zkouška s omezeným formátem výstupu neposkytuje obecný žebříček.
