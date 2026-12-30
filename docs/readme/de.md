# Veritas Table Bench

Veritas prüft die Antwort einer KI direkt an der Tabelle. Stimmen Zahl, Einheit und die angegebene Zeile?

**[Veritas online ausprobieren](https://tomasek98765-sys.github.io/veritas-table-bench/#de)** · Drei Fragen oder deine eigene CSV-Datei, ohne Download.

Die Demo und diese Anleitung gibt es in 14 Sprachen, die ursprünglichen Testfragen auf Englisch und Tschechisch.

<details>
<summary>🌐 Deutsch · Sprache wechseln</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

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

Veritas **1.8.0** · Entpacke die ZIP-Datei und öffne die angegebene Datei.

- [Offline-App (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/Veritas-Languages-1.8.0.zip) → **Veritas-Languages.html**
- [Alle 12 Fragensätze (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/Veritas-1.8.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub stellt den Quellcode unter **Source code (zip)** bereit. [Weitere Dateien und Prüfsummen (EN)](../../docs/downloads.md)

</details>

## Richtige Zahl, falscher Bezirk

Am 1. Januar 2024 lag das Durchschnittsalter in den Bezirken **Sokolov** und **Cheb** bei jeweils **43,2 Jahren**. Wir fragten zwei kleine Modelle nach Sokolov. Beide lieferten jedes Mal den richtigen Wert und die richtige Einheit.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/de.svg" />
  <img src="../demo/replay/still/de.svg" alt="Sokolov, Cheb auslassen. Window + GRU → 43,2 Jahre · Cheb (CZ0411). Richtige Zahl, falsche Zeile · Sokolov (CZ0413)." />
</picture>

| Aufgabe (gekürzt) | Beide zitierten | Erste Antworten |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, Cheb auslassen | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas bewertete beide Antworten auf die zweite Frage als falsch. Die Zahl stimmte mit der zitierten Zeile überein, doch die Frage schloss diesen Bezirk ausdrücklich aus.

<details>
<summary>Originalfrage und beide Zeilen anzeigen</summary>

![Archivierte Ansicht mit Sokolov (CZ0413) und Cheb (CZ0411). In beiden Zeilen stehen 43,2 Jahre. Beide Modelle verwiesen auf den ausgeschlossenen Bezirk.](../../docs/demo/overview.png)

</details>

[Modellergebnisse](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#de) · [Studie und ursprüngliche Antworten](../../experiments/districts/README.md) · [Daten des Tschechischen Statistikamts](../../experiments/districts/CREDIT.txt)

> Bei der [tschechischen Frage s09](../../experiments/constrained/README.md) nannten beide Modelle korrekt **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) verwies auf die ausdrücklich ausgeschlossene Zeile SVP-672 statt auf die gefragte Zeile SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) nannte keine Zeile.

**[KI-Fehler ansehen](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#de)** · [Wenn ID und Bezeichnung nicht übereinstimmen](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#de)

## Eigene KI testen

**[Teste deine eigene KI](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#de)** · Beginne mit drei Fragen für bis zu fünf Modelle. Öffne für jede Aufgabe einen neuen Chat und füge die erste Antwort unverändert ein. Wähle im Diagramm einen Balken, um die zitierten Zeilen zu prüfen. Speichere den Bericht als HTML oder PDF.

[Anweisungen A/B vergleichen](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#de) · [Hat die Anweisung geholfen?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#de) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Lokal mit Ollama oder LM Studio ausführen (EN)](../../docs/prompt-trials.md)

[Gleiche Zahl, andere Orte](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#de) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Fünf Modelle im selben Test ansehen](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#de) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Aufgezeichnete Antworten vergleichen](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#de) · [Eine KI-Antwort testen](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#de) · [Vier Modelle, dieselben Fragen · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Chat mit der Offline-Version (EN)](../../docs/walkthrough.md#test-through-chat) · [CSV testen (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Quellcode der Demo](../../Veritas-Languages.html)

<details>
<summary>Mit Python vergleichen oder Ergebnisse reproduzieren</summary>

**Für den Import aller zwölf Antworten im JSONL-Format**

1. Wähle in der Demo **Tabelle** → **Nur Sprache der Oberfläche** → **Fragen vorbereiten**. Aus der Beispieltabelle entstehen 12 Fragen. Die ersten Ergebnisse stammen von zwei Regeln.
2. Öffne **Anfrage anzeigen**. Kopiere jede Anfrage samt Tabelle in einen neuen Chat. Bewahre jeweils die erste Antwort unverändert auf.
3. Füge unter **Eigene Antworten** alle 12 JSONL-Zeilen in **Satz A** ein und wähle **Auswerten**.

Entpacke das vollständige ZIP. Öffne ein Terminal im Ordner mit **Lab.py**. Verwende Python 3.10 oder höher und einen neuen Ausgabeordner.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Öffne **trial/result/index.html**. Die Regel, die nur die ID prüft, löst **12/24** Aufgaben. Mit ID und Name sind es **24/24**. Die Übung nutzt zwei Regeln und ruft kein Modell auf.

Im Quellverzeichnis verwendest du `python -BS -m tools.lab practice --out runs/trial --lang en` und öffnest **runs/trial/result/index.html**. Mit `python -BS -m tools.recheck` im Stammverzeichnis des Repositorys prüfst du die archivierten Ergebnisse erneut.

> In einem [separaten Test mit Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md) stimmte der Wert für **B06** (**−0,120 m**). Ein überflüssiges Anführungszeichen machte die JSON-Ausgabe ungültig. Deshalb kam Veritas nicht mehr zur Prüfung der Quelle.

[Bewertung](../../docs/scoring.md) · [Lab-Anleitung](../../docs/lab.md) · [Modell anbinden](../../docs/python-reader.md) · [Studie planen](../../docs/fresh-study.md) · [Ergebnisse einreichen](../../docs/submissions.md) · [Durchläufe vergleichen](../../docs/paired-review.md) · [Python-Wheel](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/veritas_table_bench-1.8.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/SHA256SUMS) · [Quelltext von START.html](../../START.html)

</details>

[Studien (EN)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#de) · [Mitmachen (EN)](../../CONTRIBUTING.md)

[Entwicklung](../../DEVELOPMENT.md) · [Änderungen](../../CHANGELOG.md) · [Sicherheit](../../SECURITY.md) · [MIT-Lizenz](../../LICENSE) · [Datenquellen](../../NOTICE.md)
