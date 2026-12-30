# Veritas Table Bench

Veritas টেবিলের সঙ্গে এআইয়ের উত্তর মিলিয়ে দেখে। সংখ্যাটি ঠিক কি না, এককটি ঠিক কি না এবং উত্তরে সঠিক সারির উল্লেখ আছে কি না, সবই যাচাই করে।

**[অনলাইনে Veritas চেষ্টা করুন](https://tomasek98765-sys.github.io/veritas-table-bench/#bn)** · ডাউনলোড ছাড়াই তিনটি প্রশ্নের উত্তর দিন বা নিজের CSV পেস্ট করুন।

ডেমো ও এই নির্দেশিকা ১৪টি ভাষায় পাওয়া যায়, আর মূল পরীক্ষার প্রশ্নগুলো ইংরেজি ও চেক ভাষায় লেখা।

<details>
<summary>🌐 বাংলা · ভাষা বদলান</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**A12 Plus-এর দাম কত?**

| কোড | প্ল্যান | দাম |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

**490 Kč**, নাকি **690 Kč**? নাকি কোড আর প্ল্যানের নামের মধ্যে অমিল আছে?

<details>
<summary><strong>সমাধান ও Astra-র উত্তর দেখুন</strong></summary>

**কোড ও নাম পরস্পরবিরোধী।** A12 হলো Start-এর কোড। Plus-এর কোড B07। সম্পূর্ণ উত্তরে দুটি সারিরই উল্লেখ করতে হবে এবং কোনো দাম বলা যাবে না।

[একসঙ্গে একাধিক প্রশ্ন দিয়ে করা পরীক্ষার নথি](../../docs/results.md#design-and-limits) অনুযায়ী GPT-6.3 Astra Ultra [অমিলটি শনাক্ত করে A12 ও B07 দুটি সারিরই উল্লেখ করেছিল](../../examples/astra/answers.tsv#L2)। মডেলের সুনির্দিষ্ট সংস্করণটি জানা যায়নি।

[চেক ভাষায় মূল প্রশ্ন](../../benchmark/questions.jsonl#L2) · [সম্পূর্ণ মূল্যতালিকা](../../benchmark/documents/tariffs.csv) · [উত্তরসূচি](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>ডাউনলোড</summary>

Veritas **1.7.0** · ZIP ফাইলটি আনজিপ করে নিচে দেওয়া ফাইলটি খুলুন।

- [অফলাইন অ্যাপ (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-Languages-1.7.0.zip) → **Veritas-Languages.html**
- [প্রশ্নের ১২টি সেট (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub-এর **Source code (zip)** ফাইলে সোর্স কোড পাবেন। [অন্যান্য ফাইল ও চেকসাম (ইংরেজি)](../../docs/downloads.md)

</details>

## সংখ্যা ঠিক, জেলা ভুল

১ জানুয়ারি ২০২৪ তারিখে **Sokolov** ও **Cheb** দুই জেলাতেই গড় বয়স ছিল **৪৩.২ বছর**। আমরা দুটি ছোট মডেলকে Sokolov সম্পর্কে জিজ্ঞেস করেছিলাম। দুটিই প্রতিবার সঠিক সংখ্যা ও একক দিয়েছে।

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/bn.svg" />
  <img src="../demo/replay/still/bn.svg" alt="Sokolov, Cheb বাদ দিন. Window + GRU → ৪৩.২ বছর · Cheb (CZ0411). সংখ্যা সঠিক, সারি ভুল · Sokolov (CZ0413)." />
</picture>

| সংক্ষিপ্ত প্রশ্ন | দুটিরই উল্লেখ করা সারি | মূল উত্তর |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, Cheb বাদ দিন | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas দ্বিতীয় প্রশ্নের দুটি উত্তরই ভুল বলে চিহ্নিত করেছে। সংখ্যাটি উল্লিখিত সারির সঙ্গে মিললেও প্রশ্নে ওই জেলাকে স্পষ্টভাবে বাদ দেওয়া হয়েছিল।

<details>
<summary>মূল প্রশ্ন ও দুটি সারি দেখুন</summary>

![সংরক্ষিত ড্যাশবোর্ডে Sokolov (CZ0413) ও Cheb (CZ0411) দুটিরই গড় বয়স ৪৩.২ বছর। যে জেলাটি বাদ দিতে বলা হয়েছিল, দুটি মডেলই সেটি উল্লেখ করেছে।](../../docs/demo/overview.png)

</details>

[মডেলের ফলাফল](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#bn) · [গবেষণা ও মূল উত্তর](../../experiments/districts/README.md) · [চেক পরিসংখ্যান দপ্তরের তথ্য](../../experiments/districts/CREDIT.txt)

> [চেক ভাষার প্রশ্ন s09](../../experiments/constrained/README.md)-এ দুটি মডেলই সঠিক চাপ **৯৯.৩২ kPa** জানিয়েছে। [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) চাওয়া সারি SVP-861-এর বদলে স্পষ্টভাবে বাদ দেওয়া SVP-672 দেখিয়েছে। [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) কোনো সারির উল্লেখ করেনি।

**[AI-এর ভুলটি দেখুন](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#bn)** · [যখন আইডি ও নাম মেলে না](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#bn)

## নিজের এআই পরীক্ষা করুন

**[নিজের AI পরীক্ষা করুন](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#bn)** · শুরুতে সর্বোচ্চ পাঁচটি মডেলকে তিনটি প্রশ্ন করুন। প্রতিটি নির্দেশের জন্য নতুন চ্যাট খুলুন এবং প্রথম উত্তরটি অপরিবর্তিত অবস্থায় পেস্ট করুন। চার্টের একটি বার বেছে নিয়ে উল্লিখিত সারিগুলো যাচাই করুন। প্রতিবেদনটি HTML বা PDF হিসেবে সংরক্ষণ করুন।

[নির্দেশের A/B তুলনা](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#bn) · [নির্দেশ কাজে লেগেছে কি?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#bn) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Ollama বা LM Studio দিয়ে স্থানীয়ভাবে চালান (EN)](../../docs/prompt-trials.md)

[একই সংখ্যা, ভিন্ন স্থান](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#bn) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[একই পরীক্ষায় পাঁচটি মডেল দেখুন](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#bn) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[সংরক্ষিত তুলনা দেখুন](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#bn) · [এআইয়ের একটি উত্তর যাচাই করুন](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#bn) · [একই প্রশ্নে চারটি মডেল · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[অফলাইন সংস্করণে চ্যাট (ইংরেজি)](../../docs/walkthrough.md#test-through-chat) · [CSV দিয়ে পরীক্ষা (ইংরেজি)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [ডেমোর সোর্স কোড](../../Veritas-Languages.html)

<details>
<summary>Python দিয়ে তুলনা করুন বা ফলাফল পুনরায় যাচাই করুন</summary>

**নমুনার ১২টি প্রশ্নের উত্তর একসঙ্গে JSONL হিসেবে আনুন**

1. ডেমোতে **সারণি** → **শুধু ইন্টারফেসের ভাষা** → **প্রশ্ন প্রস্তুত করুন** বেছে নিন। নমুনা সারণি থেকে ১২টি প্রশ্ন তৈরি হবে। প্রথমে দুটি নিয়মের স্কোর দেখানো হবে।
2. **অনুরোধের প্রিভিউ** খুলুন। প্রতিটি প্রম্পট সারণিসহ আলাদা নতুন চ্যাটে পেস্ট করুন। প্রতিটি চ্যাটের প্রথম উত্তর অপরিবর্তিত রাখুন।
3. **আপনার উত্তর** বিভাগে **সেট A** ঘরে JSONL-এর ১২টি লাইন পেস্ট করে **মূল্যায়ন করুন** বেছে নিন।

সম্পূর্ণ ZIP আনজিপ করে **Lab.py** যে ফোল্ডারে আছে সেখানে টার্মিনাল খুলুন। Python 3.10 বা তার পরের সংস্করণ ব্যবহার করুন এবং ফলাফল রাখার জন্য নতুন ফোল্ডার বেছে নিন।

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** খুলুন। যে নিয়মটি শুধু আইডি যাচাই করে সেটি **12/24** প্রশ্নের সঠিক উত্তর দেয়। আইডি ও নাম দুটোই যাচাই করলে সঠিক হয় **24/24**। এই অনুশীলনে দুটি নিয়ম ব্যবহার করা হয়। কোনো মডেলকে অনুরোধ পাঠানো হয় না।

সোর্স কোড থেকে চালালে `python -BS -m tools.lab practice --out runs/trial --lang en` ব্যবহার করুন এবং **runs/trial/result/index.html** খুলুন। সংরক্ষিত ফলাফল আবার যাচাই করতে রিপোজিটরির মূল ফোল্ডারে `python -BS -m tools.recheck` চালান।

> [Qwen3-1.7B-এর আলাদা পরীক্ষায় (ইংরেজি)](../../experiments/gguf/corrections.md) **B06**-এর মান **−০.১২০ মি** সঠিক ছিল। একটি বাড়তি উদ্ধৃতি চিহ্নের কারণে JSON অবৈধ হওয়ায় Veritas সূত্র যাচাইয়ের আগেই মূল্যায়ন থামিয়ে দেয়।

[মূল্যায়ন](../../docs/scoring.md) · [Lab নির্দেশিকা](../../docs/lab.md) · [মডেল যুক্ত করুন](../../docs/python-reader.md) · [গবেষণার পরিকল্পনা](../../docs/fresh-study.md) · [ফলাফল জমা দিন](../../docs/submissions.md) · [পরীক্ষার ফলাফল তুলনা করুন](../../docs/paired-review.md) · [Python-এর wheel প্যাকেজ](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/veritas_table_bench-1.7.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/SHA256SUMS) · [START.html-এর সোর্স কোড](../../START.html)

</details>

[গবেষণা (ইংরেজি)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#bn) · [অবদান রাখার নিয়ম (ইংরেজি)](../../CONTRIBUTING.md)

[উন্নয়ন](../../DEVELOPMENT.md) · [পরিবর্তন](../../CHANGELOG.md) · [নিরাপত্তা](../../SECURITY.md) · [MIT লাইসেন্স](../../LICENSE) · [তথ্যের উৎস](../../NOTICE.md)
