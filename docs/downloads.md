# Verify a download

[Česky](#jak-ověřit-stažený-soubor) · [First run](../README.md) · [Build the release](../CONTRIBUTING.md#build-the-download-locally)

For a quick look, use the portable HTML. For source, studies and reader tasks, choose the full Veritas ZIP. In version 0.3.0, extract it before opening **index.html**. The wheel is for installing the command line with the four development suites. The public dev10 starter has a ZIP and a wheel. Its ZIP contains **START.html** and **CS-EN.html**. The newer candidate also has **STUDY.html**, [**TABLES.html**](tables.md), [**TERRITORIES.html**](territories.md), five reader packets and the combined **Veritas.html**.

## One file

Save the versioned file and its **SHA256SUMS** together in a directory, for example **downloads/**. Keep their original names. The automatically generated GitHub source archives and the unversioned convenience copies have different names. Use the manifest from the same versioned directory.

With only a ZIP and a trusted checksum, a standard operating system command is enough. Compare the entire output digest with the entry for the exact filename. The commands below use the public starter.

| System | Command |
| --- | --- |
| Windows PowerShell | `Get-FileHash downloads/Veritas-0.3.0.dev10.zip -Algorithm SHA256` |
| macOS | `shasum -a 256 downloads/Veritas-0.3.0.dev10.zip` |
| Linux | `sha256sum downloads/Veritas-0.3.0.dev10.zip` |

If you have a trusted checkout of the current verifier, use Python 3.10 or later. This also checks the contents without extracting files, executing the page or installing the wheel.

~~~sh
python -IBS tools/verify_release.py downloads --only zip
~~~

Use `--only html` or `--only wheel` for those files. The executable checker must come from a source you already trust. Never rely on a script taken from the same unverified download.

## A complete release

Place all the versioned files next to **SHA256SUMS**. The same command checks a freshly built **runs/dist/** directory.

~~~sh
python -IBS tools/verify_release.py downloads
~~~

The verifier checks the manifest, names, file bytes, declared source version, offline pages, embedded tasks, wheel RECORD hashes and the package code and datasets shared by the ZIP and wheel. It recognizes the published dev10 format and the later two- and three-packet layouts. With a single download, checks requiring other files are omitted.

- To check a previously retained SHA-256 of **SHA256SUMS**, supply `--manifest-sha256` followed by the 64 lowercase hex characters.
- To check the source revision declared in the ZIP, supply `--commit` followed by the 40-character Git commit ID. **BUILD.txt** records a claim about the source. To verify the source itself, [rebuild the artifacts](../CONTRIBUTING.md#build-the-download-locally) from a trusted checkout and compare the files.
- Exit **0** means the selected checks passed. On exit **2**, confirm you have all the selected files from a single version and compare their digests again with a trusted record before opening them.

A matching checksum confirms consistency with the manifest. Anyone able to replace all downloads could also replace their checksum list. Use a separately retained record to check origin and treat HTML as executable code.

## Jak ověřit stažený soubor

Pro ukázku stačí jediná stránka HTML. Pro vlastní pokusy se zdrojovým kódem zvol úplný ZIP. Ve verzi 0.3.0 ho rozbal, otevři **index.html** a vyber **Česky**. Balíček **wheel** slouží k instalaci příkazové řádky. Veřejná verze dev10 má jen ZIP a wheel. Prohlížečovou ukázku spustíš otevřením **START.html** po rozbalení. Novější ZIP přidává **STUDY.html**, [**TABLES.html**](tables.cs.md), [**TERRITORIES.html**](territories.cs.md), pět zadání bez řešení a souhrnný **Veritas.html**.

1. Do složky **downloads/** ulož soubor s číslem verze a soubor **SHA256SUMS** ze stejné složky dané verze. Ponech původní názvy. Automaticky vytvořený ZIP se zdrojovým kódem z GitHubu se od připraveného balíčku liší.
2. Použij [příkaz pro svůj systém](#one-file) a porovnej všech 64 znaků kontrolního součtu s důvěryhodným záznamem pro svůj soubor. Pokud už máš důvěryhodnou kopii aktuálního kontrolního programu, můžeš použít i Python 3.10 nebo novější.
3. Spusť příkaz níže. Pro samostatnou stránku zvol `--only html`, pro instalační balíček `--only wheel`. Máš-li celou sadu, vynech `--only zip`. Program navíc porovná vložená zadání i shodu kódu a dat v ZIPu a wheelu.

~~~sh
python -IBS tools/verify_release.py downloads --only zip
~~~

Kontrola nevypisuje obsah tabulek a nespouští stažený kód. Neshodu hlásí návratovým kódem **2**. Před otevřením souboru ji vyřeš. Samotná shoda se seznamem ze stejného místa neprokazuje původ souboru. Pokud máš nezávisle uložený otisk seznamu **SHA256SUMS**, zadej jej za `--manifest-sha256`.
