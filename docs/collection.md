# Complete offline collection for Veritas 0.3.0

This page describes the earlier five-task package. The [research collection](research.md) adds two language model studies and seven individually verified task downloads in total. [Český návod](research.cs.md)

The collection combines the unchanged 0.3.0 evaluation package, a retrospective [citation review](citations.md), [assignment checks](assignments.md) and operator tools. The companion checkout has its own commit. The nested ZIP and wheel retain their original version and content.

## One download

Extract the complete ZIP first. Open **index.html** in English or **index.cs.html** in Czech. The start pages and six guides work offline without JavaScript. The interactive reports need JavaScript. The example links to a stored first reply from the Czech statistical pilot. The code specifies Plzeň-jih, the name specifies Plzeň-sever and the question explicitly excludes Plzeň-město. The correct response flags the conflict and cites both requested rows.

- **explore/** contains the study pages and five public reader ZIPs. The six-phrasing page is a checked replay under a retrospective plan. The original request set overlaps that study.
- **audit/** contains the exact benchmark ZIP, a standalone citation inspector, the source credit, saved verdicts and a second scoring implementation. The comparison was specified after the original scores and examples were known.
- **developer/** is the complete source snapshot for the companion tools. Run the commands in the [assignment guide](assignments.md) here.
- **reader-demo/** is a practice exercise. **share/** contains the two small ZIPs and the original wheel. Only the **operator** ZIP is the code-only distribution. Keep the wheel, the rest of this collection, reference files and all reports away from blind readers.

## Check an extracted copy

From the top of a trusted extraction with Python 3.10 or newer, run these commands. A checksum comparison cannot authenticate an untrusted download. Compare the ZIP digest against a trusted separate record first.

~~~sh
python -IBS verify.py
cd audit
python -BS -m tools.package_citations --check
cd ../reader-demo
python -BS -m tools.assignment_demo
cd ../developer
python -BS -m unittest discover
~~~

The first command checks every listed file without executing the reports or importing the package. Pass `--manifest-sha256` with an independently saved digest of **SHA256SUMS** for a pinned check. Extra files including your later runs are outside the check. Run the exercise once per fresh workspace. The code records 80 attempts. The 32 exact answers are verified separately by the evaluator. With `-S` the tests skip optional integrations when dependencies are unavailable. Remove `-S` to include installed libraries. Supported local entry points and the browser checks are documented in [DEVELOPMENT.md](../DEVELOPMENT.md).

## Rebuild from the companion Git checkout

Use the exact companion commit named in **BUILD.txt**. A clean Git checkout and these two trusted, frozen files in one directory are required. No hosted service or model call is involved.

| File | SHA-256 |
| --- | --- |
| Veritas-0.3.0.zip | `93218d9d50d9dfa050471470bb6b4343e51654ea54ae4eeea56b99906977fd7a` |
| veritas_table_bench-0.3.0-py3-none-any.whl | `bea74e49e29ba543f7c4a4da4035e20f0f09d9876e04e5b73c628c54c61777ef` |

~~~sh
python -BS -m tools.collection --release ../frozen --out runs/complete
~~~

The builder checks the two inputs, compares all package and evidence paths with the original ZIP, regenerates the citation supplement and operator ZIPs, repeats scoring on the recorded six-phrasing replies and checks the resulting page against its earlier digest. It validates local links, fragments and embedded task downloads before writing a complete ZIP and SHA256SUMS. The ZIP uses fixed paths, permissions, member order and dates. Different compression library versions can still change compressed bytes. Compare file contents and manifests when moving across platforms.

## Česky

Rozbal celý ZIP a otevři **index.cs.html**. Na první stránce uvidíš otázku na věk obyvatel i řádky tří okresů. Rozbor chyby je v [českém návodu ke kontrole citací](citations.cs.md). Vlastní sběr popisuje [postup pro hodnotitele](assignments.cs.md) a [návod pro obsluhu](operator.cs.md). Pro slepé měření předej jen samostatný balíček **operator**, vybrané zadání a nezávisle ověřený otisk. V úplné kolekci i v souboru wheel jsou správné odpovědi.

V hlavní složce důvěryhodné kopie ověř soubory příkazem `python -IBS verify.py`. Ukázku spusť ve složce **reader-demo** příkazem `python -BS -m tools.assignment_demo --cs`. Výsledky přibalených klasifikátorů nepředstavují měření jazykových modelů. Kontrola otisku dokládá shodu obsahu. Ověření autora, původu měření a skutečného nastavení vyžaduje samostatné podklady.
