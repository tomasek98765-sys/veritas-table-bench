# Veritas Table Bench

Veritas сверяет ответ ИИ с таблицей. Он проверяет число, единицу измерения и конкретную строку, на которую ссылается модель.

**[Попробовать Veritas онлайн](https://tomasek98765-sys.github.io/veritas-table-bench/#ru)** · Ответьте на три вопроса или вставьте свой CSV. Скачивать ничего не нужно.

Демоверсия и это руководство доступны на 14 языках, а исходные вопросы тестов составлены на английском и чешском.

<details>
<summary>🌐 Русский · Сменить язык</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**Сколько стоит A12 Plus?**

| Код | Тариф | Цена |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

**490 Kč** или **690 Kč**? А может, код и название противоречат друг другу?

<details>
<summary><strong>Посмотреть решение и ответ Astra</strong></summary>

**В условии противоречие.** Код A12 относится к тарифу Start. У тарифа Plus код B07. В полном ответе нужно сослаться на обе строки и не указывать цену.

В [сохранённом тесте с пакетной подачей вопросов](../../docs/results.md#design-and-limits) GPT-6.3 Astra Ultra [отметила противоречие и сослалась на A12 и B07](../../examples/astra/answers.tsv#L2). Точная версия модели была неизвестна.

[Исходный вопрос на чешском](../../benchmark/questions.jsonl#L2) · [Все тарифы](../../benchmark/documents/tariffs.csv) · [Ключ с ответами](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Скачать</summary>

Veritas **1.9.0** · Распакуйте ZIP-архив и откройте указанный файл.

- [Приложение для работы офлайн (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [Все 12 наборов вопросов (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

Архив **Source code (zip)** на GitHub содержит исходный код. [Другие файлы и контрольные суммы (EN)](../../docs/downloads.md)

</details>

## Верное число, неверный район

На 1 января 2024 года средний возраст жителей округов **Sokolov** и **Cheb** был одинаковым и составлял **43,2 года**. Мы спросили две небольшие модели об округе Sokolov. Обе каждый раз верно указали число и единицу измерения.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/ru.svg" />
  <img src="../demo/replay/still/ru.svg" alt="Sokolov, исключи Cheb. Window + GRU → 43,2 года · Cheb (CZ0411). Число верное, строка неверная · Sokolov (CZ0413)." />
</picture>

| Запрос вкратце | Строка у обеих моделей | Первые ответы |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, исключи Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas отклонил оба ответа на второй вопрос. Число совпало со значением в указанной строке, но в вопросе этот округ был явно исключён.

<details>
<summary>Посмотреть исходный вопрос и обе строки</summary>

![Сохранённая панель с данными по районам Sokolov (CZ0413) и Cheb (CZ0411). В обеих строках указан возраст 43,2 года. Обе модели сослались на исключённый район.](../../docs/demo/overview.png)

</details>

[Результаты моделей](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#ru) · [Исследование и исходные ответы](../../experiments/districts/README.md) · [Данные Чешского статистического управления](../../experiments/districts/CREDIT.txt)

> В [чешском вопросе s09](../../experiments/constrained/README.md) обе модели верно указали **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) сослалась на явно исключённую строку SVP-672 вместо запрошенной SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) не указала ни одной строки.

**[Посмотреть ошибку ИИ](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#ru)** · [Когда код и название противоречат друг другу](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#ru)

## Проверьте свою ИИ-модель

**[Проверьте свой ИИ](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#ru)** · Начните с трёх вопросов для одной или нескольких моделей, максимум пяти. Откройте новый чат для каждого задания и вставьте первый ответ без изменений. Нажмите на полосу диаграммы, чтобы проверить указанные строки. Сохраните отчёт в HTML или PDF.

[Сравнить инструкции A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#ru) · [Помогла ли инструкция?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#ru) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Запустить локально через Ollama или LM Studio (EN)](../../docs/prompt-trials.md)

[Одинаковые числа, разные города](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#ru) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Посмотреть пять моделей в одном тесте](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#ru) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Открыть записанное сравнение](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#ru) · [Проверить один ответ ИИ](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#ru) · [Четыре модели, одни и те же вопросы · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Работа с чатом в офлайн-версии (EN)](../../docs/walkthrough.md#test-through-chat) · [Тест по CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Исходный код демоверсии](../../Veritas-Languages.html)

<details>
<summary>Провести сравнение в Python или воспроизвести результаты</summary>

**Чтобы загрузить ответы на все 12 примеров в формате JSONL**

1. В демоверсии выберите **Таблица** → **Только язык интерфейса** → **Подготовить вопросы**. По образцу таблицы приложение составит 12 вопросов. Первые оценки показывают, как справились два правила.
2. Откройте раздел «**Просмотреть запрос**». Скопируйте каждый запрос вместе с таблицей в отдельный новый чат. Сохраните первый ответ из каждого чата без изменений.
3. В разделе «**Свои ответы**» вставьте все 12 строк JSONL в поле «**Набор A**» и выберите «**Оценить**».

Распакуйте полный архив и откройте терминал в папке с **Lab.py**. Используйте Python 3.10 или новее и укажите новую папку для результатов.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Откройте **trial/result/index.html**. Правило, проверяющее только идентификатор, даёт **12/24** верных ответов. Правило, проверяющее идентификатор и название, даёт **24/24**. В упражнении сравниваются два правила без обращения к моделям.

При работе с исходным кодом выполните `python -BS -m tools.lab practice --out runs/trial --lang en` и откройте **runs/trial/result/index.html**. Чтобы перепроверить сохранённые результаты, выполните `python -BS -m tools.recheck` из корня репозитория.

> В [отдельном тесте Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md) значение для **B06** было верным (**−0,120 м**). Из-за лишней кавычки JSON оказался некорректным, поэтому Veritas остановился до проверки ссылки на строку.

[Оценка](../../docs/scoring.md) · [Руководство по Lab](../../docs/lab.md) · [Подключение модели](../../docs/python-reader.md) · [Планирование исследования](../../docs/fresh-study.md) · [Отправка результатов](../../docs/submissions.md) · [Сравнение запусков](../../docs/paired-review.md) · [Пакет wheel для Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [Исходный код START.html](../../START.html)

</details>

[Исследования (англ.)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#ru) · [Как участвовать (англ.)](../../CONTRIBUTING.md)

[Разработка](../../DEVELOPMENT.md) · [Изменения](../../CHANGELOG.md) · [Безопасность](../../SECURITY.md) · [Лицензия MIT](../../LICENSE) · [Источники данных](../../NOTICE.md)
