# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · **বাংলা** · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[গবেষণা (ইংরেজি)](../../docs/research.md) · [অবদান রাখার নিয়ম (ইংরেজি)](../../CONTRIBUTING.md)

**Veritas টেবিলের সঙ্গে এআইয়ের উত্তর মিলিয়ে দেখে। সংখ্যাটি ঠিক কি না, এককটি ঠিক কি না এবং উত্তরে সঠিক সারির উল্লেখ আছে কি না, সবই যাচাই করে।** ইংরেজি ও চেক ভাষার পরীক্ষায় পরস্পরবিরোধী শর্ত ও অসম্পূর্ণ তথ্য নিয়েও প্রশ্ন আছে।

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

**[১৪টি ভাষায় Veritas ব্যবহার করে দেখুন (ছোট ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [আলাদা HTML ফাইল](../../Veritas-Languages.html)

ZIP ফাইলটি আনজিপ করে ব্রাউজারে **Veritas-Languages.html** খুলুন। ব্রাউজারের পছন্দ অনুযায়ী অ্যাপ ভাষা বেছে নেয়। ওপরের মেনু থেকে ভাষা বদলাতে পারবেন। তিনটি প্রশ্নের উত্তর দিন অথবা নিজের CSV টেবিল পেস্ট করুন। ইন্টারনেট সংযোগের প্রয়োজন নেই।

<details>
<summary>ডাউনলোড · Veritas 1.1.0</summary>

**1.1.0** · **[সম্পূর্ণ ZIP ডাউনলোড করুন](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [মূল HTML ড্যাশবোর্ড](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python-এর wheel প্যাকেজ](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

**Veritas-1.1.0.zip** আনজিপ করুন। ইংরেজির জন্য **index.html** আর চেক ভাষার জন্য **index.cs.html** খুলুন। বহুভাষিক অ্যাপটি **languages/** ফোল্ডারে আছে। সম্পূর্ণ ZIP-এ ১২টি প্রশ্নসেটের সবগুলোই আছে। GitHub-এর **Source code (zip)** ফাইলে সোর্স কোড পাবেন।

[কোন ফাইলটি বেছে নেবেন (ইংরেজি)](../../docs/compatibility.md) · [ফাইল যাচাই (ইংরেজি)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## সংখ্যা ঠিক, জেলা ভুল

আমরা Window ও GRU নামের দুটি ছোট মডেলকে **Sokolov** জেলার বাসিন্দাদের গড় বয়স জিজ্ঞেস করেছিলাম। দুটি মডেলই সঠিক জেলার সারি উল্লেখ করেছিল। প্রশ্নে “Cheb বাদ দিন” যোগ করার পর দুটিই **Cheb** জেলার সারি উল্লেখ করল।

২০২৪ সালের ১ জানুয়ারি দুটি জেলারই গড় বয়স ছিল **৪৩.২ বছর**। উত্তরের সংখ্যাটি উল্লিখিত সারিতে আছে কি না, শুধু সেটুকু যাচাই করলে ভুলটি ধরা পড়বে না।

<details>
<summary>মূল প্রশ্ন ও দুটি সারি দেখুন</summary>

![সংরক্ষিত ড্যাশবোর্ডে Sokolov (CZ0413) ও Cheb (CZ0411) দুটিরই গড় বয়স ৪৩.২ বছর। যে জেলাটি বাদ দিতে বলা হয়েছিল, দুটি মডেলই সেটি উল্লেখ করেছে।](../../docs/demo/overview.png)

</details>

[গবেষণা ও মূল উত্তর](../../experiments/districts/README.md) · [চেক পরিসংখ্যান দপ্তরের তথ্য](../../experiments/districts/CREDIT.txt)

## নিজে চেষ্টা করুন

GitHub-এ HTML ফাইলের জন্য **Download raw file** নির্বাচন করুন। সংরক্ষিত ফাইলটি ব্রাউজারে খুলুন। কিছু ইনস্টল করতে বা অ্যাকাউন্ট খুলতে হবে না। নিচের মূল উদাহরণগুলো ইংরেজি ও চেক ভাষায় রয়েছে।

- [তিনটি প্রশ্নের উত্তর দিন](../../docs/demo/FirstSteps.html) এবং প্রতিটি উত্তর সঙ্গে সঙ্গে যাচাই করুন।
- [START.html](../../START.html) ব্যবহার করে [চ্যাটে আপনার এআই পরীক্ষা করুন](../../docs/walkthrough.md#test-through-chat)। নতুন চ্যাটে শুধু প্রম্পটটি কপি করুন, তারপর উত্তরটি Veritas-এ পেস্ট করুন। HTML ফাইলে সঠিক উত্তরও রয়েছে।
- [নিজের টেবিল ব্যবহার করতে](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) **START.html** থেকে **Build from CSV** বেছে নিন।

<details>
<summary>Python দিয়ে তুলনা করুন বা ফলাফল পুনরায় যাচাই করুন</summary>

সম্পূর্ণ ZIP আনজিপ করে **Lab.py** যে ফোল্ডারে আছে সেখানে টার্মিনাল খুলুন। Python 3.10 বা তার পরের সংস্করণ ব্যবহার করুন এবং ফলাফল রাখার জন্য নতুন ফোল্ডার বেছে নিন।

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** খুলুন। যে নিয়মটি শুধু আইডি যাচাই করে সেটি **12/24** প্রশ্নের সঠিক উত্তর দেয়। আইডি ও নাম দুটোই যাচাই করলে সঠিক হয় **24/24**। এই অনুশীলনে দুটি নিয়ম ব্যবহার করা হয়। কোনো মডেলকে অনুরোধ পাঠানো হয় না।

সোর্স কোড থেকে চালালে `python -BS -m tools.lab practice --out runs/trial --lang en` ব্যবহার করুন এবং **runs/trial/result/index.html** খুলুন। সংরক্ষিত ফলাফল আবার যাচাই করতে রিপোজিটরির মূল ফোল্ডারে `python -BS -m tools.recheck` চালান।

[মূল্যায়ন](../../docs/scoring.md) · [Lab নির্দেশিকা](../../docs/lab.md) · [মডেল যুক্ত করুন](../../docs/python-reader.md) · [গবেষণার পরিকল্পনা](../../docs/fresh-study.md) · [ফলাফল জমা দিন](../../docs/submissions.md) · [পরীক্ষার ফলাফল তুলনা করুন](../../docs/paired-review.md)

</details>

[উন্নয়ন](../../DEVELOPMENT.md) · [পরিবর্তন](../../CHANGELOG.md) · [নিরাপত্তা](../../SECURITY.md) · [MIT লাইসেন্স](../../LICENSE) · [তথ্যের উৎস](../../NOTICE.md)
