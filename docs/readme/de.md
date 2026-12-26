# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · **Deutsch** · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[Studien (EN)](../../docs/research.md) · [Mitmachen (EN)](../../CONTRIBUTING.md)

**Veritas prüft die Antwort einer KI direkt an der Tabelle. Stimmen Zahl, Einheit und die angegebene Zeile?** Die englischen und tschechischen Aufgaben enthalten auch Widersprüche und fehlende Angaben.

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

**[Veritas in 14 Sprachen ausprobieren (kleines ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [Einzelne HTML-Datei](../../Veritas-Languages.html)

Entpacke das ZIP und öffne **Veritas-Languages.html** im Browser. Die Anwendung wählt eine passende Browsersprache. Im Menü oben kannst du sie wechseln. Probiere die drei Fragen aus oder füge deine eigene CSV-Tabelle ein. Alles läuft offline.

<details>
<summary>Downloads · Veritas 1.1.0</summary>

**1.1.0** · **[Vollständiges ZIP herunterladen](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [Klassische HTML-Übersicht](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python-Wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

Entpacke **Veritas-1.1.0.zip**. Öffne **index.html** für Englisch oder **index.cs.html** für Tschechisch. Die mehrsprachige Anwendung liegt im Ordner **languages/**. Das vollständige ZIP enthält alle 12 Fragensätze. GitHub stellt den Quellcode unter **Source code (zip)** bereit.

[Datei auswählen (EN)](../../docs/compatibility.md) · [Downloads prüfen (EN)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Richtige Zahl, falscher Bezirk

Wir haben zwei kleine Modelle, Window und GRU, nach dem Durchschnittsalter im Bezirk **Sokolov** gefragt. Beide nannten zuerst den richtigen Bezirk als Quelle. Als wir „Lass Cheb außer Acht“ ergänzten, verwiesen beide auf **Cheb**.

Am 1. Januar 2024 lag das Durchschnittsalter in beiden Bezirken bei **43,2 Jahren**. Wer nur prüft, ob die Zahl in der angegebenen Zeile steht, übersieht den Fehler.

<details>
<summary>Originalfrage und beide Zeilen anzeigen</summary>

![Archivierte Ansicht mit Sokolov (CZ0413) und Cheb (CZ0411). In beiden Zeilen stehen 43,2 Jahre. Beide Modelle verwiesen auf den ausgeschlossenen Bezirk.](../../docs/demo/overview.png)

</details>

[Studie und ursprüngliche Antworten](../../experiments/districts/README.md) · [Daten des Tschechischen Statistikamts](../../experiments/districts/CREDIT.txt)

## Selbst ausprobieren

Wähle für eine HTML-Datei auf GitHub **Download raw file** und öffne die gespeicherte Datei im Browser. Du brauchst weder ein Konto noch eine Installation. Die folgenden Originalbeispiele sind auf Englisch oder Tschechisch.

- [Beantworte drei Fragen](../../docs/demo/FirstSteps.html) und prüfe jede Antwort direkt.
- [Teste deine KI im Chat](../../docs/walkthrough.md#test-through-chat) mit [START.html](../../START.html). Kopiere nur die Aufgabe in einen neuen Chat und füge die Antwort in Veritas ein. Die HTML-Datei enthält die Lösungen.
- [Verwende deine eigene Tabelle](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser). Wähle dazu **Build from CSV** in **START.html**.

<details>
<summary>Mit Python vergleichen oder Ergebnisse reproduzieren</summary>

Entpacke das vollständige ZIP. Öffne ein Terminal im Ordner mit **Lab.py**. Verwende Python 3.10 oder höher und einen neuen Ausgabeordner.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Öffne **trial/result/index.html**. Die Regel, die nur die ID prüft, löst **12/24** Aufgaben. Mit ID und Name sind es **24/24**. Die Übung nutzt zwei Regeln und ruft kein Modell auf.

Im Quellverzeichnis verwendest du `python -BS -m tools.lab practice --out runs/trial --lang en` und öffnest **runs/trial/result/index.html**. Mit `python -BS -m tools.recheck` im Stammverzeichnis des Repositorys prüfst du die archivierten Ergebnisse erneut.

[Bewertung](../../docs/scoring.md) · [Lab-Anleitung](../../docs/lab.md) · [Modell anbinden](../../docs/python-reader.md) · [Studie planen](../../docs/fresh-study.md) · [Ergebnisse einreichen](../../docs/submissions.md) · [Durchläufe vergleichen](../../docs/paired-review.md)

</details>

[Entwicklung](../../DEVELOPMENT.md) · [Änderungen](../../CHANGELOG.md) · [Sicherheit](../../SECURITY.md) · [MIT-Lizenz](../../LICENSE) · [Datenquellen](../../NOTICE.md)
