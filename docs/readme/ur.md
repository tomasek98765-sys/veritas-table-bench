# Veritas Table Bench

<div dir="rtl" lang="ur">

جدول سے موازنہ کر کے Veritas جانچتا ہے کہ مصنوعی ذہانت کے جواب میں عدد اور اکائی درست ہیں اور حوالہ صحیح قطار کا ہے۔

**[آن لائن Veritas آزمائیں](https://tomasek98765-sys.github.io/veritas-table-bench/#ur)** · کچھ ڈاؤن لوڈ کیے بغیر تین سوالوں کے جواب دیں یا اپنا CSV ڈیٹا پیسٹ کریں۔

ڈیمو اور یہ رہنما 14 زبانوں میں دستیاب ہیں، جبکہ اصل ٹیسٹ کے سوالات انگریزی اور چیک زبان میں ہیں۔

<details>
<summary>🌐 اردو · زبان بدلیں</summary>

[العربية](ar.md) · [English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md)

</details>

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

<details>
<summary>ڈاؤن لوڈ</summary>

ورژن **1.7.0** · فائلیں ZIP سے نکالیں اور نیچے دی گئی فائل کھولیں۔

- [آف لائن ایپ (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-Languages-1.7.0.zip) ← **Veritas-Languages.html**
- [سوالوں کے تمام 12 مجموعے (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) ← <span dir="ltr">**index.html** (EN) · **index.cs.html** (CS)</span>

سورس کوڈ GitHub پر **Source code (zip)** میں ملتا ہے۔ [دیگر فائلیں اور چیک سم (انگریزی)](../../docs/downloads.md)

</details>

## عدد درست، ضلع غلط

یکم جنوری 2024 کو **Sokolov** اور **Cheb** دونوں اضلاع میں اوسط عمر **43.2 سال** تھی۔ ہم نے دو چھوٹے ماڈلوں سے Sokolov کے بارے میں پوچھا۔ دونوں نے ہر بار عدد اور اکائی درست بتائے۔

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/ur.svg" />
  <img src="../demo/replay/still/ur.svg" alt="ضلع Sokolov، ضلع Cheb کو چھوڑ دیں. Window + GRU → 43.2 سال · Cheb (CZ0411). عدد درست ہے، قطار غلط ہے · Sokolov (CZ0413)." />
</picture>

| مختصر سوال | دونوں کا حوالہ | اصل جوابات |
| --- | --- | --- |
| Sokolov | <span dir="ltr">Sokolov · `CZ0413`</span> | <span dir="ltr">[Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460)</span> |
| ضلع Sokolov، ضلع Cheb کو چھوڑ دیں | <span dir="ltr">**Cheb** · `CZ0411`</span> | <span dir="ltr">[Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478)</span> |

دوسرے سوال کے دونوں جوابات کو Veritas نے غلط قرار دیا۔ عدد حوالہ دی گئی قطار سے ملتا تھا، مگر سوال میں اس ضلع کو واضح طور پر خارج کیا گیا تھا۔

<details>
<summary>اصل سوال اور دونوں قطاریں دیکھیں</summary>

![محفوظ ڈیش بورڈ پر Sokolov (CZ0413) اور Cheb (CZ0411) دونوں کی اوسط عمر 43.2 سال ہے۔ دونوں ماڈلوں نے اسی ضلع کا حوالہ دیا جسے نظر انداز کرنے کو کہا گیا تھا۔](../../docs/demo/overview.png)

</details>

[ماڈلوں کے نتائج](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#ur) · [مطالعہ اور اصل جوابات](../../experiments/districts/README.md) · [چیک ادارہ شماریات کے اعداد و شمار](../../experiments/districts/CREDIT.txt)

> [چیک زبان کے سوال s09](../../experiments/constrained/README.md) میں دونوں ماڈلوں نے درست دباؤ **<span dir="ltr">99.32 kPa</span>** بتایا۔ [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) نے مطلوبہ قطار SVP-861 کی جگہ واضح طور پر خارج کی گئی قطار SVP-672 کا حوالہ دیا۔ [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) نے کسی قطار کا حوالہ نہیں دیا۔

**[اے آئی کی غلطی دیکھیں](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#ur)** · [جب آئی ڈی اور نام میں تضاد ہو](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#ur)

## اپنا اے آئی ماڈل آزمائیں

**[اپنے AI کو آزمائیں](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#ur)** · شروع میں زیادہ سے زیادہ پانچ ماڈلز کو تین سوال دیں۔ ہر ہدایت کے لیے نئی چیٹ کھولیں اور پہلا جواب جوں کا توں پیسٹ کریں۔ چارٹ کی پٹی منتخب کر کے حوالہ دی گئی قطاریں دیکھیں۔ رپورٹ HTML یا PDF میں محفوظ کریں۔

[ہدایات کا A/B موازنہ](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#ur) · [کیا ہدایت مددگار رہی؟](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#ur) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Ollama یا LM Studio کے ساتھ مقامی طور پر چلائیں (EN)](../../docs/prompt-trials.md)

[ایک ہی عدد، مختلف مقامات](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#ur) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[ایک ہی ٹیسٹ میں پانچ ماڈل دیکھیں](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#ur) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[ریکارڈ شدہ موازنہ دیکھیں](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#ur) · [اے آئی کا ایک جواب جانچیں](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#ur) · [ایک جیسے سوالات پر چار ماڈل · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[آف لائن ورژن میں چیٹ کی رہنمائی (انگریزی)](../../docs/walkthrough.md#test-through-chat) · [فائل CSV سے ٹیسٹ (انگریزی)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [ڈیمو کا سورس کوڈ](../../Veritas-Languages.html)

<details>
<summary>موازنہ کرنے یا نتائج دہرانے کے لیے Python استعمال کریں</summary>

**نمونے کے تمام 12 سوالوں کے جواب ایک ساتھ JSONL میں لوڈ کریں**

1. ڈیمو میں **جدول** ← **صرف انٹرفیس کی زبان** ← **سوال تیار کریں** منتخب کریں۔ نمونے کے جدول سے 12 سوال بنتے ہیں۔ شروع میں دو اصولوں کے اسکور نظر آتے ہیں۔
2. حصہ **درخواست کا پیش منظر** کھولیں۔ ہر پرامپٹ کو جدول سمیت ایک الگ نئی چیٹ میں پیسٹ کریں۔ ہر چیٹ کا پہلا جواب بغیر ترمیم کے محفوظ کریں۔
3. حصہ **آپ کے جوابات** میں JSONL کی تمام 12 سطریں **سیٹ A** میں پیسٹ کریں اور **جانچ کریں** منتخب کریں۔

مکمل ZIP کی فائلیں نکالیں اور جس فولڈر میں **Lab.py** ہے وہاں ٹرمینل کھولیں۔ Python 3.10 یا اس سے نیا ورژن استعمال کریں اور نتائج کے لیے نیا فولڈر منتخب کریں۔

<div dir="ltr">

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

</div>

نتائج دیکھنے کے لیے **trial/result/index.html** کھولیں۔ صرف آئی ڈی جانچنے والا اصول **12/24** سوالوں کے درست جواب دیتا ہے۔ آئی ڈی اور نام دونوں جانچنے والا اصول **24/24** سوالوں کے درست جواب دیتا ہے۔ اس مشق میں دو اصول استعمال ہوتے ہیں اور کسی ماڈل کو درخواست نہیں بھیجی جاتی۔

سورس کوڈ سے کام کرتے وقت `python -BS -m tools.lab practice --out runs/trial --lang en` چلائیں اور **runs/trial/result/index.html** کھولیں۔ محفوظ شدہ نتائج دوبارہ جانچنے کے لیے ریپوزٹری کے مرکزی فولڈر میں `python -BS -m tools.recheck` چلائیں۔

> ایک [الگ ٹیسٹ میں Qwen3-1.7B (انگریزی)](../../experiments/gguf/corrections.md) نے **B06** کی درست قدر <span dir="ltr">**−0.120 m**</span> لکھی۔ آخر میں ایک اضافی علامتِ اقتباس کی وجہ سے JSON درست نہیں رہا اور Veritas نے حوالے کی جانچ سے پہلے ہی جواب مسترد کر دیا۔

[جانچ کے اصول](../../docs/scoring.md) · [Lab کی رہنمائی](../../docs/lab.md) · [ماڈل منسلک کریں](../../docs/python-reader.md) · [مطالعے کی منصوبہ بندی](../../docs/fresh-study.md) · [نتائج جمع کرائیں](../../docs/submissions.md) · [آزمائشوں کا موازنہ](../../docs/paired-review.md) · [Python کے لیے wheel پیکیج](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/veritas_table_bench-1.7.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/SHA256SUMS) · [فائل START.html کا سورس کوڈ](../../START.html)

</details>

[مطالعات (انگریزی)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#ur) · [تعاون کا طریقہ (انگریزی)](../../CONTRIBUTING.md)

[ترقیاتی کام](../../DEVELOPMENT.md) · [تبدیلیوں کی فہرست](../../CHANGELOG.md) · [سکیورٹی](../../SECURITY.md) · [MIT لائسنس](../../LICENSE) · [اعداد و شمار کے ذرائع](../../NOTICE.md)

</div>
