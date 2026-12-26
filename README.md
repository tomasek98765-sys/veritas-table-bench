# Veritas Table Bench

**[Download the full ZIP · 1.0.0](Veritas.zip?raw=1)** · [Standalone dashboard](Veritas.html?raw=1) · [SHA-256](SHA256SUMS)

Extract the full folder. Open **index.html** to start without an account. For a new evaluation, send only the assigned task and the applicable data credit to the reader. The full ZIP includes answer keys.

**[Stáhnout celý ZIP · 1.0.0](Veritas.zip?raw=1)** · [Samostatný panel](Veritas.html?raw=1) · [Kontrolní součty](SHA256SUMS)

Rozbal celou složku a otevři **index.cs.html**. Nepotřebuješ účet. Pro nové měření dej modelu jen přidělené zadání a příslušné údaje o zdrojích. Celý ZIP obsahuje i správné odpovědi.

## 1.0.0

[ZIP](v1.0.0/Veritas-1.0.0.zip?raw=1) · [HTML](v1.0.0/Veritas-1.0.0.html?raw=1) · [Python 3.10+ wheel](v1.0.0/veritas_table_bench-1.0.0-py3-none-any.whl?raw=1) · [SHA-256](v1.0.0/SHA256SUMS)

Start with **Try three questions**. Find the right citation when two rows have the same value, handle a conflict and decide when a name is missing. **Use your CSV** and **Open a result** take you directly to the right dialog. These examples work offline.

To compare two lookup rules, run `python -IBS Lab.py practice --out trial --lang en` with Python 3.10+ and open **trial/result/index.html**. Both rules pass all eight ordinary lookups. Over all 24 cases one scores 12 and the other 24. This is a practice exercise. The [Lab guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/v1.0.0/docs/lab.md) covers your own comparison. You can now [verify both returns before grading](https://github.com/tomasek98765-sys/veritas-table-bench/blob/v1.0.0/docs/returns.md) using checksums recorded separately by the operators.

The ZIP includes twelve replication packets, archived responses, attribution and answer keys. Send operators only their own assignments and appropriate data credits. A clean extraction supports `python -IBS verify.py --strict --json`. Study scoring stays at 0.3.0. Historical checks replay the seven dashboard panels from each stable download from 0.3.0 through 0.9.0.

Začni volbou **Zkusit tři otázky**. Najdi správnou citaci u dvou stejných hodnot, vyřeš rozpor a poznej, kdy hledaný název chybí. Volby **Vlastní CSV** a **Otevřít výsledek** vedou přímo do příslušného dialogu. Ukázky fungují bez připojení.

S Pythonem 3.10 nebo novějším spusť `python -IBS Lab.py practice --out trial --lang cs` a otevři **trial/result/index.cs.html**. Obě pravidla zvládnou všech osm běžných dotazů. Ze všech 24 případů zvládne první pravidlo 12 a druhé 24. Jde o cvičení. Pro vlastní porovnání použij [návod Lab](https://github.com/tomasek98765-sys/veritas-table-bench/blob/v1.0.0/docs/lab.cs.md). Nově lze [před hodnocením ověřit obě sady odpovědí](https://github.com/tomasek98765-sys/veritas-table-bench/blob/v1.0.0/docs/returns.cs.md) podle odděleně uložených otisků z doby před odevzdáním.

ZIP obsahuje dvanáct sad pro zopakování měření, původní odpovědi, zdroje dat i řešení. Při sběru předej každému jen jeho zadání a údaje o zdrojích. Čistou kopii ověříš příkazem `python -IBS verify.py --strict --json`. Jádro pro hodnocení studií zůstává ve verzi 0.3.0. Zpětnou kompatibilitu ověřuje přepočet sedmi přehledů v každé stabilní verzi od 0.3.0 do 0.9.0.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/d1489df9e1d90d9e5a3d3e16286876f8400122ba) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/d1489df9e1d90d9e5a3d3e16286876f8400122ba/docs/compatibility.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/d1489df9e1d90d9e5a3d3e16286876f8400122ba/docs/compatibility.cs.md)

## 0.9.0

[ZIP](v0.9.0/Veritas-0.9.0.zip?raw=1) · [HTML](v0.9.0/Veritas-0.9.0.html?raw=1) · [Python 3.10+ wheel](v0.9.0/veritas_table_bench-0.9.0-py3-none-any.whl?raw=1) · [SHA-256](v0.9.0/SHA256SUMS)

In the extracted ZIP run `python -IBS Lab.py practice --out trial --lang en` with Python 3.10+ and open **trial/result/index.html**. Pause and resume a rehearsal, review the first replies and reproduce every result file. In this example two scripted rules pass all eight ordinary lookups. The ID-only rule gets just 12 out of 24 overall. All 12 wrong numbers appear in the cited row. The second rule checks both ID and name and passes 24 out of 24. This is a software exercise. For your own comparison, prepare a review sheet, register two separate assignments on fresh data and import the two returns in order. The program runs offline and makes no provider calls.

V rozbaleném ZIPu spusť s Pythonem 3.10 nebo novějším `python -IBS Lab.py practice --out trial --lang cs` a otevři **trial/result/index.cs.html**. Cvičení můžeš přerušit, obnovit a z původních odpovědí ověřit každý soubor výsledku. Obě pravidla zvládnou všech osm běžných dotazů. Pravidlo pracující jen s kódem ale celkem uspěje jen ve 12 z 24 případů. Všech 12 chybných čísel je přitom v citovaném řádku. Pravidlo s kontrolou kódu a názvu uspěje ve všech 24 případech. Jde o ukázku fungování programu. Pro vlastní měření připrav nezávislou kontrolu řešení, zaregistruj dvě oddělená zadání na nových datech a načti obě sady odpovědí v daném pořadí. Program pracuje bez připojení a nevolá žádného poskytovatele.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/32e95ce02570a721173fa61a4d2b73fa05d81f3f) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/32e95ce02570a721173fa61a4d2b73fa05d81f3f/docs/lab.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/32e95ce02570a721173fa61a4d2b73fa05d81f3f/docs/lab.cs.md)

## 0.8.0

[ZIP](v0.8.0/Veritas-0.8.0.zip?raw=1) · [HTML](v0.8.0/Veritas-0.8.0.html?raw=1) · [Python 3.10+ wheel](v0.8.0/veritas_table_bench-0.8.0-py3-none-any.whl?raw=1) · [SHA-256](v0.8.0/SHA256SUMS)

Check a task for reused questions, tables and row identities before collecting replies. Use **overlap/Veritas-Overlap.pyz** offline or install the wheel and run **veritas-overlap**. In the exercise, renaming documents and reversing rows hides all 96 matches from an exact prompt check. Comparing content finds all 96. The twelve public packets contain 11,680 requests but 10,816 distinct prompts. All 864 Depots prompts also appear in Wordings. Explore 132 directed comparisons and save a digest to check the report again. These checks use no answer key. They cannot establish independence or exclude prior exposure. No new model runs.

Před sběrem odpovědí zkontroluj opakované otázky, tabulky a řádky. Stačí Python a soubor **overlap/Veritas-Overlap.pyz**. Po instalaci balíčku wheel lze použít i **veritas-overlap**. Po přejmenování dokumentů a obrácení řádků nenajde přesná shoda zadání žádnou z 96 kopií. Kontrola obsahu odhalí všech 96. Dvanáct veřejných sad obsahuje 11 680 požadavků a 10 816 různých zadání. Všech 864 zadání z Depots se opakuje ve Wordings. Projdi si 132 směrových porovnání a ulož si kontrolní součet. Kontrola nepotřebuje řešení, ale nemůže prokázat nezávislost sad ani vyloučit dřívější přístup k datům. Žádné nové měření modelů.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/5802a710c2ec85dddf01d852515fd00dd78ef953) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/5802a710c2ec85dddf01d852515fd00dd78ef953/docs/overlap.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/5802a710c2ec85dddf01d852515fd00dd78ef953/docs/overlap.cs.md)

## 0.7.0

[ZIP](v0.7.0/Veritas-0.7.0.zip?raw=1) · [HTML](v0.7.0/Veritas-0.7.0.html?raw=1) · [Python 3.10+ wheel](v0.7.0/veritas_table_bench-0.7.0-py3-none-any.whl?raw=1) · [SHA-256](v0.7.0/SHA256SUMS)

Find lost passes behind a higher score. Select a count in **explore/Pairs.html** to see matching IDs. Two optional checks catch regressions and new unsupported numbers. On the same 576 Districts requests, the archived GRU run gained 63 passes, lost 32 and introduced 42 unsupported numbers compared with Window 6. On 288 Czech and English pairs, 45 became correct in both languages and nine lost that result. Two switched the only correct language. This reanalysis uses the original first attempts from two small local language models.

Najdi zhoršení skrytá za lepším skóre. V **explore/Pairs.cs.html** vyber počet a otevři ID odpovědí. Dvě volitelné kontroly zachytí ztracené body a nová nepodložená čísla. Na stejných 576 dotazech ze studie Districts model GRU oproti Window 6 opravil 63 odpovědí, u 32 dříve správných chyboval a uvedl 42 nových nepodložených čísel. Z 288 česko-anglických dvojic bylo 45 nově správně v obou jazycích, u devíti dalších tento úspěch zmizel. U dvou se změnil jediný správný jazyk. Rozbor vychází z původních odpovědí dvou malých místních jazykových modelů.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/3c706457b483b2cdef63e64c1f258c5c9f79cce6) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/3c706457b483b2cdef63e64c1f258c5c9f79cce6/docs/paired-review.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/3c706457b483b2cdef63e64c1f258c5c9f79cce6/docs/paired-review.cs.md)

## 0.6.0

[ZIP](v0.6.0/Veritas-0.6.0.zip?raw=1) · [HTML](v0.6.0/Veritas-0.6.0.html?raw=1) · [Python 3.10+ wheel](v0.6.0/veritas_table_bench-0.6.0-py3-none-any.whl?raw=1) · [SHA-256](v0.6.0/SHA256SUMS)

Try a four-row CSV and change a value the reader should ignore. In the new **Values-96** exercise, two small local language models each answered all 32 ordinary lookups correctly. Both gave a number on all 32 missing-name questions. Checking the value and unit against a cited row would have accepted **60 of those 64 errors**. Inspect all 192 original attempts in English or Czech and rerun them offline. This is a development exercise on fictional rows. The separate practice page uses two scripted controls.

Vyzkoušej CSV se čtyřmi řádky a změň hodnotu, kterou má model vynechat. V nové úloze **Values-96** každý ze dvou malých místních jazykových modelů správně vyřešil všech 32 běžných dotazů. Oba vrátily číslo u všech 32 dotazů na chybějící název. Kontrola čísla a jednotky proti citovanému řádku by přijala **60 z těchto 64 chyb**. Všech 192 původních odpovědí si můžeš prohlédnout česky i anglicky a běh zopakovat offline. Jde o vývojové cvičení s fiktivními daty. Na samostatné cvičné stránce odpovídají dva programy s pevnými pravidly.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/299f20f94aea7f562f79cb01a35b7ea692d57f90) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/299f20f94aea7f562f79cb01a35b7ea692d57f90/docs/value-probe.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/299f20f94aea7f562f79cb01a35b7ea692d57f90/docs/value-probe.cs.md)

## 0.5.0

[ZIP](v0.5.0/Veritas-0.5.0.zip?raw=1) · [HTML](v0.5.0/Veritas-0.5.0.html?raw=1) · [Python 3.10+ wheel](v0.5.0/veritas_table_bench-0.5.0-py3-none-any.whl?raw=1) · [SHA-256](v0.5.0/SHA256SUMS)

Check first replies without opening the answer key. The new **review/Veritas-Queue.pyz** and **veritas-review** command separate visible problems from cases that need judgment. Try both settings on 576 original replies from each of two small local readers. With the verified exclusion profile, the GRU queue flags 142 of 144 mistakes and puts the other two first. With whole questions the first 42 checks catch only two mistakes, compared with ten by ID. The original scores stay unchanged. These examples describe the two small readers only.

Prověř první odpovědi bez klíče. Nový nástroj **review/Veritas-Queue.pyz** a příkaz **veritas-review** oddělí viditelné chyby od případů k posouzení. Na každém ze dvou malých místních modelů si můžeš vyzkoušet obě nastavení na 576 původních odpovědích. S ověřenými pravidly pro vynechání řádku našla kontrola u GRU 142 ze 144 chyb a zbývající dvě zařadila na začátek. Při čtení celé otázky odhalilo prvních 42 kontrol jen dvě chyby, řazení podle ID deset. Původní skóre se nemění. Závěry platí jen pro uvedené malé modely.

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/3075278113130eef8cc1d364b73e0ffff013a02c) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/3075278113130eef8cc1d364b73e0ffff013a02c/docs/queue.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/3075278113130eef8cc1d364b73e0ffff013a02c/docs/queue.cs.md)

## 0.4.0

[ZIP](v0.4.0/Veritas-0.4.0.zip?raw=1) · [HTML](v0.4.0/Veritas-0.4.0.html?raw=1) · [Python 3.10+ wheel](v0.4.0/veritas_table_bench-0.4.0-py3-none-any.whl?raw=1) · [SHA-256](v0.4.0/SHA256SUMS)

[Source commit](https://github.com/tomasek98765-sys/veritas-table-bench/commit/a0de29fd2afb08130d169f18f1c2998f3f223caf) · [English guide](https://github.com/tomasek98765-sys/veritas-table-bench/blob/a0de29fd2afb08130d169f18f1c2998f3f223caf/docs/research.md) · [Český návod](https://github.com/tomasek98765-sys/veritas-table-bench/blob/a0de29fd2afb08130d169f18f1c2998f3f223caf/docs/research.cs.md)

Use only the relevant **explore/reader-tasks/** packet for a reader. Keep the corresponding Czech Statistical Office credit alongside the packet. The full ZIP includes answer keys. The tasks overlap. Report each study separately.

Pro měření předej pouze příslušnou sadu z **explore/reader-tasks/**. U dat ČSÚ přilož odpovídající soubor s uvedením zdroje. Celý ZIP obsahuje i správné odpovědi. Sady se překrývají, proto výsledky uváděj samostatně.

## 0.3.0

[ZIP](v0.3.0/Veritas-0.3.0.zip?raw=1) · [HTML](v0.3.0/Veritas-0.3.0.html?raw=1) · [Python 3.10+ wheel](v0.3.0/veritas_table_bench-0.3.0-py3-none-any.whl?raw=1) · [SHA-256](v0.3.0/SHA256SUMS)

Source commit `8987f4a8a0368ae62cac5292fee4246539041774`

Two local classifiers ran on four public studies. The studies overlap. Keep the scores separate. The Czech public data task includes credit to the Czech Statistical Office.

Oba místní klasifikátory jsme vyhodnotili ve čtyřech veřejných studiích. Sady se překrývají, proto jejich výsledky nesčítej. U českých veřejných dat najdeš uvedený zdroj ČSÚ.

## 0.3.0.dev10

[ZIP](v0.3.0.dev10/Veritas-0.3.0.dev10.zip?raw=1) · [Python wheel](v0.3.0.dev10/veritas_table_bench-0.3.0.dev10-py3-none-any.whl?raw=1) · [SHA-256](v0.3.0.dev10/SHA256SUMS)

Earlier preview · Open **START.html**. Dřívější ukázka · Otevři **START.html**.
