# Veritas Table Bench

Veritas vérifie la réponse d’une IA à partir d’un tableau. Il contrôle la valeur, l’unité et la ligne exacte citée en référence.

**[Essayer Veritas en ligne](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#fr)** · Répondez à trois questions ou collez votre propre CSV, sans téléchargement.

La démo et ce guide sont disponibles en 14 langues, et les questions des tests d’origine sont en anglais et en tchèque.

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · **Français** · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

**Combien coûte A12 Plus ?**

| Code | Forfait | Prix |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Est-ce **490 Kč** ou **690 Kč** ? Ou bien le code et le nom du forfait sont-ils incompatibles ?

<details>
<summary><strong>Voir la solution et la réponse d’Astra</strong></summary>

**Il y a une contradiction.** Le code A12 désigne le forfait Start. Le forfait Plus porte le code B07. Une réponse complète cite les deux lignes sans donner de prix.

Lors d’un [test par lots dont les réponses ont été conservées](../../docs/results.md#design-and-limits), GPT-6.3 Astra Ultra [a signalé la contradiction et cité A12 et B07](../../examples/astra/answers.tsv#L2). La version exacte du modèle était inconnue.

[Question originale en tchèque](../../benchmark/questions.jsonl#L2) · [Grille tarifaire complète](../../benchmark/documents/tariffs.csv) · [Corrigé](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Téléchargements</summary>

Veritas **1.1.0** · Décompressez l’archive ZIP et ouvrez le fichier indiqué.

- [Application hors ligne (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [Les 12 séries de questions (ZIP, 25 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

L’archive **Source code (zip)** de GitHub contient les fichiers sources. [Autres fichiers et sommes de contrôle (EN)](../../docs/downloads.md)

</details>

> Pour la station **B06**, Qwen3-1.7B a indiqué la bonne valeur, **−0,120 m**. Le modèle a cité l’identifiant de la question et ajouté un guillemet de trop à la fin du JSON. [Réponse d’origine et les 20 essais (EN)](../../experiments/gguf/corrections.md)

## Bon chiffre, mauvais district

Nous avons demandé à deux petits modèles, Window et GRU, l’âge moyen des habitants du district de **Sokolov**. Les deux ont cité le bon district. Quand nous avons ajouté « Ignorez Cheb » à la question, tous deux ont cité **Cheb**.

Au 1er janvier 2024, l’âge moyen était de **43,2 ans** dans les deux districts. Vérifier uniquement que la valeur figure sur la ligne citée ne permet pas de déceler l’erreur.

<details>
<summary>Voir la question originale et les deux lignes</summary>

![Vue archivée des districts de Sokolov (CZ0413) et de Cheb (CZ0411). Tous deux affichent 43,2 ans. Les deux modèles ont cité le district exclu.](../../docs/demo/overview.png)

</details>

[Étude et réponses originales](../../experiments/districts/README.md) · [Données de l’Office tchèque des statistiques](../../experiments/districts/CREDIT.txt)

## Testez votre IA

1. Dans la démo, choisissez **Tableau** → **Langue de l’interface uniquement** → **Préparer les questions**. Le tableau d’exemple donne 12 questions. Les premiers scores sont ceux de deux règles.
2. Ouvrez **Aperçu de la requête**. Copiez chaque requête avec le tableau dans une nouvelle conversation. Conservez chaque première réponse telle quelle.
3. Dans **Vos réponses**, collez les 12 lignes JSONL dans **Jeu A** et choisissez **Évaluer**.

[Guide de la version hors ligne (EN)](../../docs/walkthrough.md#test-through-chat) · [Tester un CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Code source de START.html](../../START.html)

<details>
<summary>Comparer deux méthodes en Python ou reproduire les résultats</summary>

Décompressez le ZIP complet et ouvrez un terminal dans le dossier contenant **Lab.py**. Utilisez Python 3.10 ou une version ultérieure et indiquez un nouveau dossier de sortie.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Ouvrez **trial/result/index.html**. La règle qui vérifie uniquement l’identifiant réussit **12/24** questions. Celle qui vérifie l’identifiant et le nom réussit **24/24** questions. Cet exercice utilise deux règles sans interroger de modèle.

Depuis le répertoire source, exécutez `python -BS -m tools.lab practice --out runs/trial --lang en` puis ouvrez **runs/trial/result/index.html**. Pour vérifier à nouveau les résultats archivés, lancez `python -BS -m tools.recheck` à la racine du dépôt.

[Notation](../../docs/scoring.md) · [Guide de Lab](../../docs/lab.md) · [Connecter un modèle](../../docs/python-reader.md) · [Préparer une étude](../../docs/fresh-study.md) · [Soumettre des résultats](../../docs/submissions.md) · [Comparer des exécutions](../../docs/paired-review.md) · [Paquet wheel pour Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Études (en anglais)](../../docs/research.md) · [Contribuer (en anglais)](../../CONTRIBUTING.md)

[Développement](../../DEVELOPMENT.md) · [Historique des versions](../../CHANGELOG.md) · [Sécurité](../../SECURITY.md) · [Licence MIT](../../LICENSE) · [Sources des données](../../NOTICE.md)
