# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · **Español** · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[Estudios (en inglés)](../../docs/research.md) · [Cómo contribuir (en inglés)](../../CONTRIBUTING.md)

**Veritas contrasta las respuestas de una IA con una tabla. Comprueba la cifra, la unidad y la fila exacta que cita la respuesta.** Las pruebas en inglés y checo incluyen datos contradictorios y datos que faltan.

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

**[Probar Veritas en 14 idiomas (ZIP ligero)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Archivo HTML independiente](../../Veritas-Languages.html)

Extrae el ZIP y abre **Veritas-Languages.html** en el navegador. La aplicación elige un idioma según las preferencias del navegador. Puedes cambiarlo en el menú superior. Prueba las tres preguntas o pega tu propia tabla CSV. Funciona sin conexión.

<details>
<summary>Descargas · Veritas 1.1.0</summary>

**1.1.0** · **[Descargar el ZIP completo](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Panel clásico en HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Paquete wheel de Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Extrae **Veritas-1.1.0.zip** y abre **index.html** para inglés o **index.cs.html** para checo. La aplicación multilingüe está en **languages/**. El ZIP completo contiene los 12 conjuntos de preguntas. GitHub ofrece los archivos fuente en **Source code (zip)**.

[Qué archivo elegir (en inglés)](../../docs/compatibility.md) · [Verificar los archivos (en inglés)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Cifra correcta, distrito equivocado

Preguntamos a dos modelos pequeños, Window y GRU, por la edad media en el distrito de **Sokolov**. Ambos citaron el distrito correcto. Cuando añadimos «Ignora Cheb» a la pregunta, ambos citaron **Cheb**.

El 1 de enero de 2024, la edad media era de **43,2 años** en los dos distritos. Si solo se comprueba que la cifra coincide con la fila citada, el error pasa inadvertido.

<details>
<summary>Ver la pregunta original y las dos filas</summary>

![Panel archivado de Sokolov (CZ0413) y Cheb (CZ0411). En ambos distritos figuran 43,2 años. Los dos modelos citaron el distrito excluido.](../../docs/demo/overview.png)

</details>

[Estudio y respuestas originales](../../experiments/districts/README.md) · [Datos de la Oficina Checa de Estadística](../../experiments/districts/CREDIT.txt)

## Prueba Veritas

Para los archivos HTML de GitHub, selecciona **Download raw file** y abre el archivo descargado en el navegador. No necesitas instalar nada ni crear una cuenta. Los siguientes ejemplos originales están en inglés y checo.

- [Responde a tres preguntas](../../docs/demo/FirstSteps.html) y comprueba cada respuesta al instante.
- [Pon a prueba tu IA en un chat](../../docs/walkthrough.md#test-through-chat) con [START.html](../../START.html). Copia solo la petición en un chat nuevo y pega la respuesta en Veritas. El archivo HTML incluye las soluciones.
- [Usa tu propia tabla](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) con la opción **Build from CSV** de **START.html**.

<details>
<summary>Comparar en Python o reproducir los resultados</summary>

Extrae el ZIP completo y abre una terminal en la carpeta que contiene **Lab.py**. Usa Python 3.10 o posterior e indica una carpeta de salida nueva.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Abre **trial/result/index.html**. La regla que solo comprueba el identificador acierta **12/24** preguntas. La que comprueba el identificador y el nombre acierta **24/24**. El ejercicio utiliza dos reglas y no hace llamadas a modelos.

Desde la raíz del código fuente, ejecuta `python -BS -m tools.lab practice --out runs/trial --lang en` y abre **runs/trial/result/index.html**. Para volver a comprobar los resultados archivados, ejecuta `python -BS -m tools.recheck` desde la raíz del repositorio.

[Puntuación](../../docs/scoring.md) · [Guía de Lab](../../docs/lab.md) · [Conectar un modelo](../../docs/python-reader.md) · [Planificar un estudio](../../docs/fresh-study.md) · [Enviar resultados](../../docs/submissions.md) · [Comparar ejecuciones](../../docs/paired-review.md)

</details>

[Desarrollo](../../DEVELOPMENT.md) · [Cambios](../../CHANGELOG.md) · [Seguridad](../../SECURITY.md) · [Licencia MIT](../../LICENSE) · [Fuentes de los datos](../../NOTICE.md)
