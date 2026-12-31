# Veritas Table Bench

<div dir="rtl" lang="ar">

يقارن Veritas إجابة الذكاء الاصطناعي بالجدول ليتحقق من صحة الرقم والوحدة والصف الذي استشهدت به الإجابة.

**[جرّب Veritas عبر الإنترنت](https://tomasek98765-sys.github.io/veritas-table-bench/#ar)** · أجب عن ثلاثة أسئلة أو الصق بياناتك بصيغة CSV دون تنزيل أي ملف.

يتوفر العرض التجريبي وهذا الدليل بـ 14 لغة، وأسئلة الاختبار الأصلية بالإنجليزية والتشيكية.

<details>
<summary>🌐 العربية · تغيير اللغة</summary>

[اردو](ur.md) · [English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md)

</details>

**كم يبلغ سعر باقة A12 Plus؟**

| الرمز | الباقة | السعر |
| --- | --- | ---: |
| A12 | Start | <span dir="ltr">490 Kč</span> |
| B07 | Plus | <span dir="ltr">690 Kč</span> |

هل السعر **<span dir="ltr">490 Kč</span>** أم **<span dir="ltr">690 Kč</span>**؟ أم أن رمز الباقة لا يتوافق مع اسمها؟

<details>
<summary><strong>عرض الحل وإجابة Astra</strong></summary>

**هناك تعارض.** الرمز A12 يخص باقة Start، بينما رمز باقة Plus هو B07. الإجابة المكتملة تشير إلى الصفين معًا من دون تحديد سعر.

في [اختبار موثّق أُرسلت فيه الأسئلة على دفعات](../../docs/results.md#design-and-limits)، [رصد نموذج GPT-6.3 Astra Ultra التعارض واستشهد بالصفين A12 وB07](../../examples/astra/answers.tsv#L2). لم تتوفر معلومات عن الإصدار الدقيق للنموذج.

[السؤال الأصلي بالتشيكية](../../benchmark/questions.jsonl#L2) · [قائمة الأسعار الكاملة](../../benchmark/documents/tariffs.csv) · [الإجابات المرجعية](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>التنزيلات</summary>

الإصدار **1.9.0** من Veritas · فكّ ضغط ملف ZIP ثم افتح الملف المحدد أدناه.

- [التطبيق دون اتصال (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) ← **Veritas-Languages.html**
- [مجموعات الأسئلة الـ 12 (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) ← <span dir="ltr">**index.html** (EN) · **index.cs.html** (CS)</span>

يوفّر GitHub ملفات الشيفرة المصدرية تحت اسم **Source code (zip)**. [ملفات أخرى وقيم التحقق (بالإنجليزية)](../../docs/downloads.md)

</details>

## الرقم صحيح والمنطقة خاطئة

في 1 يناير 2024 بلغ متوسط العمر **43.2 سنة** في كل من **Sokolov** و**Cheb**. سألنا نموذجين صغيرين عن Sokolov، فأعطى كلاهما الرقم والوحدة الصحيحين في كل مرة.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/ar.svg" />
  <img src="../demo/replay/still/ar.svg" alt="عن Sokolov مع استبعاد Cheb. Window + GRU → 43.2 سنة · Cheb (CZ0411). الرقم صحيح والصف خاطئ · Sokolov (CZ0413)." />
</picture>

| السؤال باختصار | الصف الذي استشهد به النموذجان | الإجابات الأصلية |
| --- | --- | --- |
| Sokolov | <span dir="ltr">Sokolov · `CZ0413`</span> | <span dir="ltr">[Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460)</span> |
| عن Sokolov مع استبعاد Cheb | <span dir="ltr">**Cheb** · `CZ0411`</span> | <span dir="ltr">[Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478)</span> |

عدّ Veritas الإجابتين عن السؤال الثاني خاطئتين. فالرقم يطابق الصف المذكور، لكن السؤال استبعد تلك المنطقة صراحةً.

<details>
<summary>عرض السؤال الأصلي والصفين</summary>

![لوحة النتائج المحفوظة تعرض متوسط عمر قدره 43.2 سنة في كل من Sokolov (CZ0413) وCheb (CZ0411). استشهد النموذجان بالمنطقة المستبعدة.](../../docs/demo/overview.png)

</details>

[نتائج النماذج](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#ar) · [الدراسة والإجابات الأصلية](../../experiments/districts/README.md) · [بيانات مكتب الإحصاء التشيكي](../../experiments/districts/CREDIT.txt)

> في [السؤال التشيكي s09](../../experiments/constrained/README.md) أعطى النموذجان الضغط الصحيح **<span dir="ltr">99.32 kPa</span>**. استشهد [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) بالصف المستبعد صراحةً SVP-672 بدلًا من الصف المطلوب SVP-861. ولم يستشهد [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) بأي صف.

**[شاهد خطأ الذكاء الاصطناعي](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#ar)** · [عندما يتعارض المعرّف والاسم](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#ar)

## اختبر نموذج الذكاء الاصطناعي الذي تستخدمه

**[اختبر نموذج الذكاء الاصطناعي لديك](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#ar)** · ابدأ بثلاثة أسئلة لما يصل إلى خمسة نماذج. افتح محادثة جديدة لكل طلب والصق الإجابة الأولى كما هي. اضغط على أحد أشرطة الرسم للتحقق من الصفوف المذكورة. احفظ التقرير بصيغة HTML أو PDF.

[مقارنة التعليمات A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#ar) · [هل أفادت التعليمات؟](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#ar) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [التشغيل محليًا عبر Ollama أو LM Studio (EN)](../../docs/prompt-trials.md)

[العدد واحد والأماكن مختلفة](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#ar) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[عرض خمسة نماذج في الاختبار نفسه](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#ar) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[استعراض مقارنة مسجلة](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#ar) · [تحقق من إجابة واحدة للذكاء الاصطناعي](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#ar) · [أربعة نماذج تجيب عن الأسئلة نفسها · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[دليل المحادثة في النسخة المحلية (بالإنجليزية)](../../docs/walkthrough.md#test-through-chat) · [اختبار ملف CSV (بالإنجليزية)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [الشيفرة المصدرية للعرض التجريبي](../../Veritas-Languages.html)

<details>
<summary>إجراء مقارنة باستخدام Python أو إعادة إنتاج النتائج</summary>

**لاستيراد إجابات الأسئلة النموذجية الاثني عشر دفعة واحدة بصيغة JSONL**

1. في العرض التجريبي، اختر **الجدول** ← **لغة الواجهة فقط** ← **تحضير الأسئلة**. ينتج عن الجدول النموذجي 12 سؤالًا. تعرض النتائج الأولى أداء قاعدتين.
2. افتح **معاينة الطلب**. انسخ كل طلب مع الجدول إلى محادثة جديدة مستقلة واحتفظ بأول إجابة دون تعديل.
3. في قسم **إجاباتك**، الصق أسطر JSONL الاثني عشر في حقل **المجموعة A** ثم اختر **تقييم**.

بعد فك ضغط الملف الكامل، افتح الطرفية في المجلد الذي يحتوي على **Lab.py**. استخدم Python 3.10 أو إصدارًا أحدث وحدد مجلدًا جديدًا للنتائج.

<div dir="ltr">

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

</div>

افتح **trial/result/index.html**. حققت القاعدة التي تتحقق من المعرّف وحده **12/24** إجابة صحيحة، وحققت القاعدة التي تتحقق من المعرّف والاسم معًا **24/24**. يستخدم التمرين قاعدتين ولا يرسل طلبات إلى أي نموذج.

للعمل من الشيفرة المصدرية شغّل `python -BS -m tools.lab practice --out runs/trial --lang en` وافتح **runs/trial/result/index.html**. لإعادة التحقق من النتائج المحفوظة شغّل `python -BS -m tools.recheck` من المجلد الرئيسي للمستودع.

> في [اختبار منفصل لنموذج Qwen3-1.7B (بالإنجليزية)](../../experiments/gguf/corrections.md) كانت قيمة **B06** صحيحة (<span dir="ltr">**−0.120 m**</span>). أفسدت علامة اقتباس زائدة صيغة JSON، فتوقف Veritas قبل تقييم الاستشهاد.

[معايير التقييم](../../docs/scoring.md) · [دليل Lab](../../docs/lab.md) · [ربط نموذج](../../docs/python-reader.md) · [التخطيط لدراسة](../../docs/fresh-study.md) · [تقديم النتائج](../../docs/submissions.md) · [مقارنة التجارب](../../docs/paired-review.md) · [حزمة wheel للغة Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [الشيفرة المصدرية لملف START.html](../../START.html)

</details>

[الدراسات بالإنجليزية](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#ar) · [كيفية المساهمة بالإنجليزية](../../CONTRIBUTING.md)

[التطوير](../../DEVELOPMENT.md) · [سجل التغييرات](../../CHANGELOG.md) · [الأمان](../../SECURITY.md) · [رخصة MIT](../../LICENSE) · [مصادر البيانات](../../NOTICE.md)

</div>
