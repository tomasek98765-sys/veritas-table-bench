# Bring saved work forward from 1.x

[Česky](#přechod-z-verze-1x)

**Keep the original.** Open Veritas Studio and choose **1.x** at the top. Select a saved
language workspace, a guided test or a prompt comparison. The check runs on the device.
The file stays unchanged. Downloads are private and may include original inputs, names or
replies. Opening the check does not send anything to a model.

1. The original 1.9 validators rebuild the requests and check the exact saved bytes, version,
   answers and ordering. The receipt gives the original SHA-256, languages, counts of
   replies and exact passes per complete series. If any reader is unfinished, Studio shows
   progress only. Keep the original file to resume in 1.9.
2. **Save the original** produces an identical copy. Compare SHA-256 with the receipt
   before putting the backup away. Save the check separately. A digest detects a change
   relative to a trusted copy. It cannot authenticate who collected the replies.
3. **Save a 2.0 draft** copies the table verbatim when possible. The new question is a
   lookup of the first row by ID. Edit the filter, operation and citation rules before
   testing. It begins with zero responses. Previous results, reader names and prompt
   comparisons keep their original interpretation in 1.9.
4. If the editor has work in progress, save the draft as a separate file. Open it later
   in **Table Studio → Open file**. An untouched editor also offers a direct shortcut.
   If a label, ID, decimal or unit would change under the 2.0 rules, only the recovery
   check and original are available. For example, `Č1` is a valid legacy ID that cannot
   be copied exactly into the portable 2.0 identifier format. Studio will not rename it.

## Python and rollback

Use fresh output directories. Both commands operate without a network connection.

```sh
python -B -m veritas.studio recover test.json --out recovery
python -B -m veritas restore report.json --out classic-restore
```

The first command accepts `veritas-world-workspace-v1`, `veritas-guided-test-v1`,
`veritas-guided-test-v2` and `veritas-prompt-trial-v1` up to 12 MiB. It writes
`original.json`, `recovery.json`, `SHA256SUMS` and, if lossless, `studio.json`.
The second command is for complete, self-contained classic report archives.
Supply `--suite PATH` for a custom study when needed and `--source pdf` for a PDF run.
A redacted summary, screenshot, CSV or partial output is insufficient for restoration.
Verify the unmodified copy with its own reader. The [1.9 release](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v1.9.0)
and the included compatibility pages can still open their native files. Keep any associated
source tables and original suite alongside them.

From the source tree, `python -B -m tools.studio.bridge` checks the bundled reader against
the pinned original. `python -B -m tools.studio.history DOWNLOADS` needs the ten previously
downloaded stable 1.x folders. It checks each release against its pinned manifest, re-scores
the seven dashboards per release and tests round trips for each included language example.
It treats the old packages as data. The example introduced with 1.1 appears unchanged in
nine releases, so these copies provide one distinct source example. Additional automated
tests exercise partial, edited and damaged saves in multiple languages.

## Přechod z verze 1.x

V horní liště zvol **1.x** a vyber uložený projekt, test s průvodcem nebo porovnání pokynů.
Původní pravidla znovu ověří zadání i pořadí odpovědí. U nedokončeného testu uvidíš,
kolik odpovědí už máš. V rozpracovaném testu můžeš pokračovat v původní verzi.

1. **Uložit originál** stáhne přesnou kopii. Porovnej její otisk SHA-256 se záznamem
   kontroly. Originál i záznam uchovej v soukromí.
2. **Uložit návrh pro 2.0** vytvoří novou úlohu nad stejnými řádky. Začíná dotazem na
   první řádek podle ID. Změň otázku a pravidla podle potřeby. Odpovědi, jména a skóre
   zůstávají u původního zadání. Návrh otevřeš přes **Vlastní tabulka → Otevřít soubor**.
3. Pokud by se některý údaj musel upravit, například ID `Č1`, návrh nevznikne. Studio
   zachová původní soubor i výsledek kontroly. Rozpracovanou úlohu nepřepíše.

Pro projekty do 12 MiB slouží první příkaz výše. Na původní kompletní `report.json`
použij druhý. U vlastních sad může být potřeba cesta `--suite`. Pro původní běh nad PDF
přidej `--source pdf`. Samotný anonymizovaný přehled pro obnovu nestačí. Při návratu k 1.9
použij nezměněný soubor `original.json` a příslušnou původní sadu včetně tabulek.
