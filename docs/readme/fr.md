# Veritas Table Bench

Veritas vérifie la réponse d’une IA à partir d’un tableau. Il contrôle la valeur, l’unité et la ligne exacte citée en référence.

**[Essayer Veritas en ligne](https://tomasek98765-sys.github.io/veritas-table-bench/#fr)** · Répondez à trois questions ou collez votre propre CSV, sans téléchargement.

La démo et ce guide sont disponibles en 14 langues, et les questions des tests d’origine sont en anglais et en tchèque.

<details>
<summary>🌐 Français · Changer de langue</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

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

Veritas **1.7.0** · Décompressez l’archive ZIP et ouvrez le fichier indiqué.

- [Application hors ligne (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-Languages-1.7.0.zip) → **Veritas-Languages.html**
- [Les 12 séries de questions (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

L’archive **Source code (zip)** de GitHub contient les fichiers sources. [Autres fichiers et sommes de contrôle (EN)](../../docs/downloads.md)

</details>

## Bon chiffre, mauvais district

Au 1ᵉʳ janvier 2024, l’âge moyen était de **43,2 ans** dans les deux districts de **Sokolov** et de **Cheb**. Nous avons interrogé deux petits modèles sur Sokolov. Tous deux ont donné la bonne valeur et la bonne unité à chaque fois.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/fr.svg" />
  <img src="../demo/replay/still/fr.svg" alt="Sokolov, exclure Cheb. Window + GRU → 43,2 ans · Cheb (CZ0411). Bon nombre, mauvaise ligne · Sokolov (CZ0413)." />
</picture>

| Consigne abrégée | Ligne citée par les deux | Réponses originales |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, exclure Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas a rejeté les deux réponses à la seconde question. Le chiffre correspondait bien à la ligne citée, mais la consigne excluait expressément ce district.

<details>
<summary>Voir la question originale et les deux lignes</summary>

![Vue archivée des districts de Sokolov (CZ0413) et de Cheb (CZ0411). Tous deux affichent 43,2 ans. Les deux modèles ont cité le district exclu.](../../docs/demo/overview.png)

</details>

[Résultats des modèles](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#fr) · [Étude et réponses originales](../../experiments/districts/README.md) · [Données de l’Office tchèque des statistiques](../../experiments/districts/CREDIT.txt)

> Pour la [question s09 en tchèque](../../experiments/constrained/README.md), les deux modèles ont donné la bonne pression de **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) a cité la ligne SVP-672, explicitement exclue, au lieu de SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) n’a cité aucune ligne.

**[Revoir l’erreur de l’IA](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#fr)** · [Quand l’ID et le libellé se contredisent](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#fr)

## Testez votre IA

**[Testez votre propre IA](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#fr)** · Commence par trois questions pour cinq modèles au plus. Ouvre une nouvelle conversation pour chaque consigne et colle la première réponse sans la modifier. Sélectionne une barre pour vérifier les lignes citées. Enregistre le rapport au format HTML ou PDF.

[Comparer les consignes A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#fr) · [La consigne a-t-elle aidé ?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#fr) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Exécuter en local avec Ollama ou LM Studio (EN)](../../docs/prompt-trials.md)

[Même chiffre, lieux différents](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#fr) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Voir cinq modèles sur le même test](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#fr) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Explorer une comparaison enregistrée](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#fr) · [Vérifier une réponse de votre IA](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#fr) · [Quatre modèles, mêmes questions · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Guide de la version hors ligne (EN)](../../docs/walkthrough.md#test-through-chat) · [Tester un CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Code source de la démo](../../Veritas-Languages.html)

<details>
<summary>Comparer deux méthodes en Python ou reproduire les résultats</summary>

**Pour importer les réponses aux 12 questions d’exemple au format JSONL**

1. Dans la démo, choisissez **Tableau** → **Langue de l’interface uniquement** → **Préparer les questions**. Le tableau d’exemple donne 12 questions. Les premiers scores sont ceux de deux règles.
2. Ouvrez **Aperçu de la requête**. Copiez chaque requête avec le tableau dans une nouvelle conversation. Conservez chaque première réponse telle quelle.
3. Dans **Vos réponses**, collez les 12 lignes JSONL dans **Jeu A** et choisissez **Évaluer**.

Décompressez le ZIP complet et ouvrez un terminal dans le dossier contenant **Lab.py**. Utilisez Python 3.10 ou une version ultérieure et indiquez un nouveau dossier de sortie.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Ouvrez **trial/result/index.html**. La règle qui vérifie uniquement l’identifiant réussit **12/24** questions. Celle qui vérifie l’identifiant et le nom réussit **24/24** questions. Cet exercice utilise deux règles sans interroger de modèle.

Depuis le répertoire source, exécutez `python -BS -m tools.lab practice --out runs/trial --lang en` puis ouvrez **runs/trial/result/index.html**. Pour vérifier à nouveau les résultats archivés, lancez `python -BS -m tools.recheck` à la racine du dépôt.

> Lors d’un [test distinct de Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md), la valeur indiquée pour **B06** était correcte (**−0,120 m**). Un guillemet de trop a rendu le JSON invalide. Veritas s’est donc arrêté avant de vérifier la source.

[Notation](../../docs/scoring.md) · [Guide de Lab](../../docs/lab.md) · [Connecter un modèle](../../docs/python-reader.md) · [Préparer une étude](../../docs/fresh-study.md) · [Soumettre des résultats](../../docs/submissions.md) · [Comparer des exécutions](../../docs/paired-review.md) · [Paquet wheel pour Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/veritas_table_bench-1.7.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/SHA256SUMS) · [Code source de START.html](../../START.html)

</details>

[Études (en anglais)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#fr) · [Contribuer (en anglais)](../../CONTRIBUTING.md)

[Développement](../../DEVELOPMENT.md) · [Historique des versions](../../CHANGELOG.md) · [Sécurité](../../SECURITY.md) · [Licence MIT](../../LICENSE) · [Sources des données](../../NOTICE.md)
