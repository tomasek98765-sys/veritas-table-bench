# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · **Русский** · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[Исследования (англ.)](../../docs/research.md) · [Как участвовать (англ.)](../../CONTRIBUTING.md)

**Veritas сверяет ответ ИИ с таблицей. Он проверяет число, единицу измерения и конкретную строку, на которую ссылается модель.** В тестах на чешском и английском языках встречаются противоречия и пропущенные данные.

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

**[Попробовать Veritas на 14 языках (небольшой ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Отдельный HTML-файл](../../Veritas-Languages.html)

Распакуйте ZIP и откройте **Veritas-Languages.html** в браузере. Приложение выберет язык по настройкам браузера. Изменить его можно в верхнем меню. Попробуйте ответить на три вопроса или вставьте свою CSV-таблицу. Подключение к интернету не требуется.

<details>
<summary>Скачать · Veritas 1.1.0</summary>

**1.1.0** · **[Полный ZIP-архив](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Классическая панель в HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Пакет wheel для Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Распакуйте **Veritas-1.1.0.zip**. Откройте **index.html** для английской версии или **index.cs.html** для чешской. Многоязычное приложение находится в папке **languages/**. В полный архив входят все 12 наборов вопросов. Архив **Source code (zip)** на GitHub содержит исходный код.

[Как выбрать файл (англ.)](../../docs/compatibility.md) · [Как проверить файлы (англ.)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Верное число, неверный район

Мы спросили две небольшие модели, Window и GRU, о среднем возрасте жителей района **Sokolov**. Обе сослались на правильный район. Когда мы добавили к вопросу «Не учитывай Cheb», обе модели сослались на **Cheb**.

На 1 января 2024 года средний возраст в обоих районах составлял **43,2 года**. Если просто сверить число с указанной в ответе строкой, ошибка останется незамеченной.

<details>
<summary>Посмотреть исходный вопрос и обе строки</summary>

![Сохранённая панель с данными по районам Sokolov (CZ0413) и Cheb (CZ0411). В обеих строках указан возраст 43,2 года. Обе модели сослались на исключённый район.](../../docs/demo/overview.png)

</details>

[Исследование и исходные ответы](../../experiments/districts/README.md) · [Данные Чешского статистического управления](../../experiments/districts/CREDIT.txt)

## Попробуйте сами

Для HTML-файлов на GitHub выберите **Download raw file** и откройте сохранённый файл в браузере. Устанавливать приложения и создавать учётную запись не нужно. Исходные примеры ниже доступны на английском и чешском языках.

- [Ответьте на три вопроса](../../docs/demo/FirstSteps.html) и сразу проверьте каждый ответ.
- [Протестируйте ИИ в чате](../../docs/walkthrough.md#test-through-chat) с помощью [START.html](../../START.html). Скопируйте в новый чат только задание и вставьте ответ в Veritas. В HTML-файле есть и правильные ответы.
- [Используйте свою таблицу](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser), выбрав **Build from CSV** в **START.html**.

<details>
<summary>Провести сравнение в Python или воспроизвести результаты</summary>

Распакуйте полный архив и откройте терминал в папке с **Lab.py**. Используйте Python 3.10 или новее и укажите новую папку для результатов.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Откройте **trial/result/index.html**. Правило, проверяющее только идентификатор, даёт **12/24** верных ответов. Правило, проверяющее идентификатор и название, даёт **24/24**. В упражнении сравниваются два правила без обращения к моделям.

При работе с исходным кодом выполните `python -BS -m tools.lab practice --out runs/trial --lang en` и откройте **runs/trial/result/index.html**. Чтобы перепроверить сохранённые результаты, выполните `python -BS -m tools.recheck` из корня репозитория.

[Оценка](../../docs/scoring.md) · [Руководство по Lab](../../docs/lab.md) · [Подключение модели](../../docs/python-reader.md) · [Планирование исследования](../../docs/fresh-study.md) · [Отправка результатов](../../docs/submissions.md) · [Сравнение запусков](../../docs/paired-review.md)

</details>

[Разработка](../../DEVELOPMENT.md) · [Изменения](../../CHANGELOG.md) · [Безопасность](../../SECURITY.md) · [Лицензия MIT](../../LICENSE) · [Источники данных](../../NOTICE.md)
