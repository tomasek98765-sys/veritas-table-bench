# Anchor-72 · Can an explicit reminder improve row citations?

[Česky](#česky) · [Plan](plan.json) · [Added text](notes.json) · [Public inputs](requests.jsonl) · [Evaluation key](reference.jsonl)

## Before the first generation

Publish this plan, its inputs, key, operator hashes and scoring rules on a separate Git revision. Check the published plan digest against the issued copies before generating any answer. Use the same five Q8_0 configurations as [Relay-48](../relay/README.md). Relay informed the intervention. Its results are excluded from this test.

In the older study, 78 of 116 responses classified as wrong_id had an exact table row ID in the question ID field. This exploratory observation motivated a new test. A match is a visible symptom. It cannot establish the model's internal reasoning.

## Design

1. Use the 1.5.0 language engine from commit `11f6bba078268887123e27350675ab3a0c270e0f` in text mode, with all selectors. The three new fictional tables cover [similar names](ferries.csv), [mixed units](silos.csv) and [signed readings](probes.csv). Registration checks exact normalized pairs of source ID and label against Relay and the four built-in suites and against each other. The templates and absent-code convention are shared. This is a new public test, with no claim of hidden data or absence from training.
2. Each table has four lookups, four conflicts and four missing selectors. Each of the 36 selectors appears in Czech and English, giving 72 paired questions. A is the ordinary long-ID request. B inserts one language-matched reminder immediately before the input JSON and replaces `{qid}` with the already visible question ID. The row data, order, question, visible ID, key and scoring logic stay fixed within each pair. The reminder bundles copying the question ID, using row IDs for evidence and checking both selectors. Its length also differs. This experiment measures the whole change.
3. Sort the 144 requests by the SHA-256 of compact UTF-8 JSON `["Anchor-72/order/v1",routing_id]`. Give each configuration the same sequence. Outer IDs identify individual attempts. Only the exact decoded prompt reaches the model. The isolated operator folder contains no scoring key, prior responses or evaluator.
4. Check the file hashes, runtime, grammar and context fit before inference. Use one fresh ChatML context and one user message per attempt on CPU, two threads, 4096 context tokens, greedy decoding, seed 1701, maximum 256 generated tokens and the same JSON grammar as Relay. The grammar constrains shape but permits incorrect IDs, decisions, values, units and citations. Save each first response without changes. Weights stay outside the repository.
5. Preflight every configuration, then take one response per configuration in A–E model order, followed by the remaining requests per model. Never replace a failed or truncated response. Stop a configuration with an unmatched start record. Resume only a clean prefix. If anything remains incomplete, report available coverage and withhold the complete-study conclusion. Retain the evidence of interruptions.

## Evaluation

Use the strict 1.5.0 parser and scorer, including wrong IDs, empty answers and malformed responses as failures. A pass requires the correct question ID, status, numeric value and unit where applicable, and exactly the required citations. Score blind to which condition won. Keep per-question verdicts and the raw journals.

**Primary outcome.** Count gains (fail → pass) and losses (pass → fail). Report B exact minus A exact over 360 matched model–language–selector pairs, with both-pass and both-fail counts. Show both arms and the differences for every model, language, table and target status. Each observation has equal weight.

**Safety check.** Count new and resolved numeric answers on conflict or missing data, including transitions between two different failures. Recommend B as a general default only if exact passes increase in aggregate, no configuration loses net passes, there are no new unsupported numbers, and total invalid responses do not increase. Otherwise keep B an optional experiment. Invalid replies cannot establish safety.

**Secondary outcomes.** Report invalid and wrong-ID responses, valid abstentions, correct number and unit with incorrect citations, and selectors passed in both languages per configuration. Within schema-valid outputs including wrong IDs, count exact source IDs copied into a wrong id field and exact visible question IDs appearing in citations. These flags can overlap. Never repair a reply for scoring. Show both totals and denominators. No significance claim, general model ranking, or causal attribution to a single phrase. The same small set of tables, questions and related model families is reused throughout.

## Česky

Plán i kontrolní součty zveřejníme před první odpovědí. Test navazuje na chyby identifikátorů v Relay-48. Používá tři nové smyšlené tabulky, stejné šablony a pět místních konfigurací. Každý z 36 dotazů má českou a anglickou verzi. V každém páru zůstává stejná tabulka, otázka i klíč. Varianta B přidává konkrétní ID otázky a připomínku pravidel pro řádky, rozpory a chybějící údaje. Měříme celý doplněk včetně jeho délky.

Všech 720 prvních odpovědí uchováme bez oprav. Hlavní výsledek je počet nových úspěchů po odečtení ztracených úspěchů na 360 dvojicích. Neplatné odpovědi se počítají jako chyby. Zvlášť změříme nová nepodložená čísla, i když původní odpověď byla také špatně. Při přerušení uprostřed pokusu ho neopakujeme. Bez úplných dat nevyvodíme závěr za celou studii.

Doplněk doporučíme jako výchozí pouze při vyšším počtu úspěchů celkem, bez čisté ztráty u kteréhokoli modelu, bez jediného nového nepodloženého čísla a bez nárůstu celkového počtu neplatných odpovědí. Jde o malý veřejný test s příbuznými případy. Z výsledku nelze určit obecné pořadí modelů.
