# Veritas Table Bench

Veritas 根据表格核对 AI 的回答，检查数值、单位和引用的具体行是否正确。

**[在线体验 Veritas](https://tomasek98765-sys.github.io/veritas-table-bench/#zh)** · 回答三个问题或粘贴自己的 CSV 数据，无需下载。

演示版和本指南支持 14 种语言，原始测试题使用英语和捷克语。

<details>
<summary>🌐 简体中文 · 切换语言</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**A12 Plus 的价格是多少？**

| 代码 | 套餐 | 价格 |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

是 **490 Kč**，还是 **690 Kč**？有没有可能代码和套餐名称互相矛盾？

<details>
<summary><strong>查看正确答案和 Astra 的回答</strong></summary>

**条件冲突。** A12 对应的是 Start，Plus 的代码是 B07。完整的回答应引用这两行，且不提供价格。

在[有记录的批量测试](../../docs/results.md#design-and-limits)中，GPT-6.3 Astra Ultra [指出了冲突，并引用了 A12 和 B07 两行](../../examples/astra/answers.tsv#L2)。当时无法获知模型的确切版本。

[原始问题（捷克语）](../../benchmark/questions.jsonl#L2) · [完整价格表](../../benchmark/documents/tariffs.csv) · [参考答案](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>下载</summary>

Veritas **1.9.0** · 解压 ZIP 文件后，打开下方对应的文件。

- [离线应用 (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [全部 12 套试题 (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub 的 **Source code (zip)** 提供源代码。 [其他文件和校验和（英文）](../../docs/downloads.md)

</details>

## 数值正确，引用的地区却错了

2024 年 1 月 1 日，**Sokolov** 和 **Cheb** 两个地区的居民平均年龄均为 **43.2 岁**。我们向两个小型模型询问 Sokolov 的数据。每次回答的数值和单位都正确。

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/zh.svg" />
  <img src="../demo/replay/still/zh.svg" alt="查询 Sokolov，忽略 Cheb. Window + GRU → 43.2 岁 · Cheb (CZ0411). 数值正确，引用行错误 · Sokolov (CZ0413)." />
</picture>

| 问题简述 | 两个模型引用的行 | 原始回答 |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| 查询 Sokolov，忽略 Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas 判定第二个问题的两个回答均有误。虽然引用行中的数值正确，但问题已明确排除了该地区。

<details>
<summary>查看原始问题和两行数据</summary>

![存档面板显示，Sokolov（CZ0413）和 Cheb（CZ0411）的平均年龄都是 43.2 岁。两个模型都引用了被排除的地区。](../../docs/demo/overview.png)

</details>

[模型结果](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#zh) · [研究与原始回答](../../experiments/districts/README.md) · [捷克统计局数据](../../experiments/districts/CREDIT.txt)

> 在[捷克语问题 s09](../../experiments/constrained/README.md) 中，两个模型都给出了正确的压力 **99.32 kPa**。[Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) 引用了明确排除的 SVP-672，而题目要求的是 SVP-861。[SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) 没有引用任何行。

**[回放 AI 的错误](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#zh)** · [当编号与名称冲突时](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#zh)

## 测试自己的 AI

**[测试你使用的 AI](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#zh)** · 先给最多五个模型各出三道题。每条提示都新建对话，原样粘贴首次回答。点击图表中的横条查看引用行。报告可保存为 HTML 或 PDF。

[比较 A/B 提示词](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#zh) · [指令有帮助吗？](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#zh) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [用 Ollama 或 LM Studio 在本机运行 (EN)](../../docs/prompt-trials.md)

[数字相同，地点不同](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#zh) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[查看五个模型在同一测试中的表现](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#zh) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[查看已记录的对比](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#zh) · [检查一条 AI 回答](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#zh) · [四个模型，同一组问题 · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[离线版对话指南（英文）](../../docs/walkthrough.md#test-through-chat) · [用 CSV 测试（英文）](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [演示版源代码](../../Veritas-Languages.html)

<details>
<summary>用 Python 进行比较或复现结果</summary>

**批量导入全部 12 道示例题的 JSONL 格式回答**

1. 在演示版中依次选择「**表格**」 → 「**仅界面语言**」 → 「**生成问题**」。示例表格会生成 12 道题，最初显示的是两条规则的得分。
2. 打开「**预览请求**」。将每条提示词连同表格分别复制到新的对话中，原样保存每次的第一条回答。
3. 在「**导入回答**」中，将全部 12 行 JSONL 粘贴到「**回答集 A**」，然后选择「**评分**」。

解压完整版 ZIP 后，在 **Lab.py** 所在文件夹中打开终端。使用 Python 3.10 或更高版本，并指定新的输出文件夹。

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

打开 **trial/result/index.html**。只核对 ID 的规则答对了 **12/24** 题，同时核对 ID 和名称的规则答对了 **24/24** 题。此练习使用两条规则，不调用模型。

如果使用源代码，请运行 `python -BS -m tools.lab practice --out runs/trial --lang en`，再打开 **runs/trial/result/index.html**。要重新验证存档结果，请在仓库根目录运行 `python -BS -m tools.recheck`。

> 在[单独测试 Qwen3-1.7B 时（英文）](../../experiments/gguf/corrections.md)，模型给出了 **B06** 的正确数值 **−0.120 m**。多出的一个引号导致 JSON 格式无效，Veritas 因此在检查引用之前就停止了评分。

[评分规则](../../docs/scoring.md) · [Lab 指南](../../docs/lab.md) · [接入模型](../../docs/python-reader.md) · [规划研究](../../docs/fresh-study.md) · [提交结果](../../docs/submissions.md) · [比较运行结果](../../docs/paired-review.md) · [Python wheel 包](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [START.html 源代码](../../START.html)

</details>

[研究资料（英文）](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#zh) · [参与贡献（英文）](../../CONTRIBUTING.md)

[开发](../../DEVELOPMENT.md) · [更新记录](../../CHANGELOG.md) · [安全](../../SECURITY.md) · [MIT 许可证](../../LICENSE) · [数据来源](../../NOTICE.md)
