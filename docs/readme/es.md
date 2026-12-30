# Veritas Table Bench

Veritas contrasta las respuestas de una IA con una tabla. Comprueba la cifra, la unidad y la fila exacta que cita la respuesta.

**[Probar Veritas en línea](https://tomasek98765-sys.github.io/veritas-table-bench/#es)** · Responde tres preguntas o pega tu propio CSV sin descargar nada.

La demo y esta guía están disponibles en 14 idiomas y las preguntas de las pruebas originales están en inglés y checo.

<details>
<summary>🌐 Español · Cambiar de idioma</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**¿Cuánto cuesta A12 Plus?**

| Código | Plan | Precio |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

¿Son **490 Kč**, **690 Kč** o hay una contradicción entre el código y el nombre del plan?

<details>
<summary><strong>Ver la solución y la respuesta de Astra</strong></summary>

**El código y el nombre se contradicen.** A12 corresponde a Start. El código de Plus es B07. La respuesta completa cita ambas filas sin dar un precio.

En una [prueba por lotes que quedó registrada](../../docs/results.md#design-and-limits), GPT-6.3 Astra Ultra [identificó la contradicción y citó A12 y B07](../../examples/astra/answers.tsv#L2). No se disponía de la versión exacta del modelo.

[Pregunta original en checo](../../benchmark/questions.jsonl#L2) · [Tarifas completas](../../benchmark/documents/tariffs.csv) · [Soluciones](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Descargas</summary>

Veritas **1.7.0** · Descomprime el ZIP y abre el archivo indicado.

- [Aplicación sin conexión (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-Languages-1.7.0.zip) → **Veritas-Languages.html**
- [Las 12 series de preguntas (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub ofrece los archivos fuente en **Source code (zip)**. [Otros archivos y sumas de verificación (EN)](../../docs/downloads.md)

</details>

## Cifra correcta, distrito equivocado

El 1 de enero de 2024 la edad media era de **43,2 años** tanto en **Sokolov** como en **Cheb**. Preguntamos por Sokolov a dos modelos pequeños. Ambos acertaron siempre en la cifra y la unidad.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/es.svg" />
  <img src="../demo/replay/still/es.svg" alt="Sokolov, omite Cheb. Window + GRU → 43,2 años · Cheb (CZ0411). Número correcto, fila equivocada · Sokolov (CZ0413)." />
</picture>

| Pregunta abreviada | Fila que ambos citaron | Respuestas originales |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, omite Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas marcó como incorrectas las dos respuestas a la segunda pregunta. La cifra coincidía con la fila citada, pero la pregunta excluía expresamente ese distrito.

<details>
<summary>Ver la pregunta original y las dos filas</summary>

![Panel archivado de Sokolov (CZ0413) y Cheb (CZ0411). En ambos distritos figuran 43,2 años. Los dos modelos citaron el distrito excluido.](../../docs/demo/overview.png)

</details>

[Resultados de los modelos](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#es) · [Estudio y respuestas originales](../../experiments/districts/README.md) · [Datos de la Oficina Checa de Estadística](../../experiments/districts/CREDIT.txt)

> En la [pregunta s09 en checo](../../experiments/constrained/README.md), ambos modelos acertaron la presión de **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) citó la fila SVP-672, expresamente excluida, en lugar de la solicitada SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) no citó ninguna fila.

**[Ver el error de la IA](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#es)** · [Cuando el ID y el nombre no coinciden](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#es)

## Pon a prueba tu IA

**[Pon a prueba tu IA](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#es)** · Empieza con tres preguntas para un máximo de cinco modelos. Abre un chat nuevo por instrucción y pega la primera respuesta sin cambios. Pulsa una barra para revisar las filas citadas. Guarda el informe como HTML o PDF.

[Comparar instrucciones A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#es) · [¿Ayudó la instrucción?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#es) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Ejecutar en local con Ollama o LM Studio (EN)](../../docs/prompt-trials.md)

[Misma cifra, distintos lugares](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#es) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Ver cinco modelos en la misma prueba](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#es) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Explorar una comparación registrada](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#es) · [Comprobar una respuesta de IA](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#es) · [Cuatro modelos, las mismas preguntas · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Chat con la versión sin conexión (EN)](../../docs/walkthrough.md#test-through-chat) · [Probar un CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Código de la demo](../../Veritas-Languages.html)

<details>
<summary>Comparar en Python o reproducir los resultados</summary>

**Para importar las respuestas a las 12 preguntas de ejemplo en JSONL**

1. En la demo, elige **Tabla** → **Solo el idioma de la interfaz** → **Preparar preguntas**. La tabla de ejemplo genera 12 preguntas. Las primeras puntuaciones corresponden a dos reglas.
2. Abre **Vista previa**. Copia cada solicitud con la tabla en un chat nuevo. Guarda la primera respuesta de cada chat sin modificarla.
3. En **Tus respuestas**, pega las 12 líneas JSONL en **Conjunto A** y elige **Evaluar**.

Extrae el ZIP completo y abre una terminal en la carpeta que contiene **Lab.py**. Usa Python 3.10 o posterior e indica una carpeta de salida nueva.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Abre **trial/result/index.html**. La regla que solo comprueba el identificador acierta **12/24** preguntas. La que comprueba el identificador y el nombre acierta **24/24**. El ejercicio utiliza dos reglas y no hace llamadas a modelos.

Desde la raíz del código fuente, ejecuta `python -BS -m tools.lab practice --out runs/trial --lang en` y abre **runs/trial/result/index.html**. Para volver a comprobar los resultados archivados, ejecuta `python -BS -m tools.recheck` desde la raíz del repositorio.

> En una [prueba aparte con Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md), el valor de **B06** era correcto (**−0,120 m**). Una comilla de más invalidó el JSON y Veritas se detuvo antes de evaluar la cita.

[Puntuación](../../docs/scoring.md) · [Guía de Lab](../../docs/lab.md) · [Conectar un modelo](../../docs/python-reader.md) · [Planificar un estudio](../../docs/fresh-study.md) · [Enviar resultados](../../docs/submissions.md) · [Comparar ejecuciones](../../docs/paired-review.md) · [Paquete wheel de Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/veritas_table_bench-1.7.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/SHA256SUMS) · [Código de START.html](../../START.html)

</details>

[Estudios (en inglés)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#es) · [Cómo contribuir (en inglés)](../../CONTRIBUTING.md)

[Desarrollo](../../DEVELOPMENT.md) · [Cambios](../../CHANGELOG.md) · [Seguridad](../../SECURITY.md) · [Licencia MIT](../../LICENSE) · [Fuentes de los datos](../../NOTICE.md)
