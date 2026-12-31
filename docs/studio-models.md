# Measure and replay a local reader

Begin with a fictional table or an in-memory invoice. Verify the [two development
captures](../experiments/studio_preview/README.md) with no model, or use a server you control.
The browser is offline. Network requests happen only through a transport selected in Python or
the `measure` command. These examples do not download weights or start a server.

## Local HTTP

Create `exercise/case.json` from the [table tutorial](studio-tables.md). Check the data first.
Replace the model and version placeholders below with the exact installed values. Ollama must
accept `/api/chat` on loopback port 11434. LM Studio must accept `/v1/chat/completions` on
loopback port 1234. Use `--port` only for an alternate port of a trusted local server. Confirm
that your server uses local weights and has no forwarding, remote fallback or paid model route.

```sh
python -m veritas.studio measure exercise/case.json --engine ollama --model MODEL --runtime VERSION --repeats 3 --out ollama-run
python -m veritas.studio measure exercise/case.json --engine lm-studio --model MODEL --runtime VERSION --repeats 3 --out studio-run
python -m veritas.studio verify-run ollama-run --out replay
```

Record `--revision` when available. Model name and server runtime are operator declarations.
Each returned model name is recorded separately. If the HTTP reply omits it or identifies a different
model, the trial has a gap. The Python callback protocol also requires a matching model name
before it accepts an answer or executes a tool operation. Earlier observed violations remain failures.
Use the exact name reported by the server, including any tag. Studio uses
a text protocol. If the reply also requests a native tool call, even alongside a valid answer and a
normal stop marker, Studio stops that trial without executing the operation. Visible reply text is
retained when possible. Native arguments and server error bodies stay out of the journal. Gaps cannot
erase an earlier observed violation. Requested sampling settings are recorded. HTTP servers can ignore
them. The two HTTP adapters were checked against controlled loopback fixtures, independently
of the native CPU experiment. If a server does not implement a setting, correct the configuration
and start a new measurement. The runner never silently drops parameters or follows redirects.

## Pinned ChatML GGUF

Install the optional local CPU runtime separately. Supply an existing trusted GGUF path and its
known SHA-256. The current native adapter expects a model with ChatML delimiters and the
llama-cpp-python API. It verifies the full file digest and round-trips the message tokens before
requesting output. No GGUF path, environment variable or authentication header enters the model
input. Use a new output directory for each measurement.

```sh
python -m veritas.studio measure exercise/case.json --engine llama-cpp --weights LOCAL_FILE.gguf --sha256 KNOWN_DIGEST --max-tokens 120 --max-turns 4 --json-mode --out cpu-run
```

The native preset uses CPU only, three threads and 4,096 context tokens by default. Change these
with `--threads` and `--context`. A request over the context budget is recorded as incomplete.
The generic JSON-object grammar is optional. It limits syntax and never supplies correct row IDs.
Compare runs with and without this constraint separately.

## Boundaries and evidence

- The default is one attempt. Repeating starts each trial with a new table or ledger and
  increments the seed by one. The first attempt is preserved even if a later one succeeds.
  Every agent turn uses the attempt's seed. Specify `--seed`, `--temperature`, `--max-tokens`
  and `--max-turns` in advance. Optional `--instruction-file` appends an instruction.
- A table reader gets the projected case without its solution. The invoice agent initially gets
  only the query and an opaque request ID. It may ask, search, write a fictional status or finish.
  The runner interprets a closed JSON protocol and only invokes the in-memory simulator.
  `--fail-tool 2` makes the second search or write fail. `--clarification ID` supplies that
  existing matching ID when the agent asks. Never compare dissimilar controls as equivalent.
- `measure` writes `case.json`, `plan.json`, one folder per attempt and a redacted `share/`.
  Requests are journaled before dispatch. Visible replies are saved before the next request.
  Interrupted attempts are preserved. A request without a reply has uncertain execution.
  Do not auto-retry it. A new measurement needs its own directory. Verify the complete journal
  with `verify-run` or inspect one complete record with `verify-session CASE SESSION`.
- Malformed submitted answers, refusals, token truncation and exhausted turn budgets fail.
  An unavailable transport produces an incomplete assessment unless an earlier violation was
  already proven. A missing tool receipt is distinct from an observed rejected attempt. Export
  the full session to preserve protocol failures, alongside the underlying simulator trace.
  The visible content is limited to 64 KiB per turn. Service error bodies and hidden reasoning
  fields are never collected.
- Run directories can contain sensitive table cells, agent outputs, instructions and receipts.
  Make a copy of `share/` to share the aggregate. Keep the rest private. Replay verifies
  consistency. It cannot certify who supplied an external record or whether an API was honest.

## Optional custom service

`--engine custom` uses the same text-only Chat Completions protocol with an explicit HTTPS
endpoint, a separate matching hostname via `--send-to` and optional `--key-env` naming a
credential variable. Only use this with the data owner's permission and after reviewing cost
and retention. Entering a hostname authorizes sending the prompts and simulated tool results
to that service, potentially incurring charges on every turn and repetition. No API is configured
by default. The project examples and tests make no calls to hosted models.

## Česky

U serveru vždy zadej přesný název modelu včetně značky verze. Když ho server nevrátí, uvede jiný
název nebo spolu s textem požádá o další nástroj mimo textový protokol, pokus se zastaví. Krok se
neprovede a výsledek nemůže projít kontrolou. Předchozí doložená chyba zůstane ve výsledku.

Nejdřív si vyzkoušej `verify-session` na uloženém příkladu. Ke kontrole nepotřebuješ účet ani
model. `measure` spouští nový pokus. Vyžaduje místní server nebo soubor modelu se známým
kontrolním součtem. Ověř si, že místní server neodesílá data dál. Soukromá složka obsahuje
vstupy a původní odpovědi. Ke sdílení slouží pouze `share/`. Chybná odpověď zůstane zaznamenaná,
i když další pokus uspěje. U placených služeb vždy nejdřív ověř cenu a oprávnění k přenosu dat.
