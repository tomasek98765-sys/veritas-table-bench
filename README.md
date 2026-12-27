# Veritas Table Bench

Veritas checks an AI’s answer against a table, down to the number, unit and exact row.

**[Try the live demo](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#en)** · Answer three questions or paste your own CSV. No download needed.

The demo and this guide are available in 14 languages, and the original benchmark questions are in English and Czech.

[Česky](README.cs.md) · [Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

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

<details>
<summary>Downloads</summary>

Veritas **1.1.0** · Extract the ZIP and open the file shown below.

- [Offline app (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [All 12 question sets (ZIP, 24.9 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub’s **Source code (zip)** contains the source files. [Other files and checksums](docs/downloads.md)

</details>

> For **B06**, Qwen3-1.7B wrote the correct value of **−0.120 m**. It cited the question ID and left a stray quote at the end of the JSON. [See the original reply and all 20 attempts](experiments/gguf/corrections.md)

## Right number, wrong district

We asked two small models, [Window](experiments/districts/original/window/responses.jsonl#L478) and [GRU](experiments/districts/original/gru/responses.jsonl#L478), for the average age in **Sokolov**. Both cited the correct district. When we added “Ignore Cheb” to the question, both cited **Cheb** instead.

The table lists **43.2 years** for both districts on 1 January 2024. Checking the number against the cited row would miss the error.

<details>
<summary>See the original question and both rows</summary>

![Archived Districts dashboard. Sokolov (CZ0413) and Cheb (CZ0411) both show 43.2 years. Both models cited the excluded district, Cheb.](docs/demo/overview.png)

</details>

[Study and original replies](experiments/districts/README.md) · [Czech Statistical Office data](experiments/districts/CREDIT.txt)

## Test your own AI

1. In the demo, select **Table** → **Interface language only** → **Prepare questions**. You’ll see 12 questions about the sample table and scores for two simple rules.
2. Open **Preview request**. Copy each prompt, including the table, into a fresh chat. Keep each first reply unchanged.
3. Under **Your answers**, paste all 12 JSONL lines into **Set A** and select **Evaluate**.

[Offline chat guide](docs/walkthrough.md#test-through-chat) · [Test a CSV](docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [START.html source](START.html)

<details>
<summary>Run a comparison in Python or reproduce the results</summary>

After extracting the full ZIP, open a terminal in the folder containing **Lab.py**. Use Python 3.10 or later and a new output folder.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html**. The rule that checks only the ID passes **12/24** questions. The rule that checks both ID and name passes **24/24**. This exercise uses two rules and makes no model calls.

From a source checkout, use `python -BS -m tools.lab practice --out runs/trial --lang en` instead and open **runs/trial/result/index.html**. To recheck the archived results, run `python -BS -m tools.recheck` from the repository root.

[Scoring](docs/scoring.md) · [Lab guide](docs/lab.md) · [Connect a model](docs/python-reader.md) · [Plan a new study](docs/fresh-study.md) · [Submit results](docs/submissions.md) · [Compare runs](docs/paired-review.md) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Studies](docs/research.md) · [Contribute](CONTRIBUTING.md)

[Development](DEVELOPMENT.md) · [Changes](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Data credits](NOTICE.md)
