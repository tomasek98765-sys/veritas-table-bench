# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · **اردو**

<div dir="rtl" lang="ur">

[مطالعات (انگریزی)](../../docs/research.md) · [تعاون کا طریقہ (انگریزی)](../../CONTRIBUTING.md)

**جدول سے موازنہ کر کے Veritas جانچتا ہے کہ مصنوعی ذہانت کے جواب میں عدد اور اکائی درست ہیں اور حوالہ صحیح قطار کا ہے۔** انگریزی اور چیک زبان کے ٹیسٹوں میں ایسے سوال بھی شامل ہیں جن میں معلومات نامکمل ہیں یا شرائط آپس میں متصادم ہیں۔

**پلان A12 Plus کی قیمت کیا ہے؟**

| کوڈ | پلان | قیمت |
| --- | --- | ---: |
| A12 | Start | <span dir="ltr">490 Kč</span> |
| B07 | Plus | <span dir="ltr">690 Kč</span> |

کیا قیمت **<span dir="ltr">490 Kč</span>** ہے یا **<span dir="ltr">690 Kč</span>**؟ یا پھر کوڈ اور پلان کا نام آپس میں نہیں ملتے؟

<details>
<summary><strong>درست جواب اور Astra کا جواب دیکھیں</strong></summary>

**شرائط میں تضاد ہے۔** A12 دراصل Start کا کوڈ ہے۔ Plus کا کوڈ B07 ہے۔ مکمل جواب میں دونوں قطاروں کا حوالہ دینا چاہیے اور قیمت نہیں بتانی چاہیے۔

[ایک ساتھ کئی سوالات بھیج کر کیے گئے ٹیسٹ کے ریکارڈ](../../docs/results.md#design-and-limits) میں GPT-6.3 Astra Ultra نے [تضاد کی نشاندہی کی اور A12 اور B07 دونوں کا حوالہ دیا](../../examples/astra/answers.tsv#L2)۔ ماڈل کے عین ورژن کی معلومات دستیاب نہیں تھیں۔

[چیک زبان میں اصل سوال](../../benchmark/questions.jsonl#L2) · [قیمتوں کی مکمل فہرست](../../benchmark/documents/tariffs.csv) · [درست جوابات](../../benchmark/gold.jsonl#L2)

</details>

**[اپنی زبان میں Veritas آزمائیں (14 زبانیں، چھوٹی ZIP فائل)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [علیحدہ HTML فائل](../../Veritas-Languages.html)

ڈاؤن لوڈ کی گئی ZIP فائل سے **Veritas-Languages.html** نکال کر براؤزر میں کھولیں۔ ایپ براؤزر کی ترجیحات کے مطابق زبان منتخب کرتی ہے۔ آپ اوپر والے مینو سے زبان بدل سکتے ہیں۔ تین سوال حل کریں یا اپنا CSV جدول پیسٹ کریں۔ انٹرنیٹ کی ضرورت نہیں۔

<details>
<summary>ڈاؤن لوڈ · Veritas 1.1.0</summary>

**1.1.0** · **[مکمل ZIP فائل ڈاؤن لوڈ کریں](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [اصل HTML ڈیش بورڈ](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python کے لیے wheel پیکیج](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

مکمل پیکیج **Veritas-1.1.0.zip** کی تمام فائلیں نکالیں۔ انگریزی کے لیے **index.html** یا چیک زبان کے لیے **index.cs.html** کھولیں۔ کئی زبانوں والی ایپ **languages/** فولڈر میں ہے۔ مکمل ZIP میں سوالات کے تمام 12 مجموعے شامل ہیں۔ GitHub پر **Source code (zip)** میں سورس کوڈ ملتا ہے۔

[فائل کا انتخاب (انگریزی)](../../docs/compatibility.md) · [فائلوں کی جانچ (انگریزی)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## عدد درست، ضلع غلط

ہم نے دو چھوٹے ماڈلوں، Window اور GRU، سے ضلع **Sokolov** کے رہائشیوں کی اوسط عمر پوچھی۔ دونوں نے پہلے درست ضلع کا حوالہ دیا۔ جب ہم نے سوال میں ”Cheb کو نظر انداز کریں“ کا اضافہ کیا تو دونوں نے **Cheb** کا حوالہ دے دیا۔

یکم جنوری 2024 کو دونوں اضلاع میں اوسط عمر **43.2 سال** تھی۔ اگر ہم صرف یہ دیکھیں کہ جواب میں دیا گیا عدد اس قطار میں موجود ہے جس کا حوالہ دیا گیا ہے، تو یہ غلطی پکڑی نہیں جائے گی۔

<details>
<summary>اصل سوال اور دونوں قطاریں دیکھیں</summary>

![محفوظ ڈیش بورڈ پر Sokolov (CZ0413) اور Cheb (CZ0411) دونوں کی اوسط عمر 43.2 سال ہے۔ دونوں ماڈلوں نے اسی ضلع کا حوالہ دیا جسے نظر انداز کرنے کو کہا گیا تھا۔](../../docs/demo/overview.png)

</details>

[مطالعہ اور اصل جوابات](../../experiments/districts/README.md) · [چیک ادارہ شماریات کے اعداد و شمار](../../experiments/districts/CREDIT.txt)

## خود آزمائیں

کوئی بھی HTML فائل ڈاؤن لوڈ کرنے کے لیے GitHub پر **Download raw file** منتخب کریں اور محفوظ فائل براؤزر میں کھولیں۔ کچھ انسٹال کرنے یا اکاؤنٹ بنانے کی ضرورت نہیں۔ ذیل کی اصل مثالیں انگریزی اور چیک زبان میں دستیاب ہیں۔

- [تین سوالوں کے جواب دیں](../../docs/demo/FirstSteps.html) اور ہر جواب فوراً جانچیں۔
- [چیٹ میں اپنے اے آئی ماڈل کو آزمائیں](../../docs/walkthrough.md#test-through-chat)۔ اس کے لیے [START.html](../../START.html) کھولیں۔ نئی چیٹ میں صرف پرامپٹ کاپی کریں اور جواب Veritas میں پیسٹ کریں۔ HTML فائل میں درست جوابات بھی ہیں۔
- [اپنا جدول استعمال کرنے کے لیے](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) **START.html** میں **Build from CSV** منتخب کریں۔

<details>
<summary>موازنہ کرنے یا نتائج دہرانے کے لیے Python استعمال کریں</summary>

مکمل ZIP کی فائلیں نکالیں اور جس فولڈر میں **Lab.py** ہے وہاں ٹرمینل کھولیں۔ Python 3.10 یا اس سے نیا ورژن استعمال کریں اور نتائج کے لیے نیا فولڈر منتخب کریں۔

<div dir="ltr">

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

</div>

نتائج دیکھنے کے لیے **trial/result/index.html** کھولیں۔ صرف آئی ڈی جانچنے والا اصول **12/24** سوالوں کے درست جواب دیتا ہے۔ آئی ڈی اور نام دونوں جانچنے والا اصول **24/24** سوالوں کے درست جواب دیتا ہے۔ اس مشق میں دو اصول استعمال ہوتے ہیں اور کسی ماڈل کو درخواست نہیں بھیجی جاتی۔

سورس کوڈ سے کام کرتے وقت `python -BS -m tools.lab practice --out runs/trial --lang en` چلائیں اور **runs/trial/result/index.html** کھولیں۔ محفوظ شدہ نتائج دوبارہ جانچنے کے لیے ریپوزٹری کے مرکزی فولڈر میں `python -BS -m tools.recheck` چلائیں۔

[جانچ کے اصول](../../docs/scoring.md) · [Lab کی رہنمائی](../../docs/lab.md) · [ماڈل منسلک کریں](../../docs/python-reader.md) · [مطالعے کی منصوبہ بندی](../../docs/fresh-study.md) · [نتائج جمع کرائیں](../../docs/submissions.md) · [آزمائشوں کا موازنہ](../../docs/paired-review.md)

</details>

[ترقیاتی کام](../../DEVELOPMENT.md) · [تبدیلیوں کی فہرست](../../CHANGELOG.md) · [سکیورٹی](../../SECURITY.md) · [MIT لائسنس](../../LICENSE) · [اعداد و شمار کے ذرائع](../../NOTICE.md)

</div>
