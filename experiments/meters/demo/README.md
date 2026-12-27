# Meter-24 · Rebuild the public example

[English example](https://tomasek98765-sys.github.io/veritas-table-bench/meters/) · [Česká ukázka](https://tomasek98765-sys.github.io/veritas-table-bench/meters/cs.html) · [Verification workflow](../../../.github/workflows/meter-examples.yml)

The two pages summarize two separately registered comparisons. They reuse the four completed sessions and the four original, script-free HTML exports. They contain no model weights, server code, analytics or remote imports. The input data are fictional. Do not copy private sessions into this public example.

First check out this study branch `studies/guided-meters-qwen-1.4.0` and the [pinned SmolLM2 study](https://github.com/tomasek98765-sys/veritas-table-bench/tree/b6ea8dae3305d925419b0cb875c57396a3dc058c/experiments/meters) in a second folder named `first-reader-pair` inside the working directory. From the Qwen3 checkout root, use Python 3.10+ and an unused output path.

~~~sh
python -IBS first-reader-pair/experiments/meters/audit.py
python -IBS experiments/meters/audit.py
python -BS -m experiments.meters.demo.build first-reader-pair/experiments/meters experiments/meters meter-output
~~~

Open `meter-output/index.html` or `meter-output/cs.html`. The two JSON files in each study folder import directly through **Resume or open a test** in the [1.4.0 app](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#en). Reopen a test, enable the option to include replies in a report, and export. The browser test checks the complete report bytes and the original saved input bytes after import.

The [browser test](browser.py) needs Playwright 1.56.0 and a local Chromium or Google Chrome with its sandbox available. It keeps requests offline, checks 320, 412, 768 and 1320 CSS pixels in both languages and opens all four exports with scripting disabled.

~~~sh
python -B -m experiments.meters.demo.browser meter-output meter-screenshots
~~~

## Česky

První dva příkazy zkontrolují odpovědi v obou studiích a třetí sestaví ukázku. Otevři `meter-output/cs.html`. V [průvodci](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#cs) zvol **Pokračovat v uloženém testu** a načti soubor JSON. Všechny čtyři ukázky obsahují pouze veřejná data. Pro vlastní výsledky používej soukromé soubory.
