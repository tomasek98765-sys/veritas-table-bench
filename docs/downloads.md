# Verify a download

[Česky](#jak-ověřit-stažený-soubor) · [First run](../README.md) · [Build the release](../CONTRIBUTING.md#build-the-download-locally)

To start in your browser, [open the live demo](https://tomasek98765-sys.github.io/veritas-table-bench/#en). For the full offline collection, choose **Veritas-1.9.0.zip**. GitHub’s **Source code (zip)** is a snapshot of the repository, including the [HTML source](../Veritas-Languages.html).

To try three questions or your own CSV in 14 languages, [download the small ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip). Check it against **SHA256SUMS**, extract it and open **Veritas-Languages.html**. The language menu is at the top. The same file is in **languages/** in the full ZIP.

[Replay the citation error](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#en) or choose **Replay the AI error** in the offline app. Switch between the Czech (s09) and English (s10) recordings, inspect the first replies and try the same prompt with your own AI. Changing the interface language leaves the recorded question unchanged. Your reply is checked locally and cleared on reload. Try the [conflicting ID and label](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en) or [verify one reply offline](replay-case.md).

The [live demo](https://github.com/tomasek98765-sys/veritas-table-bench/blob/gh-pages/index.html) also lets you [check a single reply](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#en) and [compare published model results](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#en). It scores your reply in the browser. You choose whether to give the sample prompt to an AI service. A result image contains only the quiz score or the verdict for a single reply. You can preview it before saving or sharing it.

The demo opens GitHub links in a new tab. For bug reports the form starts with the version, view and language. For feedback on a recorded question, preview the topic, version and public example link before opening GitHub. It leaves out your table and reply. Review anything you add before submitting a public issue. You can also [read the results without JavaScript](model-results.md) and [rebuild both files](../DEVELOPMENT.md#github-pages) to check their SHA-256 values.

- GitHub Pages **index.html** — `cf7d3186be8ec0fbf6a93f5c08b8fcba3b3526a6e0e2005de28f966799105065`
- Offline **Veritas-Languages.html** from the 1.9.0 ZIP — `05e607f37e04c13d830935e20127eccf688e2da8563ce64877633b87d1bbd7be`

[Inspect Places-72](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#en) in the live demo or choose **Test AI** → **Same number, different places** offline. The small ZIP includes the interactive comparison. The full ZIP also includes the original journals, the answer key and the [offline verifier](../experiments/places/README.md).

For all twelve tasks, the interactive examples and the audit tools, [download Veritas-1.9.0.zip](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip), extract the whole folder and open **index.html**. The [single HTML dashboard](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.html) includes the five original task packets. The [versioned directory](https://github.com/tomasek98765-sys/veritas-table-bench/tree/downloads/v1.9.0) contains all four files and the checksum list.

Keep the [1.9.0 checksums](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) with your download. For the [original study release](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0), **Veritas-0.3.0.zip** has SHA-256 `93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a`.

After verifying the ZIP itself, [check a clean extraction](compatibility.md) with `python -IBS verify.py --strict --json` inside the extracted folder. The digest of **SHA256SUMS** inside it is separate from the digest of the external file listing the four downloads.

## One file

Save the versioned file and its **SHA256SUMS** together in a directory, for example **downloads/**. Keep their original names. The automatically generated GitHub source archives and the unversioned convenience copies have different names. Use the manifest from the same versioned directory.

With only a ZIP and a trusted checksum, a standard operating system command is enough. Compare the entire output digest with the entry for the exact filename. The commands below use the full 1.9.0 ZIP.

| System | Command |
| --- | --- |
| Windows PowerShell | `Get-FileHash downloads/Veritas-1.9.0.zip -Algorithm SHA256` |
| macOS | `shasum -a 256 downloads/Veritas-1.9.0.zip` |
| Linux | `sha256sum downloads/Veritas-1.9.0.zip` |

If you have a trusted checkout of the current verifier, use Python 3.10 or later. This also checks the contents without extracting files, executing the page or installing the wheel.

~~~sh
python -IBS tools/verify_release.py downloads --only zip
~~~

Use `--only languages` for the small ZIP, `--only html` for the classic dashboard or `--only wheel` for the Python package. The executable checker must come from a source you already trust. Never rely on a script taken from the same unverified download.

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

Přímo v prohlížeči si můžeš [vyzkoušet české demo](https://tomasek98765-sys.github.io/veritas-table-bench/#cs). Pro celou sadu offline si vyber **Veritas-1.9.0.zip**. Pod názvem **Source code (zip)** nabízí GitHub kopii repozitáře včetně [zdrojového kódu HTML](../Veritas-Languages.html).

Pro tři otázky nebo vlastní CSV ve 14 jazycích si [stáhni malý ZIP](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip). Ověř ho podle **SHA256SUMS**, rozbal a otevři **Veritas-Languages.html**. Jazyk změníš v horní nabídce. Stejný soubor najdeš ve složce **languages/** v celém ZIPu.

[Přehraj si chybu v citaci](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#cs) nebo zvol **Přehrát chybu AI** v offline aplikaci. Přepni mezi českou (s09) a anglickou (s10) otázkou, prohlédni si první odpovědi a zkus stejné zadání na vlastní AI. Jazyk rozhraní původní otázku nemění. Kontrola proběhne místně a po obnovení stránky se odpověď smaže. Zkus [rozpor mezi kódem a názvem](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s01#cs) nebo [ověř jednu odpověď bez internetu](replay-case.cs.md).

[Online demo](https://github.com/tomasek98765-sys/veritas-table-bench/blob/gh-pages/index.html) umožňuje také [zkontrolovat jedinou odpověď](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#cs) a [porovnat zveřejněné výsledky modelů](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#cs). Odpověď vyhodnotí přímo v prohlížeči. O tom, které službě s AI ukázkové zadání předáš, rozhoduješ ty. Na obrázku je jen skóre kvízu nebo výsledek kontroly jedné odpovědi. Před uložením či sdílením uvidíš náhled.

Odkazy na GitHub se v demu otevírají v nové kartě. Hlášení chyby předvyplní verzi, obrazovku a jazyk dema. U připomínky ke konkrétní otázce uvidíš před otevřením GitHubu téma, verzi a odkaz na veřejnou ukázku. Tvoje tabulka i odpověď zůstanou v prohlížeči. Před odesláním veřejného hlášení si zkontroluj, co do něj doplníš. Můžeš si také [přečíst výsledky bez JavaScriptu](model-results.cs.md) a oba soubory [znovu sestavit](../DEVELOPMENT.md#github-pages) pro porovnání jejich kontrolních součtů SHA-256.

- GitHub Pages **index.html** — `cf7d3186be8ec0fbf6a93f5c08b8fcba3b3526a6e0e2005de28f966799105065`
- Offline **Veritas-Languages.html** ze ZIPu verze 1.9.0 — `05e607f37e04c13d830935e20127eccf688e2da8563ce64877633b87d1bbd7be`

[Prohlédni si Places-72](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=cs#cs) v demu nebo zvol v místním souboru **Test AI** → **Stejné číslo, různá místa**. Malý ZIP nabízí interaktivní srovnání. Úplný ZIP navíc obsahuje původní deníky, klíč a [program pro přepočet](../experiments/places/README.md#česky).

Po kontrole celého ZIPu [ověř čistou kopii](compatibility.cs.md) příkazem `python -IBS verify.py --strict --json` z rozbalené složky. Otisk souboru **SHA256SUMS** uvnitř ZIPu se liší od otisku vnějšího seznamu čtyř souborů ke stažení.

Pro dvanáct sad zadání, interaktivní ukázky a ověřovací nástroje si [stáhni Veritas-1.9.0.zip](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip), rozbal celou složku a otevři **index.cs.html**. [Samostatné HTML](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.html) obsahuje pět původních sad. Ve [složce verze 1.9.0](https://github.com/tomasek98765-sys/veritas-table-bench/tree/downloads/v1.9.0) najdeš také wheel pro Python a kontrolní součty.

Spolu se souborem si ulož [kontrolní součty 1.9.0](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS). Pro [starší vydání](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0) má **Veritas-0.3.0.zip** SHA-256 `93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a`.

1. Do složky **downloads/** ulož soubor s číslem verze a soubor **SHA256SUMS** ze stejné složky dané verze. Ponech původní názvy. Automaticky vytvořený ZIP se zdrojovým kódem z GitHubu se od připraveného balíčku liší.
2. Použij [příkaz pro svůj systém](#one-file) a porovnej všech 64 znaků kontrolního součtu s důvěryhodným záznamem pro svůj soubor. Pokud už máš důvěryhodnou kopii aktuálního kontrolního programu, můžeš použít i Python 3.10 nebo novější.
3. Spusť příkaz níže. Pro malý ZIP použij `--only languages`, pro původní přehled zvol `--only html`, pro instalační balíček `--only wheel`. Máš-li celou sadu, vynech `--only zip`. Program navíc porovná vložená zadání i shodu kódu a dat v ZIPu a wheelu.

~~~sh
python -IBS tools/verify_release.py downloads --only zip
~~~

Kontrola nevypisuje obsah tabulek a nespouští stažený kód. Neshodu hlásí návratovým kódem **2**. Před otevřením souboru ji vyřeš. Samotná shoda se seznamem ze stejného místa neprokazuje původ souboru. Pokud máš nezávisle uložený otisk seznamu **SHA256SUMS**, zadej jej za `--manifest-sha256`.
