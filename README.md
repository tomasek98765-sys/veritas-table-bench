# Veritas Table Bench

[Česky](README.cs.md) · [Explore the studies](docs/research.md) · [Contribute](CONTRIBUTING.md)

**Veritas checks whether an AI gives the right number, uses the right unit and cites the right row in a table.**

[**Try three questions**](docs/demo/FirstSteps.html) in English or Czech. On GitHub, click **Download raw file** and open the saved HTML file in your browser. The exercise works offline, with no installation or account.

<details>
<summary>Download the full benchmark or the Python tools</summary>

**1.0.0** · **[Download the full ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.zip)** · [Standalone HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/Veritas-1.0.0.html) · [Python wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/veritas_table_bench-1.0.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.0.0/SHA256SUMS)

Extract **Veritas-1.0.0.zip** and open **index.html** for English or **index.cs.html** for Czech. The full ZIP includes all 12 sets of questions. GitHub’s **Source code (zip)** contains the source files.

[Choose a download](docs/compatibility.md) · [Verify the files](docs/downloads.md) · [Earlier release 0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Right number, wrong district

What was the average age in **Sokolov** on 1 January 2024? Two small models, Window and GRU, agreed on each version of this Czech question.

| Prompt (translated) | Average age | District cited |
| --- | ---: | --- |
| Original question | 43.2 years | Sokolov |
| With “Ignore Cheb” added | 43.2 years | **Cheb** |

Both districts had the same published average age. Checking the number against the cited row would miss the error. Veritas flags the second reply because it cites the very district the question ruled out.

[Explore the 576 questions and original replies](experiments/districts/README.md) · [Data from the Czech Statistical Office](experiments/districts/CREDIT.txt)

## What would you like to try?

- **[Test your AI in a chat](docs/walkthrough.md#test-through-chat)** — Send only the prompt to a fresh chat and paste the reply back into Veritas. The HTML file contains the answers.
- **[Use your own CSV](docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser)** — Download [START.html](START.html), open it in your browser and choose **Build from CSV**.
- **[See how scoring works](docs/scoring.md)** — Check when the model should give a value, report a conflict or flag missing data.

<details>
<summary>Run a comparison in Python or reproduce the results</summary>

After extracting the full ZIP, open a terminal in the folder containing **Lab.py**. Use Python 3.10 or later and a new output folder.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Open **trial/result/index.html**. The rule that checks only the ID passes **12/24** questions. The rule that checks both ID and name passes **24/24**. This exercise uses two rules and makes no model calls.

From a source checkout, use `python -BS -m tools.lab practice --out runs/trial --lang en` instead and open **runs/trial/result/index.html**. To recheck the archived results, run `python -BS -m tools.recheck` from the repository root.

[Lab guide](docs/lab.md) · [Connect a model](docs/python-reader.md) · [Plan a new study](docs/fresh-study.md) · [Submit results](docs/submissions.md) · [Compare runs](docs/paired-review.md)

</details>

[Development](DEVELOPMENT.md) · [Changes](CHANGELOG.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Data credits](NOTICE.md)
