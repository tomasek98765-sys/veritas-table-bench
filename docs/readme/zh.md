# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · **简体中文** · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[研究资料（英文）](../../docs/research.md) · [参与贡献（英文）](../../CONTRIBUTING.md)

**Veritas 根据表格核对 AI 的回答，检查数值、单位和引用的具体行是否正确。** 英语和捷克语测试中也包含条件冲突和信息缺失的情况。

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

**[试用支持 14 种语言的 Veritas（小型 ZIP）](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [单个 HTML 文件](../../Veritas-Languages.html)

解压 ZIP，用浏览器打开 **Veritas-Languages.html**。应用会按照浏览器的语言偏好选择显示语言。你也可以在顶部菜单中切换语言。试着回答三道练习题，或粘贴自己的 CSV 表格。所有操作都可以离线完成。

<details>
<summary>下载 · Veritas 1.1.0</summary>

**1.1.0** · **[下载完整版 ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [经典版 HTML 面板](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python wheel 包](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

解压 **Veritas-1.1.0.zip**。打开 **index.html** 查看英文版，打开 **index.cs.html** 查看捷克语版。多语言应用在 **languages/** 文件夹中。完整版包含全部 12 组问题。GitHub 的 **Source code (zip)** 提供源代码。

[如何选择下载文件（英文）](../../docs/compatibility.md) · [验证文件（英文）](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## 数值正确，引用的地区却错了

我们询问了 Window 和 GRU 两个小型模型，**Sokolov** 地区居民的平均年龄是多少。起初，两个模型都引用了正确的地区。我们在问题中加上“忽略 Cheb”后，两个模型反而都引用了 **Cheb**。

截至 2024 年 1 月 1 日，这两个地区的平均年龄都是 **43.2 岁**。如果只核对回答中的数字与所引用的那一行是否一致，就会漏掉这个错误。

<details>
<summary>查看原始问题和两行数据</summary>

![存档面板显示，Sokolov（CZ0413）和 Cheb（CZ0411）的平均年龄都是 43.2 岁。两个模型都引用了被排除的地区。](../../docs/demo/overview.png)

</details>

[研究与原始回答](../../experiments/districts/README.md) · [捷克统计局数据](../../experiments/districts/CREDIT.txt)

## 动手试试

在 GitHub 上打开 HTML 文件，选择 **Download raw file**，再用浏览器打开保存的文件。无需安装或注册。以下原始示例提供英语和捷克语版本。

- [试答三道题](../../docs/demo/FirstSteps.html)，每答完一题就可以核对答案。
- 用 [START.html](../../START.html) [在聊天中测试你的 AI](../../docs/walkthrough.md#test-through-chat)。只把提示词复制到新对话中，再把回答粘贴回 Veritas。HTML 文件中包含正确答案。
- 要[使用自己的表格](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser)，请在 **START.html** 中选择 **Build from CSV**。

<details>
<summary>用 Python 进行比较或复现结果</summary>

解压完整版 ZIP 后，在 **Lab.py** 所在文件夹中打开终端。使用 Python 3.10 或更高版本，并指定新的输出文件夹。

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

打开 **trial/result/index.html**。只核对 ID 的规则答对了 **12/24** 题，同时核对 ID 和名称的规则答对了 **24/24** 题。此练习使用两条规则，不调用模型。

如果使用源代码，请运行 `python -BS -m tools.lab practice --out runs/trial --lang en`，再打开 **runs/trial/result/index.html**。要重新验证存档结果，请在仓库根目录运行 `python -BS -m tools.recheck`。

[评分规则](../../docs/scoring.md) · [Lab 指南](../../docs/lab.md) · [接入模型](../../docs/python-reader.md) · [规划研究](../../docs/fresh-study.md) · [提交结果](../../docs/submissions.md) · [比较运行结果](../../docs/paired-review.md)

</details>

[开发](../../DEVELOPMENT.md) · [更新记录](../../CHANGELOG.md) · [安全](../../SECURITY.md) · [MIT 许可证](../../LICENSE) · [数据来源](../../NOTICE.md)
