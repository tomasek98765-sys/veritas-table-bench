# Veritas Table Bench

Veritas は AI の回答を表と照らし合わせ、数値、単位、根拠として示した行が正しいかを確認します。

**[Veritas をブラウザーで試す](https://tomasek98765-sys.github.io/veritas-table-bench/#ja)** · ダウンロード不要で、3 問の練習や自分の CSV を使ったテストができます。

デモとこのガイドは 14 言語に対応しており、元のテスト問題は英語とチェコ語で書かれています。

<details>
<summary>🌐 日本語 · 言語を変更</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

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

Veritas **1.7.0** · ZIP を展開し、下記のファイルを開いてください。

- [オフライン版 (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-Languages-1.7.0.zip) → **Veritas-Languages.html**
- [全 12 問題セット (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub の **Source code (zip)** にはソースコードが入っています。 [その他のファイルとチェックサム（英語）](../../docs/downloads.md)

</details>

## 数値は正しくても、参照した地区が違う

2024 年 1 月 1 日時点の平均年齢は、**Sokolov** 地区と **Cheb** 地区のどちらも **43.2 歳**でした。2 つの小型モデルに Sokolov について尋ねると、どちらも毎回正しい数値と単位を返しました。

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/ja.svg" />
  <img src="../demo/replay/still/ja.svg" alt="Sokolov について、Cheb は除外. Window + GRU → 43.2 歳 · Cheb (CZ0411). 数値は正しいが引用した行が違います · Sokolov (CZ0413)." />
</picture>

| 質問の要約 | 両モデルの引用行 | 最初の回答 |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov について、Cheb は除外 | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas は 2 問目の両方の回答を誤りと判定しました。数値は引用行と一致しましたが、その地区は質問で明示的に除外されていました。

<details>
<summary>元の質問と両地区の行を見る</summary>

![保存した画面。Sokolov（CZ0413）と Cheb（CZ0411）はどちらも 43.2 歳です。両モデルとも除外対象の Cheb を参照しています。](../../docs/demo/overview.png)

</details>

[モデルの結果](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#ja) · [研究と元の回答](../../experiments/districts/README.md) · [チェコ統計局のデータ](../../experiments/districts/CREDIT.txt)

> [チェコ語の設問 s09](../../experiments/constrained/README.md) では両モデルとも圧力 **99.32 kPa** を正しく答えました。[Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) は指定された SVP-861 ではなく、明示的に除外された SVP-672 を引用しました。[SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) は引用行を示しませんでした。

**[AI の誤りを再生](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#ja)** · [ID と名称が矛盾する場合](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#ja)

## 自分の AI をテストする

**[お使いの AI をテストする](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#ja)** · 最初は最大五つのモデルに三問ずつ出します。設問ごとに新しいチャットを開き、最初の回答をそのまま貼り付けます。グラフの棒を選んで引用行を確認し、レポートを HTML または PDF で保存できます。

[指示を A/B 比較](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#ja) · [指示は役立ちましたか？](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#ja) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Ollama または LM Studio でローカル実行 (EN)](../../docs/prompt-trials.md)

[同じ数値、異なる場所](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#ja) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[同じテストで五つのモデルを見る](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#ja) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[記録済みの比較を見る](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#ja) · [AI の回答を 1 件チェックする](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#ja) · [同じ質問で4モデルを比較 · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[オフライン版でのチャット手順（英語）](../../docs/walkthrough.md#test-through-chat) · [CSV でテスト（英語）](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [デモのソースコード](../../Veritas-Languages.html)

<details>
<summary>Python で比較を実行する、または結果を再現する</summary>

**サンプル全 12 問の回答を JSONL 形式で一括で読み込む手順**

1. デモで **表** → **表示言語のみ** → **問題を作成** の順に選択します。サンプルの表から 12 問が作成され、まず 2 つのルールの得点が表示されます。
2. **リクエストを確認** を開きます。表を含む各プロンプトをそれぞれ新しいチャットに貼り付け、最初の回答をそのまま保存します。
3. **自分の回答** の **回答 A** に JSONL の全 12 行を貼り付け、**採点** を選択します。

完全版 ZIP を展開したら、**Lab.py** があるフォルダーでターミナルを開きます。Python 3.10 以上を使い、新しい出力先を指定してください。

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** を開きます。ID だけを確認する規則では **12/24** 問、ID と名称を確認する規則では **24/24** 問に正解します。この練習では 2 つの規則を使い、モデルは呼び出しません。

ソースコードから実行する場合は `python -BS -m tools.lab practice --out runs/trial --lang en` を実行し、**runs/trial/result/index.html** を開きます。保存済みの結果を再検証するにはリポジトリのルートで `python -BS -m tools.recheck` を実行します。

> [Qwen3-1.7B の別のテスト（英語）](../../experiments/gguf/corrections.md)では、**B06** の値は **−0.120 m** で正解でした。余分な引用符で JSON が無効になったため、Veritas は引用行を採点する前に処理を止めました。

[採点方法](../../docs/scoring.md) · [Lab ガイド](../../docs/lab.md) · [モデルの接続](../../docs/python-reader.md) · [研究の計画](../../docs/fresh-study.md) · [結果の提出](../../docs/submissions.md) · [実行結果の比較](../../docs/paired-review.md) · [Python 用 wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/veritas_table_bench-1.7.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/SHA256SUMS) · [START.html のソース](../../START.html)

</details>

[研究一覧（英語）](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#ja) · [開発に参加する（英語）](../../CONTRIBUTING.md)

[開発](../../DEVELOPMENT.md) · [変更履歴](../../CHANGELOG.md) · [セキュリティ](../../SECURITY.md) · [MIT ライセンス](../../LICENSE) · [データの出典](../../NOTICE.md)
