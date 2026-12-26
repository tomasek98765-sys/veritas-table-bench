# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · **العربية** · [اردو](ur.md)

<div dir="rtl" lang="ar">

[الدراسات بالإنجليزية](../../docs/research.md) · [كيفية المساهمة بالإنجليزية](../../CONTRIBUTING.md)

**يقارن Veritas إجابة الذكاء الاصطناعي بالجدول ليتحقق من صحة الرقم والوحدة والصف الذي استشهدت به الإجابة.** تشمل الاختبارات بالإنجليزية والتشيكية حالات تتعارض فيها الشروط أو تنقص فيها البيانات.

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

**[جرّب Veritas بإحدى اللغات الـ 14 (ملف ZIP صغير)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [ملف HTML مستقل](../../Veritas-Languages.html)

فكّ ضغط الملف وافتح **Veritas-Languages.html** في المتصفح. يختار التطبيق اللغة حسب تفضيلات المتصفح ويمكنك تغييرها من القائمة العلوية. جرّب الأسئلة الثلاثة أو الصق جدولك بصيغة CSV. يعمل التطبيق دون اتصال بالإنترنت.

<details>
<summary>التنزيلات · Veritas 1.1.0</summary>

**1.1.0** · **[تنزيل ملف ZIP الكامل](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [لوحة النتائج الأصلية بصيغة HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [حزمة wheel للغة Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

فكّ ضغط **Veritas-1.1.0.zip** وافتح **index.html** للإنجليزية أو **index.cs.html** للتشيكية. ستجد التطبيق متعدد اللغات في مجلد **languages/**. يضم الملف الكامل مجموعات الأسئلة الاثنتي عشرة. يوفّر GitHub ملفات الشيفرة المصدرية تحت اسم **Source code (zip)**.

[اختيار الملف بالإنجليزية](../../docs/compatibility.md) · [التحقق من الملفات بالإنجليزية](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## الرقم صحيح والمنطقة خاطئة

سألنا نموذجين صغيرين، Window وGRU، عن متوسط عمر سكان منطقة **Sokolov**. استشهد كلاهما في البداية بالصف الصحيح. وعندما أضفنا إلى السؤال عبارة «تجاهل Cheb»، استشهد كلاهما بصف **Cheb**.

في 1 يناير 2024 كان متوسط العمر في المنطقتين **43.2 سنة**. لو اكتفينا بمطابقة الرقم مع الصف المذكور في الإجابة لفاتنا الخطأ.

<details>
<summary>عرض السؤال الأصلي والصفين</summary>

![لوحة النتائج المحفوظة تعرض متوسط عمر قدره 43.2 سنة في كل من Sokolov (CZ0413) وCheb (CZ0411). استشهد النموذجان بالمنطقة المستبعدة.](../../docs/demo/overview.png)

</details>

[الدراسة والإجابات الأصلية](../../experiments/districts/README.md) · [بيانات مكتب الإحصاء التشيكي](../../experiments/districts/CREDIT.txt)

## جرّب بنفسك

لتنزيل ملفات HTML من GitHub اختر **Download raw file** ثم افتح الملف المحفوظ في متصفحك. لا تحتاج إلى تثبيت برنامج أو إنشاء حساب. الأمثلة الأصلية التالية متاحة بالإنجليزية والتشيكية.

- [أجب عن ثلاثة أسئلة](../../docs/demo/FirstSteps.html) وتحقق من كل إجابة فورًا.
- [اختبر الذكاء الاصطناعي في محادثة](../../docs/walkthrough.md#test-through-chat) باستخدام [START.html](../../START.html). انسخ نص الطلب وحده إلى محادثة جديدة ثم الصق الرد في Veritas. يتضمن ملف HTML الإجابات الصحيحة أيضًا.
- [استخدم جدولك الخاص](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) باختيار **Build from CSV** في **START.html**.

<details>
<summary>إجراء مقارنة باستخدام Python أو إعادة إنتاج النتائج</summary>

بعد فك ضغط الملف الكامل، افتح الطرفية في المجلد الذي يحتوي على **Lab.py**. استخدم Python 3.10 أو إصدارًا أحدث وحدد مجلدًا جديدًا للنتائج.

<div dir="ltr">

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

</div>

افتح **trial/result/index.html**. حققت القاعدة التي تتحقق من المعرّف وحده **12/24** إجابة صحيحة، وحققت القاعدة التي تتحقق من المعرّف والاسم معًا **24/24**. يستخدم التمرين قاعدتين ولا يرسل طلبات إلى أي نموذج.

للعمل من الشيفرة المصدرية شغّل `python -BS -m tools.lab practice --out runs/trial --lang en` وافتح **runs/trial/result/index.html**. لإعادة التحقق من النتائج المحفوظة شغّل `python -BS -m tools.recheck` من المجلد الرئيسي للمستودع.

[معايير التقييم](../../docs/scoring.md) · [دليل Lab](../../docs/lab.md) · [ربط نموذج](../../docs/python-reader.md) · [التخطيط لدراسة](../../docs/fresh-study.md) · [تقديم النتائج](../../docs/submissions.md) · [مقارنة التجارب](../../docs/paired-review.md)

</details>

[التطوير](../../DEVELOPMENT.md) · [سجل التغييرات](../../CHANGELOG.md) · [الأمان](../../SECURITY.md) · [رخصة MIT](../../LICENSE) · [مصادر البيانات](../../NOTICE.md)

</div>
