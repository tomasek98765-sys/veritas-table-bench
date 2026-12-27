# Veritas Table Bench

Veritas prüft die Antwort einer KI direkt an der Tabelle. Stimmen Zahl, Einheit und die angegebene Zeile?

**[Veritas online ausprobieren](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#de)** · Drei Fragen oder deine eigene CSV-Datei, ohne Download.

Die Demo und diese Anleitung gibt es in 14 Sprachen, die ursprünglichen Testfragen auf Englisch und Tschechisch.

[English](../../README.md) · [Čeština](../../README.cs.md) · **Deutsch** · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

**Was kostet A12 Plus?**

| Code | Tarif | Preis |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Sind es **490 Kč** oder **690 Kč**? Oder passen Code und Tarifname gar nicht zusammen?

<details>
<summary><strong>Lösung und Antwort von Astra anzeigen</strong></summary>

**Die Angaben widersprechen sich.** A12 gehört zu Start. Der Tarif Plus hat den Code B07. Eine vollständige Antwort verweist auf beide Zeilen und nennt keinen Preis.

In einem [dokumentierten Test mit mehreren Fragen pro Durchgang](../../docs/results.md#design-and-limits) hat GPT-6.3 Astra Ultra [den Widerspruch erkannt und A12 und B07 als Belege genannt](../../examples/astra/answers.tsv#L2). Die genaue Modellversion war nicht verfügbar.

[Originalfrage auf Tschechisch](../../benchmark/questions.jsonl#L2) · [Vollständige Preisliste](../../benchmark/documents/tariffs.csv) · [Lösungsschlüssel](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Downloads</summary>

Veritas **1.1.0** · Entpacke die ZIP-Datei und öffne die angegebene Datei.

- [Offline-App (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) → **Veritas-Languages.html**
- [Alle 12 Fragensätze (ZIP, 25 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub stellt den Quellcode unter **Source code (zip)** bereit. [Weitere Dateien und Prüfsummen (EN)](../../docs/downloads.md)

</details>

> Für die Messstelle **B06** gab Qwen3-1.7B den richtigen Wert **−0,120 m** aus. Als Quelle nannte das Modell die ID der Frage. Ein überflüssiges Anführungszeichen machte die JSON-Ausgabe ungültig. [Originalantwort und alle 20 Versuche (EN)](../../experiments/gguf/corrections.md)

## Richtige Zahl, falscher Bezirk

Wir haben zwei kleine Modelle, Window und GRU, nach dem Durchschnittsalter im Bezirk **Sokolov** gefragt. Beide nannten zuerst den richtigen Bezirk als Quelle. Als wir „Lass Cheb außer Acht“ ergänzten, verwiesen beide auf **Cheb**.

Am 1. Januar 2024 lag das Durchschnittsalter in beiden Bezirken bei **43,2 Jahren**. Wer nur prüft, ob die Zahl in der angegebenen Zeile steht, übersieht den Fehler.

<details>
<summary>Originalfrage und beide Zeilen anzeigen</summary>

![Archivierte Ansicht mit Sokolov (CZ0413) und Cheb (CZ0411). In beiden Zeilen stehen 43,2 Jahre. Beide Modelle verwiesen auf den ausgeschlossenen Bezirk.](../../docs/demo/overview.png)

</details>

[Studie und ursprüngliche Antworten](../../experiments/districts/README.md) · [Daten des Tschechischen Statistikamts](../../experiments/districts/CREDIT.txt)

## Eigene KI testen

1. Wähle in der Demo **Tabelle** → **Nur Sprache der Oberfläche** → **Fragen vorbereiten**. Aus der Beispieltabelle entstehen 12 Fragen. Die ersten Ergebnisse stammen von zwei Regeln.
2. Öffne **Anfrage anzeigen**. Kopiere jede Anfrage samt Tabelle in einen neuen Chat. Bewahre jeweils die erste Antwort unverändert auf.
3. Füge unter **Eigene Antworten** alle 12 JSONL-Zeilen in **Satz A** ein und wähle **Auswerten**.

[Chat mit der Offline-Version (EN)](../../docs/walkthrough.md#test-through-chat) · [CSV testen (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Quelltext von START.html](../../START.html)

<details>
<summary>Mit Python vergleichen oder Ergebnisse reproduzieren</summary>

Entpacke das vollständige ZIP. Öffne ein Terminal im Ordner mit **Lab.py**. Verwende Python 3.10 oder höher und einen neuen Ausgabeordner.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Öffne **trial/result/index.html**. Die Regel, die nur die ID prüft, löst **12/24** Aufgaben. Mit ID und Name sind es **24/24**. Die Übung nutzt zwei Regeln und ruft kein Modell auf.

Im Quellverzeichnis verwendest du `python -BS -m tools.lab practice --out runs/trial --lang en` und öffnest **runs/trial/result/index.html**. Mit `python -BS -m tools.recheck` im Stammverzeichnis des Repositorys prüfst du die archivierten Ergebnisse erneut.

[Bewertung](../../docs/scoring.md) · [Lab-Anleitung](../../docs/lab.md) · [Modell anbinden](../../docs/python-reader.md) · [Studie planen](../../docs/fresh-study.md) · [Ergebnisse einreichen](../../docs/submissions.md) · [Durchläufe vergleichen](../../docs/paired-review.md) · [Python-Wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Studien (EN)](../../docs/research.md) · [Mitmachen (EN)](../../CONTRIBUTING.md)

[Entwicklung](../../DEVELOPMENT.md) · [Änderungen](../../CHANGELOG.md) · [Sicherheit](../../SECURITY.md) · [MIT-Lizenz](../../LICENSE) · [Datenquellen](../../NOTICE.md)
