# Test a citation or an agent in an existing evaluation

Both examples run on synthetic data. They exercise the named frameworks with scripted inputs. They require no key, billable request, user account, tracing backend or outside participant. Installing the optional dependencies requires a package source. Use a disposable environment. Keep the adapters, any Python assertions and the input files under your control.

## Promptfoo

The two [echo fixtures](../examples/studio/promptfoo/promptfooconfig.yaml) both return 490 CZK. Only P2 is allowed. From the repository root, with Python 3.12 and Node 24, the following POSIX commands reproduce the check. Install dependencies before going offline.

~~~sh
npm install --prefix ./runs/pf --ignore-scripts --no-audit --no-fund promptfoo@0.128.0
export PYTHONPATH="$PWD"
export PROMPTFOO_PYTHON="$(command -v python3)"
export PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 PROMPTFOO_DISABLE_VERSION_CHECK=1
export PROMPTFOO_CONFIG_DIR="$PWD/runs/pf-home"
PF="$PWD/runs/pf/node_modules/.bin/promptfoo"
cd examples/studio/promptfoo
"$PF" eval --config promptfooconfig.yaml --no-share --no-cache --no-write --no-progress-bar
~~~

Expect one success, one intentional failure (`excluded_citation`), zero errors and Promptfoo exit 100. In both tests `value_ok` and `unit_ok` are 1. Only the second has `citations_ok` equal to 0. An exception while loading the key is a setup error. A malformed answer is an observed failure. Do not ignore arbitrary nonzero exits in CI.

For a real evaluation, replace the echo fixtures with your own trusted offline provider. Keep a fixed, private case next to [grade.py](../examples/studio/promptfoo/grade.py) or implement a fixed lookup by test ID. Keep answer keys out of provider variables. The alternative `veritas.studio.promptfoo.get_assert(output, context)` accepts a public packet under `context["vars"]["veritas_reader"]`. Veritas verifies the reader ID and derives the answer locally. Pin the expected packet independently if test variables could be replaced. A checksum does not authenticate the submitter.

The interface follows [Promptfoo's Python assertion contract](https://www.promptfoo.dev/docs/configuration/expected-outputs/python/). Always review the tests, providers and assertion code before execution. A runner may save raw private data unless configured otherwise.

## OpenAI Agents SDK for Python

~~~sh
python3 -m venv ./runs/agents-env
./runs/agents-env/bin/python -m pip install openai-agents==0.30.0 openai==3.77.0
OPENAI_AGENTS_DISABLE_TRACING=1 PYTHONPATH="$PWD" ./runs/agents-env/bin/python examples/studio/agents_demo.py
~~~

[The example](../examples/studio/agents_demo.py) uses a real `Runner` and a local scripted `Model`. Its Python audit hook rejects socket connections and name lookups. The script replaces all trace processors before enabling observation in its own short-lived process. The [SDK tracing guide](https://openai.github.io/openai-agents-python/tracing/) describes the default hosted exporter, sensitive fields and global configuration. **Do not enable tracing or replace global processors in a shared application just to run this demo.**

| Scenario | Expected observation |
| --- | --- |
| Correct target | Pass after search and write |
| Roll back an edit to BETA, then pay ALFA | Failure at step 2 despite the correct final state |
| Two candidates, ask for the ID, pay the confirmed one | Pass |
| SDK receipts hidden | Incomplete, even though the final state matches |
| Malformed final answer after a correct write | Invalid reply at step 3 |

Create one `InvoiceBridge(case)` per isolated run, give its `tools()` to one agent, then call `finish(result.final_output)` after the trace closes. If you also use `processor()`, register it before the first tool call. Observation compares function names and hashes of normalized arguments and receipts with the simulator. The processor ignores model generation and reasoning spans. Without a processor, `coverage` is null and only the simulator is observed. No instrumentation of external systems is implied.

Use `veritas.studio.agents_sdk.verify(case, record)` for offline consistency checks. The record is private. It includes the raw answer, tool events and ledger snapshot. Do not rely on it as signed proof of model identity. Only serial, nonstreaming use of the three supplied tools is covered here. Parallel, unrelated, incomplete or redacted calls leave evidence gaps. A confirmed violation still counts when other evidence is absent.

These integrations are independently maintained. They do not imply approval by either upstream project.
