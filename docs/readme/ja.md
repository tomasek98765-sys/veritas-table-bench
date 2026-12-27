# Veritas Table Bench

Veritas は AI の回答を表と照らし合わせ、数値、単位、根拠として示した行が正しいかを確認します。

**[Veritas をブラウザーで試す](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#ja)** · ダウンロード不要で、3 問の練習や自分の CSV を使ったテストができます。

デモとこのガイドは 14 言語に対応しており、元のテスト問題は英語とチェコ語で書かれています。

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · **日本語** · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

**A12 Plus の料金はいくらですか？**

| コード | プラン | 料金 |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

**490 Kč** でしょうか、**690 Kč** でしょうか。それともコードとプラン名が一致していないのでしょうか。

<details>
<summary><strong>正解と Astra の回答を見る</strong></summary>

**条件が矛盾しています。** A12 は Start のコードで、Plus のコードは B07 です。両方の行を根拠として示し、料金は答えないのが正解です。

[複数の質問をまとめて送ったテストの記録](../../docs/results.md#design-and-limits)では、GPT-6.3 Astra Ultra は[矛盾を指摘し、A12 と B07 の両方を根拠として示しました](../../examples/astra/answers.tsv#L2)。使用したモデルの正確なバージョンは不明です。

[元の質問（チェコ語）](../../benchmark/questions.jsonl#L2) · [料金表全体](../../benchmark/documents/tariffs.csv) · [正解データ](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>ダウンロード</summary>

Veritas **1.1.0** · ZIP を展開し、下記のファイルを開いてください。

- [オフライン版 (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [全 12 問題セット (ZIP, 25 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub の **Source code (zip)** にはソースコードが入っています。 [その他のファイルとチェックサム（英語）](../../docs/downloads.md)

</details>

> 観測所 **B06** について、Qwen3-1.7B は正しい値 **−0.120 m** を出力しました。出典欄には質問の ID を記入し、JSON の末尾に余分な引用符を付けました。 [元の回答と全 20 件の結果（英語）](../../experiments/gguf/corrections.md)

## 数値は正しくても、参照した地区が違う

小型モデルの Window と GRU に、**Sokolov** 地区の平均年齢を尋ねました。最初は両方とも正しい地区の行を示しました。ところが「Cheb は除外してください」と付け加えると、両方とも **Cheb** の行を示しました。

2024 年 1 月 1 日時点の平均年齢は、どちらの地区も **43.2 歳** でした。回答の数値が引用された行と一致するかを調べるだけでは、この誤りを見逃します。

<details>
<summary>元の質問と両地区の行を見る</summary>

![保存した画面。Sokolov（CZ0413）と Cheb（CZ0411）はどちらも 43.2 歳です。両モデルとも除外対象の Cheb を参照しています。](../../docs/demo/overview.png)

</details>

[研究と元の回答](../../experiments/districts/README.md) · [チェコ統計局のデータ](../../experiments/districts/CREDIT.txt)

## 自分の AI をテストする

1. デモで **表** → **表示言語のみ** → **問題を作成** の順に選択します。サンプルの表から 12 問が作成され、まず 2 つのルールの得点が表示されます。
2. **リクエストを確認** を開きます。表を含む各プロンプトをそれぞれ新しいチャットに貼り付け、最初の回答をそのまま保存します。
3. **自分の回答** の **回答 A** に JSONL の全 12 行を貼り付け、**採点** を選択します。

[オフライン版でのチャット手順（英語）](../../docs/walkthrough.md#test-through-chat) · [CSV でテスト（英語）](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [START.html のソース](../../START.html)

<details>
<summary>Python で比較を実行する、または結果を再現する</summary>

完全版 ZIP を展開したら、**Lab.py** があるフォルダーでターミナルを開きます。Python 3.10 以上を使い、新しい出力先を指定してください。

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** を開きます。ID だけを確認する規則では **12/24** 問、ID と名称を確認する規則では **24/24** 問に正解します。この練習では 2 つの規則を使い、モデルは呼び出しません。

ソースコードから実行する場合は `python -BS -m tools.lab practice --out runs/trial --lang en` を実行し、**runs/trial/result/index.html** を開きます。保存済みの結果を再検証するにはリポジトリのルートで `python -BS -m tools.recheck` を実行します。

[採点方法](../../docs/scoring.md) · [Lab ガイド](../../docs/lab.md) · [モデルの接続](../../docs/python-reader.md) · [研究の計画](../../docs/fresh-study.md) · [結果の提出](../../docs/submissions.md) · [実行結果の比較](../../docs/paired-review.md) · [Python 用 wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[研究一覧（英語）](../../docs/research.md) · [開発に参加する（英語）](../../CONTRIBUTING.md)

[開発](../../DEVELOPMENT.md) · [変更履歴](../../CHANGELOG.md) · [セキュリティ](../../SECURITY.md) · [MIT ライセンス](../../LICENSE) · [データの出典](../../NOTICE.md)
