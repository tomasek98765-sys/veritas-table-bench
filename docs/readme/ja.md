# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · **日本語** · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[研究一覧（英語）](../../docs/research.md) · [開発に参加する（英語）](../../CONTRIBUTING.md)

**Veritas は AI の回答を表と照らし合わせ、数値、単位、根拠として示した行が正しいかを確認します。** 英語とチェコ語の問題には、条件が矛盾するものや、情報が不足しているものもあります。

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

**[14 言語対応の Veritas を試す（軽量 ZIP）](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [HTML ファイル単体](../../Veritas-Languages.html)

ZIP を展開して **Veritas-Languages.html** をブラウザーで開きます。ブラウザーの設定に応じて表示言語が選ばれます。画面上部のメニューで変更できます。練習問題を 3 問解くことも、自分の CSV を貼り付けることもできます。インターネット接続は不要です。

<details>
<summary>ダウンロード · Veritas 1.1.0</summary>

**1.1.0** · **[完全版 ZIP をダウンロード](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [従来のダッシュボード（HTML）](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python 用 wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

**Veritas-1.1.0.zip** を展開します。英語版は **index.html**、チェコ語版は **index.cs.html** を開きます。多言語版のアプリは **languages/** フォルダーにあります。完全版には全 12 組の問題セットが含まれます。GitHub の **Source code (zip)** にはソースコードが入っています。

[ファイルの選び方（英語）](../../docs/compatibility.md) · [ダウンロードの検証（英語）](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## 数値は正しくても、参照した地区が違う

小型モデルの Window と GRU に、**Sokolov** 地区の平均年齢を尋ねました。最初は両方とも正しい地区の行を示しました。ところが「Cheb は除外してください」と付け加えると、両方とも **Cheb** の行を示しました。

2024 年 1 月 1 日時点の平均年齢は、どちらの地区も **43.2 歳** でした。回答の数値が引用された行と一致するかを調べるだけでは、この誤りを見逃します。

<details>
<summary>元の質問と両地区の行を見る</summary>

![保存した画面。Sokolov（CZ0413）と Cheb（CZ0411）はどちらも 43.2 歳です。両モデルとも除外対象の Cheb を参照しています。](../../docs/demo/overview.png)

</details>

[研究と元の回答](../../experiments/districts/README.md) · [チェコ統計局のデータ](../../experiments/districts/CREDIT.txt)

## 自分で試す

GitHub で HTML ファイルを開き、**Download raw file** を選びます。保存したファイルをブラウザーで開いてください。インストールもアカウントも不要です。以下の従来の例は英語とチェコ語で利用できます。

- [練習問題 3 問](../../docs/demo/FirstSteps.html)に挑戦し、1 問ずつ答え合わせができます。
- [チャットで AI をテストする](../../docs/walkthrough.md#test-through-chat)には [START.html](../../START.html) を使います。新しいチャットにプロンプトだけをコピーし、回答を Veritas に貼り付けます。HTML ファイルには正解も含まれています。
- [自分の表を使う](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser)には、**START.html** で **Build from CSV** を選択します。

<details>
<summary>Python で比較を実行する、または結果を再現する</summary>

完全版 ZIP を展開したら、**Lab.py** があるフォルダーでターミナルを開きます。Python 3.10 以上を使い、新しい出力先を指定してください。

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** を開きます。ID だけを確認する規則では **12/24** 問、ID と名称を確認する規則では **24/24** 問に正解します。この練習では 2 つの規則を使い、モデルは呼び出しません。

ソースコードから実行する場合は `python -BS -m tools.lab practice --out runs/trial --lang en` を実行し、**runs/trial/result/index.html** を開きます。保存済みの結果を再検証するにはリポジトリのルートで `python -BS -m tools.recheck` を実行します。

[採点方法](../../docs/scoring.md) · [Lab ガイド](../../docs/lab.md) · [モデルの接続](../../docs/python-reader.md) · [研究の計画](../../docs/fresh-study.md) · [結果の提出](../../docs/submissions.md) · [実行結果の比較](../../docs/paired-review.md)

</details>

[開発](../../DEVELOPMENT.md) · [変更履歴](../../CHANGELOG.md) · [セキュリティ](../../SECURITY.md) · [MIT ライセンス](../../LICENSE) · [データの出典](../../NOTICE.md)
