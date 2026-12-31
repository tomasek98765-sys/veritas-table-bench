# Veritas Table Bench

O Veritas confere a resposta de uma IA com a tabela e verifica o valor, a unidade e a linha exata citada como fonte.

**[Experimentar o Veritas online](https://tomasek98765-sys.github.io/veritas-table-bench/#pt)** · Responda a três perguntas ou cole seu próprio CSV sem baixar nada.

A demonstração e este guia estão disponíveis em 14 idiomas, e as perguntas dos testes originais estão em inglês e tcheco.

<details>
<summary>🌐 Português · Mudar de idioma</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**Quanto custa o A12 Plus?**

| Código | Plano | Preço |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

É **490 Kč**, **690 Kč** ou há um conflito entre o código e o nome do plano?

<details>
<summary><strong>Ver a solução e a resposta do Astra</strong></summary>

**Há um conflito.** A12 é o código do plano Start. O código do Plus é B07. A resposta completa cita as duas linhas e não informa um preço.

Em um [teste em lote com respostas registradas](../../docs/results.md#design-and-limits), o GPT-6.3 Astra Ultra [identificou o conflito e citou A12 e B07](../../examples/astra/answers.tsv#L2). A versão exata do modelo não estava disponível.

[Pergunta original em tcheco](../../benchmark/questions.jsonl#L2) · [Tabela completa de preços](../../benchmark/documents/tariffs.csv) · [Gabarito](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Downloads</summary>

Veritas **1.9.0** · Descompacte o ZIP e abra o arquivo indicado.

- [Aplicativo offline (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [Os 12 conjuntos de perguntas (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

O GitHub disponibiliza os arquivos de código-fonte em **Source code (zip)**. [Outros arquivos e somas de verificação (EN)](../../docs/downloads.md)

</details>

## Número certo, distrito errado

Em 1º de janeiro de 2024, a idade média era de **43,2 anos** tanto em **Sokolov** quanto em **Cheb**. Perguntamos a dois modelos pequenos sobre Sokolov. Ambos acertaram o valor e a unidade nas duas respostas.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/pt.svg" />
  <img src="../demo/replay/still/pt.svg" alt="Sokolov, ignore Cheb. Window + GRU → 43,2 anos · Cheb (CZ0411). Número certo, linha errada · Sokolov (CZ0413)." />
</picture>

| Pergunta resumida | Linha citada por ambos | Respostas originais |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, ignore Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

O Veritas rejeitou as duas respostas à segunda pergunta. O valor correspondia à linha citada, mas a pergunta excluía expressamente esse distrito.

<details>
<summary>Ver a pergunta original e as duas linhas</summary>

![Painel arquivado com Sokolov (CZ0413) e Cheb (CZ0411). Os dois distritos registram 43,2 anos. Ambos os modelos citaram o distrito excluído.](../../docs/demo/overview.png)

</details>

[Resultados dos modelos](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#pt) · [Estudo e respostas originais](../../experiments/districts/README.md) · [Dados do Instituto Tcheco de Estatística](../../experiments/districts/CREDIT.txt)

> Na [pergunta s09 em tcheco](../../experiments/constrained/README.md), os dois modelos acertaram a pressão de **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) citou a linha SVP-672, explicitamente excluída, em vez da solicitada SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) não citou nenhuma linha.

**[Rever o erro da IA](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#pt)** · [Quando o ID e o nome não coincidem](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#pt)

## Teste sua IA

**[Teste sua própria IA](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#pt)** · Comece com três perguntas para até cinco modelos. Abra uma nova conversa para cada instrução e cole a primeira resposta sem alterações. Selecione uma barra para conferir as linhas citadas. Salve o relatório em HTML ou PDF.

[Comparar instruções A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#pt) · [A instrução ajudou?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#pt) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Executar localmente com Ollama ou LM Studio (EN)](../../docs/prompt-trials.md)

[Mesmo número, locais diferentes](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#pt) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Ver cinco modelos no mesmo teste](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#pt) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Explorar uma comparação registrada](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#pt) · [Verificar uma resposta da IA](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#pt) · [Quatro modelos, as mesmas perguntas · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Guia da versão offline (EN)](../../docs/walkthrough.md#test-through-chat) · [Testar um CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Código-fonte da demonstração](../../Veritas-Languages.html)

<details>
<summary>Comparar métodos em Python ou reproduzir os resultados</summary>

**Para importar as respostas às 12 perguntas de exemplo em JSONL**

1. Na demonstração, selecione **Tabela** → **Apenas o idioma da interface** → **Preparar perguntas**. A tabela de exemplo gera 12 perguntas. As pontuações iniciais são de duas regras.
2. Abra **Prévia da solicitação**. Copie cada solicitação com a tabela para uma nova conversa. Guarde a primeira resposta de cada conversa sem alterações.
3. Em **Suas respostas**, cole as 12 linhas JSONL em **Conjunto A** e selecione **Avaliar**.

Extraia o ZIP completo e abra um terminal na pasta que contém **Lab.py**. Use Python 3.10 ou posterior e uma nova pasta de saída.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Abra **trial/result/index.html**. A regra que confere apenas o identificador acerta **12/24** perguntas. A que confere o identificador e o nome acerta **24/24**. Este exercício usa duas regras sem fazer chamadas a modelos.

Se você estiver usando o código-fonte, execute `python -BS -m tools.lab practice --out runs/trial --lang en` e abra **runs/trial/result/index.html**. Para conferir novamente os resultados arquivados, execute `python -BS -m tools.recheck` na raiz do repositório.

> Em um [teste separado do Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md), o valor de **B06** estava correto (**−0,120 m**). Uma aspa a mais invalidou o JSON e o Veritas parou antes de avaliar a citação.

[Pontuação](../../docs/scoring.md) · [Guia do Lab](../../docs/lab.md) · [Conectar um modelo](../../docs/python-reader.md) · [Planejar um estudo](../../docs/fresh-study.md) · [Enviar resultados](../../docs/submissions.md) · [Comparar execuções](../../docs/paired-review.md) · [Pacote wheel para Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [Código-fonte de START.html](../../START.html)

</details>

[Estudos (em inglês)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#pt) · [Como contribuir (em inglês)](../../CONTRIBUTING.md)

[Desenvolvimento](../../DEVELOPMENT.md) · [Histórico de alterações](../../CHANGELOG.md) · [Segurança](../../SECURITY.md) · [Licença MIT](../../LICENSE) · [Fontes dos dados](../../NOTICE.md)
