# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · **Português** · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[Estudos (em inglês)](../../docs/research.md) · [Como contribuir (em inglês)](../../CONTRIBUTING.md)

**O Veritas confere a resposta de uma IA com a tabela e verifica o valor, a unidade e a linha exata citada como fonte.** Os testes em inglês e tcheco incluem informações conflitantes e dados ausentes.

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

**[Experimentar o Veritas em 14 idiomas (ZIP leve)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Arquivo HTML avulso](../../Veritas-Languages.html)

Extraia o ZIP e abra **Veritas-Languages.html** no navegador. O aplicativo escolhe o idioma de acordo com as preferências do navegador. Para mudar, use o menu no topo da página. Experimente as três perguntas ou cole sua própria tabela CSV. Tudo funciona sem internet.

<details>
<summary>Downloads · Veritas 1.1.0</summary>

**1.1.0** · **[Baixar o ZIP completo](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Painel clássico em HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Pacote wheel para Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Extraia **Veritas-1.1.0.zip**. Abra **index.html** para inglês ou **index.cs.html** para tcheco. O aplicativo multilíngue fica na pasta **languages/**. O ZIP completo inclui os 12 conjuntos de perguntas. O GitHub disponibiliza os arquivos de código-fonte em **Source code (zip)**.

[Como escolher o arquivo (em inglês)](../../docs/compatibility.md) · [Verificar os arquivos (em inglês)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Número certo, distrito errado

Perguntamos a dois modelos pequenos, Window e GRU, a idade média da população do distrito de **Sokolov**. Ambos citaram o distrito correto. Quando acrescentamos “Ignore Cheb” à pergunta, os dois passaram a citar **Cheb**.

Em 1º de janeiro de 2024, a idade média era de **43,2 anos** nos dois distritos. Conferir apenas se o número consta na linha citada deixaria o erro passar.

<details>
<summary>Ver a pergunta original e as duas linhas</summary>

![Painel arquivado com Sokolov (CZ0413) e Cheb (CZ0411). Os dois distritos registram 43,2 anos. Ambos os modelos citaram o distrito excluído.](../../docs/demo/overview.png)

</details>

[Estudo e respostas originais](../../experiments/districts/README.md) · [Dados do Instituto Tcheco de Estatística](../../experiments/districts/CREDIT.txt)

## Experimente

Para usar os arquivos HTML no GitHub, selecione **Download raw file** e abra o arquivo salvo no navegador. Não é preciso instalar nada nem criar uma conta. Os exemplos originais abaixo estão em inglês e tcheco.

- [Responda a três perguntas](../../docs/demo/FirstSteps.html) e confira cada resposta na hora.
- [Teste sua IA em uma conversa](../../docs/walkthrough.md#test-through-chat) com [START.html](../../START.html). Copie apenas o enunciado para uma conversa nova e cole a resposta no Veritas. O HTML contém o gabarito.
- [Use sua própria tabela](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) selecionando **Build from CSV** em **START.html**.

<details>
<summary>Comparar métodos em Python ou reproduzir os resultados</summary>

Extraia o ZIP completo e abra um terminal na pasta que contém **Lab.py**. Use Python 3.10 ou posterior e uma nova pasta de saída.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Abra **trial/result/index.html**. A regra que confere apenas o identificador acerta **12/24** perguntas. A que confere o identificador e o nome acerta **24/24**. Este exercício usa duas regras sem fazer chamadas a modelos.

Se você estiver usando o código-fonte, execute `python -BS -m tools.lab practice --out runs/trial --lang en` e abra **runs/trial/result/index.html**. Para conferir novamente os resultados arquivados, execute `python -BS -m tools.recheck` na raiz do repositório.

[Pontuação](../../docs/scoring.md) · [Guia do Lab](../../docs/lab.md) · [Conectar um modelo](../../docs/python-reader.md) · [Planejar um estudo](../../docs/fresh-study.md) · [Enviar resultados](../../docs/submissions.md) · [Comparar execuções](../../docs/paired-review.md)

</details>

[Desenvolvimento](../../DEVELOPMENT.md) · [Histórico de alterações](../../CHANGELOG.md) · [Segurança](../../SECURITY.md) · [Licença MIT](../../LICENSE) · [Fontes dos dados](../../NOTICE.md)
