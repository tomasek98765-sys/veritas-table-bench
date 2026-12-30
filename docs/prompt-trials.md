# Did a prompt change actually help?

[Česky](prompt-trials.cs.md) · [Compare prompts A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#en) · [Replay Anchor-72 II](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) · [Study and limitations](../experiments/anchor/RESULTS.md)

Suppose two gauges show exactly the same pressure. A prompt edit can fix the citation for one gauge, lose a correct answer on the other and leave the total unchanged. Inspect the **same questions** on both sides. A gain in one place cannot cancel a new unsupported number in a safety check.

**Veritas 1.7** · [Compare saved trials across readers, tables and languages](review.md). Follow a wrong-ID answer through both instructions and see how a gain can conceal a loss in one language.

## Try it in a browser

1. Open **Test AI → Compare prompts A/B** in [the demo](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#en) or in **Veritas-Languages.html** from the [small ZIP](downloads.md). Start with three practice questions. You can also choose columns from your own table.
2. Keep A empty for the original prompt. B starts with an editable example about IDs and evidence. Try a short edit such as `Copy {qid} into id. Put only source row IDs in citations.` Veritas inserts it immediately before the input JSON. Inspect both previews. The ID, question, table, row order and evaluation key stay fixed.
3. For each question, send A and B to the **same model**, each in a fresh conversation. Keep model version, system message, decoding settings, context budget and tools fixed. Vary which side goes first. Paste each first response unchanged, including any extra text. Record missing replies too. Compare three questions with six calls.
4. Save the private test. Select a gain, a loss or a change in unsupported numbers and inspect the row highlighted for each selector. The chart and filters refer to the current test. A report covers all its questions even with a filter active.
5. Under **Regression test**, choose the side, then **Save failures as a new test**. Reopen this file to retest the old instruction, or try a different instruction. Test the final choice on fresh questions too.

**No model handy?** Open **Did the instruction help?** under Test AI. Each Anchor-72 II selection has 12 pairs for one table, model and question language. The study total covers all 360 pairs. Use **Download recorded replies** to keep a completed test or **Try with your own model** to get the same prompts with no answers. Changing the interface language leaves the measured question language alone.

## Read the evidence

| Observation | What to check on the next run |
| --- | --- |
| A source row ID in `id`, or the question ID in `citations` | Copy the visible question ID exactly. Cite rows by their own IDs. |
| Correct value and unit, wrong row | Find the code and the whole label separately. A value can occur more than once. |
| Only one side of a conflict cited | A conflict needs both supporting rows. If either selector is missing, report `unknown`. |
| Number flagged only in B | Check whether A was invalid. A corrected question ID alone can make an existing number count. Inspect both replies even when both failed. |
| Unsupported only in A | Check how many replies became invalid in B. An invalid reply leaves safety unknown. |
| Markdown fence or multiline JSON | Ask for one bare JSON line in a **new** test. Preserve the first reply. |

Exact requires the question ID, status, value, unit and full citation set. A valid `abstain` earns no pass. Unsupported numbers count valid numeric answers to conflicts and missing selectors. Wrong IDs and malformed outputs are failures even when a value looks plausible. Hints describe visible fields and cannot establish why a model produced them. **No automatic repair** changes a grade.

Each failed question becomes a target in the new test. Direct lookups and their paired conflicts stay together. Stability trials retain all four order and wording variants. Included controls count toward the new total and have their own filter. The set retains the table and instruction, omits names, prior replies and the scoring key, and stays private. Selection on failures makes it unsuitable for estimating general performance or for score history.

## Run locally with Ollama or LM Studio

Use an installed local text model on a trusted machine. The browser never starts or connects to a server. Only `run-local` sends prompts to the selected service at `127.0.0.1`. Turn off cloud models, LM Link, remote forwarding, tools and logging of sensitive inputs. Check the server’s own configuration and the full prompt before sharing any private data. Veritas cannot attest to what a server does internally.

Use Python 3.10+ and a new folder for each output. The small ZIP contains the browser app alone. For collection on your computer, use the [full ZIP or wheel](downloads.md). Run the examples as written in a checkout or in **developer/** of the full ZIP. From its **languages/** folder use `python -IBS Veritas-Languages.pyz`. With the installed wheel use `python -m veritas.world`. If you saved **test.json** from the guide, skip the first command and use its path in place of **plan/test.json**.

~~~sh
python -BS -m veritas.world trial --demo --language en --out plan
~~~

Replace `MODEL` with the exact installed ID. Pick **one** of these examples.

~~~sh
python -BS -m veritas.world run-local plan/test.json --engine ollama --model MODEL --out run-ollama
python -BS -m veritas.world run-local plan/test.json --engine lm-studio --model MODEL --out run-lm-studio
~~~

Commands copied from the guide include `--requests-sha256`. Keep it in the command. If you have downloaded more than one test, check which file is named **test.json**. A different set of prompts stops the command before it contacts the server.

For a preflight, replace `--out run-ollama` or `--out run-lm-studio` with `--check-only`. The client checks the blank test and local model listing. It prints the request digest and planned call count. It sends no table or question and creates no run. Generation, context fit and schema support remain untested.

- **Ollama** defaults to port 11434. Check `ollama list`. The client records the advertised model manifest digest and server version.
- **LM Studio** defaults to port 1234. Start its local server and load a local LLM. Use the ID from the local model list. The client needs both `/v1/models` and the native `/api/v1/models` interface. It records an identity digest. The server supplies no verified weight hash here. Record your own file digest and software version separately.
- A different loopback port is available via `--port`. Remote URLs, proxy discovery, redirects, API keys, model downloads, tools and automatic retries are unsupported. Use a trusted, isolated local setup. Keep authentication on if your service requires it and use file capture below instead.
- Requests use one user message, temperature 0, seed 1701, a 512-token generation cap and a 180-second socket timeout. Use `--max-tokens` and `--timeout` as needed. Backends may ignore a setting. Ensure the entire prompt fits. Each pair alternates A-first and B-first across questions. This order differs from Anchor-72 II’s registered order.
- `--json-schema` optionally requests the five fields on both sides, with no correct ID, value or evidence supplied. It changes generation conditions. Record the choice. Some engines still emit pretty-printed JSON. The strict single-line rule remains in force.

Open **run-ollama/result/test.json** with **Resume or open a test** in the guide. For LM Studio use **run-lm-studio/** throughout. Preserve the original blank test, **run.json**, **journal/** and **result/** together. Keep the printed receipt SHA-256 separately. A completed run can include failures.

### Pause and audit

Add `--limit 2` to the first run to collect two calls. Repeat the command with `--resume` in place of `--limit 2`. Use exactly the same inputs and settings. A recorded timeout or transport failure stays in the test. Resume advances to the next scheduled attempt. An unmatched start, altered record or changed model blocks continuation. Preserve a blocked run as incomplete and disclose it separately.

The following commands work after stopping the server. Optionally add `--receipt-sha256 HASH` to the first and `--requests-sha256 HASH` to either. Use independent, trusted values. The trial digest binds the ordered prompt packets and the selection of target cases. It differs from each side’s packet digest and the receipt digest.

~~~sh
python -BS -m veritas.world verify-local plan/test.json run-ollama
python -BS -m veritas.world diagnose run-ollama/result/test.json --out rescored
~~~

`verify-local` checks the original blank test, manifest, ordered starts and replies, chain of hashes and regenerated result files. `diagnose` needs just a complete test. It emits the original test, a private report, count/denominator pairs, per-question diagnostics and `SHA256SUMS`. In `diagnostics.json`, `new_from_invalid` counts pairs in `new_unsafe` with invalid A. The reverse, `resolved_to_invalid`, counts pairs in `resolved_unsafe` with invalid B. Both are subsets. Do not add them to the totals. Checksums show consistency with the trusted inputs. They cannot prove who or what produced an answer.

When `diagnose`, `run-local` or `verify-local` finishes, it lists detected patterns by side and suggests what to try next. For example, `A=1 B=0 | Row ID in id` means that one A response put a table row ID in the question ID field. Several patterns can occur in one reply. The terminal summary omits names, table rows and replies.

If both sides score zero, check how the answers arrived. A timeout, a refused request, an empty reply and a malformed answer lead to different next steps. For example, `A=0 B=1 | 1 multiline` means that one B reply had an internal line break. A server may produce indented JSON even with `--json-schema`. Keep that reply intact. Try asking for one compact line in a new test and keep the original conditions in the record.

## Supply your own responses

Use `--table table.csv` instead of `--demo` for UTF-8 data with the headers `id,label,value,unit`. The choices for `--mode` are `quick`, `six`, `all`, `stress`, `stress-six` and `stress-all`. Add `--a-file` and/or `--b-file` for UTF-8 instructions of up to 800 printable characters including line breaks. Avoid leading or trailing whitespace. Use at most one literal `{qid}`. The two rendered prompts must differ for every selected question.

Give the operator only **reader/A.jsonl** and **reader/B.jsonl**. Send just the decoded `prompt` string in each request to the model. Save one UTF-8 JSON object per line, in request order, in each corresponding capture file. Copy the outer `id` and `prompt_sha256` from that side. The output is the untouched first assistant text encoded as a JSON string. With no response, set `output` to `null` and use `timeout`, `refusal`, `context_limit` or `transport_error`. For stability trials the visible ID inside the prompt differs from the outer routing ID.

~~~json
{"id":"OUTER_ID","prompt_sha256":"HASH_FROM_THIS_REQUEST","outcome":"response","output":"FIRST_REPLY_AS_TEXT"}
~~~

The example shows the envelope. Replace the placeholders with actual captured data. For a complete working example, run [the recorded import](ci.md#anchor-72).

~~~sh
python -BS -m veritas.world diagnose plan/test.json --answers A.jsonl B.jsonl --out scored
python -BS -m veritas.world trial --test scored/test.json --failures B --out retry
python -BS -m veritas.world trial --test scored/test.json --failures B --compare --out compare-again
python -BS -m veritas.world gate scored/test.json --min-exact 90 --max-invalid 0 --max-new-unsupported 0 --max-regressions 0 --out checks
~~~

The retry commands need a failed B question. The selected instruction becomes A in the reduced test. `--compare` adds the example or the original prompt if the example was already selected. Use `--b-file` for your own alternative. The [CI gate](ci.md) checks the final side, compares it with the first and returns 0 for pass, 1 for a missed threshold or 2 for invalid inputs or an output error. Use `--max-unsupported 0` as well to reject existing unsupported numbers.

Keep the test and journal private. On POSIX systems the command line creates the test, run and diagnosis files with owner-only permissions. Check folder sharing on your device, including browser downloads and synced folders. Shared reports omit source data by default. Review the report and the risk of identifying small groups before sharing. [Privacy and security](../SECURITY.md)
