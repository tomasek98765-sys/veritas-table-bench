# Veritas Table Bench

[Česky](README.cs.md) · [Studies](docs/research.md) · [Contribute](CONTRIBUTING.md)

[Deutsch](docs/readme/de.md) · [Español](docs/readme/es.md) · [Français](docs/readme/fr.md) · [Português](docs/readme/pt.md) · [Русский](docs/readme/ru.md) · [简体中文](docs/readme/zh.md) · [日本語](docs/readme/ja.md) · [हिन्दी](docs/readme/hi.md) · [বাংলা](docs/readme/bn.md) · [Bahasa Indonesia](docs/readme/id.md) · [العربية](docs/readme/ar.md) · [اردو](docs/readme/ur.md)

**Veritas checks an AI’s answer against a table, down to the number, unit and exact row.** English and Czech tests include conflicts and missing data.

**How much does A12 Plus cost?**

| Code | Plan | Price |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Is it **490 Kč**, **690 Kč** or do the code and name conflict?

<details>
<summary><strong>See the solution and Astra’s reply</strong></summary>

**Flag a conflict.** The code A12 belongs to Start. The name Plus belongs to B07. A complete answer cites both rows and gives no price.

In a [recorded batch test](docs/results.md#design-and-limits), GPT-6.3 Astra Ultra [flagged the conflict and cited A12 and B07](examples/astra/answers.tsv#L2). The exact model snapshot was unavailable.

[Original question](benchmark/questions.jsonl#L2) · [Full price list](benchmark/documents/tariffs.csv) · [Answer key](benchmark/gold.jsonl#L2)

</details>

**[Try Veritas in 14 languages (small ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Single HTML file](Veritas-Languages.html)

Extract the ZIP and open **Veritas-Languages.html** in your browser. The app picks your browser language when available. Change it in the top menu, try three questions or paste your own CSV. It works offline.

<details>
<summary>Downloads · Veritas 1.1.0</summary>

**1.1.0** · **[Download the full ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Classic dashboard in English and Czech](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Extract **Veritas-1.1.0.zip** and open **index.html** for English or **index.cs.html** for Czech. The **languages/** folder contains the multilingual app and guide. The full ZIP includes all 12 sets of questions. GitHub’s **Source code (zip)** contains the source files.

[Choose a download](docs/compatibility.md) · [Verify the files](docs/downloads.md) · [Earlier release 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Right number, wrong district

We asked two small models, Window and GRU, for the average age in **Sokolov**. Both cited the correct district. When we added “Ignore Cheb” to the question, both cited **Cheb** instead.

The table lists **43.2 years** for both districts on 1 January 2024. Checking the number against the cited row would miss the error.

<details>
<summary>See the original question and both rows</summary>

![Archived Districts dashboard. Sokolov (CZ0413) and Cheb (CZ0411) both show 43.2 years. Both models cited the excluded district, Cheb.](docs/demo/overview.png)

</details>

[Study and original replies](experiments/districts/README.md) · [Czech Statistical Office data](experiments/districts/CREDIT.txt)

## Try it yourself

For the HTML files below, select **Download raw file** on GitHub and open the saved file in your browser. No installation or account required.

- **[Try three questions](docs/demo/FirstSteps.html)** and check each answer as you go.
- **[Test your AI in a chat](docs/walkthrough.md#test-through-chat)** with [START.html](START.html). Copy only the prompt into a fresh chat and paste the reply back into Veritas. The HTML file includes the answers.
- **[Use your own table](docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser)** by choosing **Build from CSV** in **START.html**.

<details>
<summary>Run a comparison in Python or reproduce the results</summary>

After extracting the full ZIP, open a terminal in the folder containing **Lab.py**. Use Python 3.10 or later and a new output folder.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html**. The rule that checks only the ID passes **12/24** questions. The rule that checks both ID and name passes **24/24**. This exercise uses two rules and makes no model calls.

From a source checkout, use `python -BS -m tools.lab practice --out runs/trial --lang en` instead and open **runs/trial/result/index.html**. To recheck the archived results, run `python -BS -m tools.recheck` from the repository root.

[Scoring](docs/scoring.md) · [Lab guide](docs/lab.md) · [Connect a model](docs/python-reader.md) · [Plan a new study](docs/fresh-study.md) · [Submit results](docs/submissions.md) · [Compare runs](docs/paired-review.md)

</details>

[Development](DEVELOPMENT.md) · [Changes](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Data credits](NOTICE.md)
