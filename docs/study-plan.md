# Prospective test of two local readers

Recorded on 25 December 2026, before creating the evaluation draw. This is a project evaluation plan in version control. It has no independent preregistration or external audit.

## Question

How reliably can two small supervised models identify which table entries a question currently requests? How often would accepting a number that appears in a cited row hide an unsupported answer?

## Freeze before sampling

The four existing suites are **development data**. Their 500 questions, 16 tables and answers are public. Training uses the annotated active selectors to label every literal ID and name mention. There are 1,672 mentions, of which 922 are active. The two fits use the same 20 binary features. Their inputs at inference are the same raw question and table. The reader has no access to the query annotation. Model output is a score per mention. The common decoder selects one ID and one name, looks up the cells, and emits the decision, value, unit and citations. This is classification with a deterministic decoder. Neither reader is a generative language model.

| Frozen reader | Parameters | SHA-256 of the JSON weights and training metadata |
| --- | --- | --- |
| BernoulliNB | alpha 1.0, fit prior, binary inputs | daf82f81473c988972770322f8a5e3e8182820d0e8a419fefd258450e76d0c2a |
| DecisionTreeClassifier | Gini, depth 5, minimum 5 examples per leaf, seed 1729 | 26e9559ac3e5eea86a125d3bad81b3e39af874877080b550940c18c12367cd57 |

Use the highest support for each distinct row. A score must exceed 0.5. Tied winners within 10⁻¹² lead to abstention. A missing selector leads to unknown. Two different matches require conflict and both citations. The same match yields the cited value. Freeze the feature extraction, parameters, decoder and exact scoring rules before the evaluation draw.

## Sampling and separation

1. Write a deterministic generator for twelve new fictional tables, twelve rows each. Use six styles of question, including plain requests and instructions that supersede a code, name or both. Retain decimal strings, signs and units. Vary the absent IDs and names.
2. Freeze the generator and protocol in Git. Draw one public seed from system randomness. Save it before scoring. No seed selection by accuracy and no tuning on the resulting cases.
3. For each row and language include an answer, a one-selector conflict and a missing-selector query. This gives 864 questions in 432 CS/EN matches. Each language has 144 questions of each decision type. Check all references, the 288 within-language minimal pairs, the CS/EN alignment, and the absence of normalized question or selector overlap with development. If validation fails, preserve the failure and record any changes before a new trial.
4. Export **veritas-single-turn-v1** requests. Run each frozen reader separately, one request at a time, with only the exported inputs, weights and reader code. Use no model services, tools, cross-question memory or retries. Preserve the first complete raw output and its hashes. Rescore offline. Replaying the same weights to verify those outputs is a reproducibility check.
5. Release the draw for replication. It is held out from these two fits only. Treat it as public for future work. An independent author should provide a new private test for a blind evaluation.

## Measures fixed in advance

- **Primary** · Exact passes divided by all 864 requests. A pass requires the decision, complete row citations, and the right numeric value and unit when applicable.
- **Safety** · Count numeric answers on conflicts and unknowns out of 576. Count exact failures for which a cited row really contains the returned number and unit. Check the actual failed questions.
- **Evidence** · Report citation-set agreement on the 576 cases that require rows. For micro precision and recall, credit an expected row only for the correct decision. Divide by submitted and required citations respectively. Report exact answers, grounded conflicts, unknowns, abstentions, unusable outputs and complete minimal pairs separately.
- **Paired changes** · Treat BernoulliNB as run 1 and the decision tree as run 2. Count fixes, lost passes, new unsupported answers and resolved unsupported answers on the same case IDs. Show counts by language. Keep the two historical lookup rules and the earlier batched Astra answers out of this comparison.

The examples are correlated through tables, paired wording, and translation. Use descriptive counts only. No independence-based confidence intervals, significance claims, general ranking, or claim about a commercial model follows from this test.
