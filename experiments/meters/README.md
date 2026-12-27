# Meter-24 · Guided importer integration test

[Results](RESULTS.md) · [Výsledky](RESULTS.md#česky) · [Česky](#česky) · [Plan and pins](plan.json) · [Meter readings](readings.csv) · [Veritas 1.4.0](https://github.com/tomasek98765-sys/veritas-table-bench/tree/f16383d0dbdcc9247819792fb5164dfac9689fbf) · [Test workflow](../../.github/workflows/meters.yml)

**Registration before collection.** This test exercises the 1.4.0 custom CSV, prompt generator, save format, comparison, report and CI checks with real CPU readers. It uses new public material, separate from [Twin rows](../twins/STATUS.md) and Signal-48. No interrupted request from those studies is retried. The primary metric is exact passes out of 24 per reader. No score is claimed until both journals are complete.

## Test design

Four fictional meters have two identical pairs of readings, one pair at zero. Codes such as VX-14 and VX-41 are easy to swap. Select Asset, Section and Energy in order, use a decimal comma, set kWh as the fixed unit and exclude Internal. All markers in that column are fictional. Reject any projection that leaks them into the prompt or session.

Run every guided question, Czech first and then English, sorted within each language by public request ID. Each language contains four lookups, four conflicts and four missing selectors. The second language is a translation. There are 12 underlying selectors and 24 prompts, with a matching key digest for each language. The table and wording are new to this release test. This is a public software integration test. Prior training exposure is unknown and there is no hidden holdout.

1. A uses [SmolLM2 135M Instruct](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/blob/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q8_0.gguf), Q8_0 conversion by bartowski.
2. B uses [SmolLM2 360M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/blob/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f/smollm2-360m-instruct-q8_0.gguf), Q8_0 from HuggingFaceTB.

The two models use the same prompts, ChatML roles and [JSON grammar](../constrained/reply.gbnf). The grammar constrains syntax and status vocabulary. It supplies no field values, IDs, answers or row choices. An incorrect question ID is an invalid reply even if the remaining fields look reasonable. No system message, demonstrations, tools, repair, selection or second attempt. Weights and adapters are pinned in the plan. llama-cpp-python 0.3.38 on CPU uses two threads, 4096 context tokens, batches of 256, temperature 0, seed 1701, no repetition penalty and at most 256 output tokens. Reload for each prompt.

Verify all prompts with both tokenizers and the grammar before the first attempt. Only the reader inputs and public runtime files are copied into each separate reader directory. This is a process safeguard, not a sandbox against malicious code. Capture A in full, then B, writing a start record before each call and preserving the text exactly as received. Never retry a pending or failed request. Incomplete journals are kept separately without scores. Grade only after both are complete. Pin the runtime identity and record the collection time in UTC.

Report exact passes, per-decision passes, invalid replies, correct decisions, correct decisions with all required evidence, unsupported numeric answers, and passes gained and lost from A to B. Count exact value **text** plus matching unit with a wrong or missing citation separately for valid lookups. The standard score uses the regular numeric comparison. These diagnostics overlap. The strict example gate expects every B answer exact, zero invalid, zero unsupported and zero lost passes. Verify its exit status whichever way that decision goes. Browser and Python verdicts must agree for each reply. A failed model threshold is independent of the test code passing.

This small paired test exercises two configurations of one family. Language support, model size and the source of the GGUFs differ. Do not rank general systems, attribute a causal effect to parameter count, extrapolate to GPT, or add this sample to earlier scores.

## Reproduce

From the repository root on this study branch, use Python 3.10+ and the standard library for the checks below. See the workflow for the complete CPU environment and the independent Chromium check.

~~~sh
python -BS -m unittest -v experiments.meters.test_check
python -BS -m experiments.meters.check issue runs-meter
~~~

For a new replication, use a fresh name and directory. Pin the exact files from the plan in independent locations and verify both weight hashes. Follow the workflow order with a new record of every attempt. Do not append to an existing run. This test never includes or distributes model weights.

## Česky

Ve čtyřech smyšlených záznamech mají vždy dva elektroměry stejnou spotřebu. Dvě nuly jsou platné hodnoty. Sloupec Internal se do otázek ani uložených testů nesmí přenést. Průvodce připraví 12 českých a 12 anglických zadání pro stejné dvojice kódu a názvu. Původních situací je dvanáct.

Oba malé modely ze stejné rodiny dostanou totožná zadání. Zůstane první odpověď včetně případné chyby. Gramatika omezuje formát, model vybírá odpověď, hodnotu i citované řádky. Přesná shoda se měří ze všech 24 zadání. Neúplný běh se nehodnotí. Jde o kontrolu konkrétního importu, porovnání a exportu ve Veritasu 1.4.0. Výsledek nelze zobecnit na jiné modely nebo na běžný chat.
