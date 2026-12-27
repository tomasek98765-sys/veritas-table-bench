# Veritas Table Bench

Veritas contrasta las respuestas de una IA con una tabla. Comprueba la cifra, la unidad y la fila exacta que cita la respuesta.

**[Probar Veritas en línea](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#es)** · Responde tres preguntas o pega tu propio CSV sin descargar nada.

La demo y esta guía están disponibles en 14 idiomas y las preguntas de las pruebas originales están en inglés y checo.

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · **Español** · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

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

Veritas **1.1.0** · Descomprime el ZIP y abre el archivo indicado.

- [Aplicación sin conexión (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [Las 12 series de preguntas (ZIP, 25 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub ofrece los archivos fuente en **Source code (zip)**. [Otros archivos y sumas de verificación (EN)](../../docs/downloads.md)

</details>

> Para la estación **B06**, Qwen3-1.7B escribió el valor correcto, **−0,120 m**. Citó el identificador de la pregunta y añadió una comilla de más al final del JSON. [Respuesta original y los 20 intentos (EN)](../../experiments/gguf/corrections.md)

## Cifra correcta, distrito equivocado

Preguntamos a dos modelos pequeños, Window y GRU, por la edad media en el distrito de **Sokolov**. Ambos citaron el distrito correcto. Cuando añadimos «Ignora Cheb» a la pregunta, ambos citaron **Cheb**.

El 1 de enero de 2024, la edad media era de **43,2 años** en los dos distritos. Si solo se comprueba que la cifra coincide con la fila citada, el error pasa inadvertido.

<details>
<summary>Ver la pregunta original y las dos filas</summary>

![Panel archivado de Sokolov (CZ0413) y Cheb (CZ0411). En ambos distritos figuran 43,2 años. Los dos modelos citaron el distrito excluido.](../../docs/demo/overview.png)

</details>

[Estudio y respuestas originales](../../experiments/districts/README.md) · [Datos de la Oficina Checa de Estadística](../../experiments/districts/CREDIT.txt)

## Pon a prueba tu IA

1. En la demo, elige **Tabla** → **Solo el idioma de la interfaz** → **Preparar preguntas**. La tabla de ejemplo genera 12 preguntas. Las primeras puntuaciones corresponden a dos reglas.
2. Abre **Vista previa**. Copia cada solicitud con la tabla en un chat nuevo. Guarda la primera respuesta de cada chat sin modificarla.
3. En **Tus respuestas**, pega las 12 líneas JSONL en **Conjunto A** y elige **Evaluar**.

[Chat con la versión sin conexión (EN)](../../docs/walkthrough.md#test-through-chat) · [Probar un CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Código de START.html](../../START.html)

<details>
<summary>Comparar en Python o reproducir los resultados</summary>

Extrae el ZIP completo y abre una terminal en la carpeta que contiene **Lab.py**. Usa Python 3.10 o posterior e indica una carpeta de salida nueva.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Abre **trial/result/index.html**. La regla que solo comprueba el identificador acierta **12/24** preguntas. La que comprueba el identificador y el nombre acierta **24/24**. El ejercicio utiliza dos reglas y no hace llamadas a modelos.

Desde la raíz del código fuente, ejecuta `python -BS -m tools.lab practice --out runs/trial --lang en` y abre **runs/trial/result/index.html**. Para volver a comprobar los resultados archivados, ejecuta `python -BS -m tools.recheck` desde la raíz del repositorio.

[Puntuación](../../docs/scoring.md) · [Guía de Lab](../../docs/lab.md) · [Conectar un modelo](../../docs/python-reader.md) · [Planificar un estudio](../../docs/fresh-study.md) · [Enviar resultados](../../docs/submissions.md) · [Comparar ejecuciones](../../docs/paired-review.md) · [Paquete wheel de Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Estudios (en inglés)](../../docs/research.md) · [Cómo contribuir (en inglés)](../../CONTRIBUTING.md)

[Desarrollo](../../DEVELOPMENT.md) · [Cambios](../../CHANGELOG.md) · [Seguridad](../../SECURITY.md) · [Licencia MIT](../../LICENSE) · [Fuentes de los datos](../../NOTICE.md)
