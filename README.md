# Veritas Table Bench

Veritas checks an AI’s answer against a table, down to the number, unit and exact row.

**[Try the live demo](https://tomasek98765-sys.github.io/veritas-table-bench/#en)** · Answer three questions or paste your own CSV. No download needed.

The demo and this guide are available in 14 languages, and the original benchmark questions are in English and Czech.

<details>
<summary>🌐 English · Change language</summary>

[Čeština](README.cs.md) · [Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

</details>

**How much does A12 Plus cost?**

| Code | Plan | Price |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Is it **490 Kč**, **690 Kč** or do the code and name conflict?

<details>
<summary><strong>See the solution and Astra’s reply</strong></summary>

**Flag a conflict.** The code A12 belongs to Start. The name Plus belongs to B07. A complete answer cites both rows and gives no price.

GPT-6.3 Astra Ultra [correctly flagged the conflict and cited both rows](examples/astra/answers.tsv#L2). The [archived test](docs/results.md#design-and-limits) used batches of questions. The exact model snapshot was unavailable, so this example cannot establish an error rate for current models.

[Original question](benchmark/questions.jsonl#L2) · [Full price list](benchmark/documents/tariffs.csv) · [Answer key](benchmark/gold.jsonl#L2)

</details>

> **Try [Studio 2.0.0-rc2](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v2.0.0-rc2).** Unzip the small Studio download and open `Veritas-Studio.html`. See the [offline guide](docs/studio.md) for examples. The live demo and downloads below use stable 1.9.0.

<details>
<summary>Downloads</summary>

Veritas **1.9.0** · Extract the ZIP and open the file shown below.

- [Offline app (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [All 12 question sets (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub’s **Source code (zip)** contains the source files. [Other files and checksums](docs/downloads.md)

</details>

## Right number, wrong district

On 1 January 2024, the average age was **43.2 years** in both **Sokolov** and **Cheb**. We asked two small models about Sokolov. Both gave the correct number and unit each time.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="docs/demo/replay/en.svg" />
  <img src="docs/demo/replay/still/en.svg" alt="Sokolov, ignore Cheb. Window + GRU → 43.2 years · Cheb (CZ0411). Right number, wrong row · Sokolov (CZ0413)." />
</picture>

| Request (shortened) | Row cited by both | First replies |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](experiments/districts/original/window/responses.jsonl#L460) · [GRU](experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, ignore Cheb | **Cheb** · `CZ0411` | [Window](experiments/districts/original/window/responses.jsonl#L478) · [GRU](experiments/districts/original/gru/responses.jsonl#L478) |

Veritas flagged both replies to the second question. The number matched the cited row, but the question had explicitly excluded that district.

[Try a question with two valid sources](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p01#en). Now [compare two replies](https://tomasek98765-sys.github.io/veritas-table-bench/?evidence=p02&view=compare#en) after excluding B. Both say 10 JPY. Only the reply citing A still passes. The [guide](docs/evidence.md) explains the rules and links to the district experiment.

<details>
<summary>See the original question and both rows</summary>

![Archived Districts dashboard. Sokolov (CZ0413) and Cheb (CZ0411) both show 43.2 years. Both models cited the excluded district, Cheb.](docs/demo/overview.png)

</details>

[Model results](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#en) · [Study and original replies](experiments/districts/README.md) · [Czech Statistical Office data](experiments/districts/CREDIT.txt)

> In [Czech question s09](experiments/constrained/README.md) both models got **99.32 kPa** right. [Qwen3-1.7B](experiments/constrained/original/qwen/responses.jsonl#L25) cited the explicitly excluded SVP-672 instead of the requested SVP-861. [SmolLM3-3B](experiments/constrained/original/smol/responses.jsonl#L25) cited no row.

**[Replay the AI error](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#en)** · [When ID and label disagree](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en) · [Verify offline](docs/replay-case.md) · [Four correct numbers, two correct citations](docs/wording-pairs.md)

## Test your own AI

**[Test your own AI](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en)** · Start with three questions for up to five models. Use a fresh chat for every prompt and paste back the first reply unchanged. Select a bar to check the cited rows. Save a report as HTML or PDF.

[Compare prompts A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#en) · [Did the instruction help?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) · [Anchor-72 II · EN/CS](experiments/anchor/RESULTS.md)

Give the same model two versions of each prompt. Check which replies improved, which got worse and when an invalid ID hid an unsupported number. Save failures as a private regression test. [Run locally with Ollama or LM Studio](docs/prompt-trials.md).

[Same number, different places](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#en) · [Places-72 · EN/CS](experiments/places/RESULTS.md) · [Review by group](docs/review.md)

Asked about Aurora, Minnesota, Qwen3 8B gave the right estimate of **1,643** but also cited Aurora, Texas. Both places have the same estimate. [Replay the Czech question](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09#en) to see how the citation changed when the prompt changed. The study covers 216 pairs of first replies from three local models.

[See five models on the same test](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#en) · [Relay-48 · EN/CS · Q8_0](experiments/relay/RESULTS.md)

[Explore a recorded comparison](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#en) · [Check one AI reply](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#en) · [Four models on the same questions · Meter-24](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Offline chat guide](docs/walkthrough.md#test-through-chat) · [Test a CSV](docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Demo source](Veritas-Languages.html)

<details>
<summary>Run a comparison in Python or reproduce the results</summary>

**To import a batch of replies to all 12 sample questions as JSONL**

1. In the demo, select **Table** → **Interface language only** → **Prepare questions**. You’ll see 12 questions about the sample table and scores for two simple rules.
2. Open **Preview request**. Copy each prompt, including the table, into a fresh chat. Keep each first reply unchanged.
3. Under **Your answers**, paste all 12 JSONL lines into **Set A** and select **Evaluate**.

After extracting the full ZIP, open a terminal in the folder containing **Lab.py**. Use Python 3.10 or later and a new output folder.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html**. The rule that checks only the ID passes **12/24** questions. The rule that checks both ID and name passes **24/24**. This exercise uses two rules and makes no model calls.

From a source checkout, use `python -BS -m tools.lab practice --out runs/trial --lang en` instead and open **runs/trial/result/index.html**. To recheck the archived results, run `python -BS -m tools.recheck` from the repository root.

> In a [separate test of Qwen3-1.7B](experiments/gguf/corrections.md), the value for **B06** was correct (**−0.120 m**). A stray quote made the JSON invalid, so Veritas stopped before checking the citation.

[CI checks and JUnit](docs/ci.md) · [Scoring](docs/scoring.md) · [Lab guide](docs/lab.md) · [Connect a model](docs/python-reader.md) · [Plan a new study](docs/fresh-study.md) · [Submit results](docs/submissions.md) · [Compare runs](docs/paired-review.md) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [START.html source](START.html)

</details>

[Studies](docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#en) · [Contribute](CONTRIBUTING.md)

[Development](DEVELOPMENT.md) · [Changes](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Data credits](NOTICE.md)
