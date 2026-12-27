# Meter-24 · Qwen3 follow-up on the guided importer

[Results](RESULTS.md) · [Výsledky](RESULTS.md#česky) · [Česky](#česky) · [Plan and pins](plan.json) · [Meter readings](readings.csv) · [Veritas 1.4.0](https://github.com/tomasek98765-sys/veritas-table-bench/tree/f16383d0dbdcc9247819792fb5164dfac9689fbf) · [Test workflow](../../.github/workflows/meters.yml)

**Follow-up registered before collecting Qwen3 replies.** Both readers in the [SmolLM2 comparison](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/RESULTS.md) had zero exact passes. To exercise the same importer with another family we chose the two Qwen3 models below after seeing those scores. This is the final planned pair for this release. All 24 requests, gold records, scoring rules, grammar and generation settings remain fixed. All four original results including zero scores must remain visible. Never pool the two separate runs or select a winning reader.

**Scope.** This test exercises the 1.4.0 custom CSV, prompt generator, save format, comparison, report and CI checks with real CPU readers. It uses new public material, separate from [Twin rows](../twins/STATUS.md) and Signal-48. No interrupted request from those studies is retried. The primary metric is exact passes out of 24 per reader. No score is claimed until both journals are complete.

## Test design

Four fictional meters have two identical pairs of readings, one pair at zero. Codes such as VX-14 and VX-41 are easy to swap. Select Asset, Section and Energy in order, use a decimal comma, set kWh as the fixed unit and exclude Internal. All markers in that column are fictional. Reject any projection that leaks them into the prompt or session.

Run every guided question, Czech first and then English, sorted within each language by public request ID. Each language contains four lookups, four conflicts and four missing selectors. The second language is a translation. There are 12 underlying selectors and 24 prompts, with a matching key digest for each language. These public prompts were already used with SmolLM2. They differ from Twin rows. This is a public software integration test. Prior training exposure is unknown and there is no hidden holdout.

1. A uses [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf), Q8_0 from Qwen.
2. B uses [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf), Q8_0 from Qwen.

The two models use the same prompts, ChatML roles and [JSON grammar](../constrained/reply.gbnf). The grammar constrains syntax and status vocabulary. It supplies no field values, IDs, answers or row choices. An incorrect question ID is an invalid reply even if the remaining fields look reasonable. No system message, demonstrations, tools, repair, selection or second attempt. Weights and adapters are pinned in the plan. llama-cpp-python 0.3.38 on CPU uses two threads, 4096 context tokens, batches of 256, temperature 0, seed 1701, no repetition penalty and at most 256 output tokens. Reload for each prompt.

Verify all prompts with both tokenizers and the grammar before the first attempt. Only the reader inputs and public runtime files are copied into each separate reader directory. This is a process safeguard, not a sandbox against malicious code. Capture A in full, then B, writing a start record before each call and preserving the text exactly as received. Never retry a pending or failed request. Incomplete journals are kept separately without scores. Grade only after both are complete. Pin the runtime identity and record the collection time in UTC.

Report exact passes, per-decision passes, invalid replies, correct decisions, correct decisions with all required evidence, unsupported numeric answers, and passes gained and lost from A to B. Count exact value **text** plus matching unit with a wrong or missing citation separately for valid lookups. The standard score uses the regular numeric comparison. These diagnostics overlap. The strict example gate expects every B answer exact, zero invalid, zero unsupported and zero lost passes. Verify its exit status whichever way that decision goes. Browser and Python verdicts must agree for each reply. A failed model threshold is independent of the test code passing.

This small paired test exercises two configurations of one family. The JSON grammar restricts the reply from the first token. No thinking-mode control is added to the single user prompt. Normal chat templates and unconstrained completions can behave differently. Do not rank general systems, attribute a causal effect to parameter count, extrapolate to GPT, or add this sample to earlier scores.

## Reproduce

From the repository root on this study branch, use Python 3.10+ and the standard library for the checks below. See the workflow for the complete CPU environment and the independent Chromium check.

~~~sh
python -BS -m unittest -v experiments.meters.test_check
python -BS -m experiments.meters.check issue runs-meter
~~~

For a new replication, use a fresh name and directory. Pin the exact files from the plan in independent locations and verify both weight hashes. Follow the workflow order with a new record of every attempt. Do not append to an existing run. This test never includes or distributes model weights.

## Česky

Oba modely [původního testu SmolLM2](https://github.com/tomasek98765-sys/veritas-table-bench/blob/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters/RESULTS.md#česky) získaly nulu. Proto jsme se rozhodli předem zaznamenat druhou a poslední dvojici této ukázky, Qwen3 0.6B a 1.7B. Otázky ani hodnoticí pravidla se nemění. Porovnání mají oddělené výsledky.

Ve čtyřech smyšlených záznamech mají vždy dva elektroměry stejnou spotřebu. Dvě nuly jsou platné hodnoty. Sloupec Internal se do otázek ani uložených testů nesmí přenést. Průvodce připraví 12 českých a 12 anglických zadání pro stejné dvojice kódu a názvu. Původních situací je dvanáct.

Oba malé modely ze stejné rodiny dostanou totožná zadání. Zůstane první odpověď včetně případné chyby. Gramatika omezuje formát, model vybírá odpověď, hodnotu i citované řádky. Přesná shoda se měří ze všech 24 zadání. Neúplný běh se nehodnotí. Jde o kontrolu konkrétního importu, porovnání a exportu ve Veritasu 1.4.0. Výsledek nelze zobecnit na jiné modely nebo na běžný chat.
