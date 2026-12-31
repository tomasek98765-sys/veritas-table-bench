# Five minutes with a first-time user

[Český postup](#pět-minut-s-novým-uživatelem) · [Participant card](../examples/studio/tryout/TASK.txt) · [Observer worksheet](../examples/studio/tryout/OBSERVER.html)

This is a proposed usability study. An empty worksheet, a scripted run through the interface and
model trials provide **zero participant observations**. The project has no contact list or automatic
collection. Invite volunteers only with the project owner's permission and after they opt in.

## Before the session

1. Aim for five adults using Studio for the first time, three who do not build evaluation tools
   and two developers. Seek a mix of phone and desktop use. This is a small diagnostic exercise.
   Anyone who helped build or prepare this test can rehearse it but cannot count as a participant.
2. Keep the candidate file fixed. Expand **Participant files** in the worksheet. Compare the
   displayed SHA-256 values with the actual `Veritas-Studio.html` and `TASK.txt` files.
   The worksheet records which build it is meant for. It cannot inspect the volunteer's copy. Use the same
   files for every session. If the screen cannot open, record setup trouble.
   Keep the same attempt. Do not replace it with an easier device.
3. Explain that you are testing the interface, participation is voluntary and someone can stop
   or withdraw their observation. Ask permission to observe and include anonymous totals.
   Collect no names, contact details, recordings, demographic data or personal files. No API,
   account, screen sharing service or internet connection is necessary.
4. Use only the bundled example. The participant gets a fresh Studio window on the default
   agent page in a language they understand, and only the task card. Keep these notes and the
   separate observer worksheet out of view. If the interface does not open, retain a setup
   failure with consent. Do not time a download.
5. The observer opens `OBSERVER.html` locally in their own window. Start a watch when the
   participant first sees the task. After five minutes stop, even if they are still working.
   Remain silent unless asked to clarify participation or accessibility arrangements. The
   interface's built-in help is available to everyone. No outside directions, second attempt,
   AI assistance or hints about specific controls before the cut-off.

## Using the local stopwatch

After permission, mark the consent box. Press **Start timer** as the volunteer sees the task.
Mark **First check** at the first qualifying verdict. Mark **Full task** when the explanation and
summary export are also complete. These buttons record the elapsed seconds only. You still decide
whether each criterion was met. If you help before the end, press **Stop** before offering the hint.
You may instead use your own watch and enter whole seconds rounded up. Leave missing milestones blank.

Review the form, set the outcome and select **Add observation**. Check **Session totals** and use
**Save totals · JSON** before closing the tab. Changes after a download require a fresh export.
**Clear current attempt** affects the open entry. **Remove** withdraws a completed one. The sheet
has no reload or import for individual records. Use a single private session for a cohort and keep
different visits separate if the tab closes. Do not average medians from different sessions.

## What counts

* **First check** is the primary outcome. Record the second when the participant sees a verdict
  on the original Aloe offer with value 490, unit CZK and citation P1. Either the example control
  or a manual response is valid. The answer key on its own does not count. A pass requires an
  observed verdict no later than 300 seconds, before any hint, with unchanged evidence rules.
* Studio offers a shortcut to try P1 and explains the eligible source after the verdict.
  This exercise measures whether a newcomer can find, use and interpret that feedback.
  Ask for their own explanation. It cannot establish independent table-reading ability.
* Separately note whether they explain that P1 is excluded although its price matches and
  identify P2, then export a summary without private data. A full success needs the verdict,
  both explanation elements and that export, unaided, within the same five minutes. Saving a
  raw project does not qualify. Check locally without keeping their file.
* If someone asks for help, offer it after the trial. A hint given early disqualifies later
  milestones from unaided completion. Do not discard earlier successes. Count setup failures,
  timeouts and unfinished tasks among all consenting participants. Withdrawing consent removes
  the observation. Do not enter a rehearsal or duplicate participant.
* Keep the time of each first verdict, the time of full completion if achieved and the first
  obstruction on the observer's screen only until the session batch has been checked. The
  optional download contains counts, median unaided times for successful cases, grouped obstacles,
  the Studio version and the two expected file hashes. Even grouped totals can identify a volunteer in
  a small cohort. Keep them private. No participant-level rows, timestamps, account data or event logs
  are stored automatically. Close the page to clear it. Delete the local aggregate if consent is
  withdrawn while observations are still identifiable. Never publish without permission.
* Report numerator, actual denominator, number of first-time non-developers, number who saw
  an unaided verdict, number who finished the full exercise and median time among those who
  succeeded. Report failures too. Keep technical interruptions visible. Do not treat five people
  as a representative population. If two people get stuck at the same step, or if anyone
  inadvertently exports private data, investigate before inviting another cohort.

## Pět minut s novým uživatelem

Tento návod je návrh zkoušky. **Počet účastníků na začátku je nula.** Průchod automatickým
testem není záznam dobrovolníka. Oslovení lidí vyžaduje souhlas vlastníka projektu. Účast je
dobrovolná a každý může svůj záznam odvolat.

1. Počítej s pěti dospělými, kteří Studio dosud nepoužili. Ideálně tři běžní uživatelé a dva
   vývojáři. Zkus zahrnout telefon i počítač. Nezapočítávej lidi, kteří připravovali test.
2. Pro všechny použij přesně stejný soubor. Rozbal **Soubory pro účastníky** a porovnej uvedené
   kontrolní součty SHA-256 s použitou stránkou `Veritas-Studio.html` a zadáním `TASK.txt`.
   Formulář ukazuje očekávanou verzi. Sám neověří, co účastník otevřel. Získej
   souhlas s pozorováním a anonymním součtem. Nepořizuj nahrávky, nesbírej osobní údaje.
3. Dobrovolníkovi ukaž jen kartu `TASK.txt` a čerstvě otevřené Studio na výchozí stránce
   s fakturami. Vyber srozumitelný jazyk. Načítání souboru se neměří. Pokud otevření selže,
   ponech se souhlasem účastníka záznam o technické překážce. Pokus nenahrazuj.
4. Vlastní formulář `OBSERVER.html` nech stranou. Zapni stopky, jakmile dobrovolník poprvé
   uvidí zadání. Zastav je nejpozději po pěti minutách. Použij pouze vestavěnou ukázku.
   Nápověda v aplikaci je přípustná. Nenaváděj člověka na tlačítka. Při dřívější pomoci
   už další výsledky nezapočítej jako samostatnou práci. Dřívější úspěchy zachovej.
5. Hlavní údaj je čas, kdy dobrovolník uvidí kontrolu odpovědi 490 CZK s citací P1
   na původní úloze Aloe. Platí ruční zadání i ukázkové tlačítko. Pouhé zobrazení klíče
   nestačí. Zvlášť sleduj vysvětlení, že P1 je přes správnou cenu vyloučený a správný je P2.
   Studio nabízí tlačítko pro vyzkoušení P1 a ve výsledku samo vysvětluje volbu zdroje.
   Sleduj, jestli se člověk k vysvětlení dostane a popíše ho vlastními slovy.
   Z této zkoušky nelze vyvozovat samostatnou schopnost číst neznámou tabulku.
   Úplné dokončení znamená navíc export souhrnu bez soukromých dat do stejného limitu.
   Uložení celého projektu nestačí. Soubor jen zkontroluj na místě.
6. Zaznamenej první překážku. Zahrň i nedokončené pokusy, vypršení času a technické potíže.
   Při odvolání souhlasu odstraň záznam a přepočítej souhrn. Formulář nic neodesílá a po
   zavření se vymaže. Souhrn obsahuje součty, mediány časů úspěšných pokusů, označení verze
   a kontrolní součty stránky a zadání. I podle součtů se dá v malé skupině někdy poznat člověk.
   Ulož je soukromě a nezveřejňuj bez svolení.
7. Uveď skutečný počet účastníků, kolik jich byli začátečníci, kolik zvládlo první kontrolu
   a kolik celé zadání. Připoj počet nedokončených a medián časů úspěšných. Pět lidí stačí
   k hledání překážek, zobecňování by bylo zavádějící. Pokud se dva lidé zaseknou na stejném
   místě nebo kdokoli omylem vyveze soukromá data, prověř příčinu před dalším kolem.

### Stopky ve formuláři

Po souhlasu zaškrtni příslušné pole. Jakmile účastník uvidí zadání, zvol **Spustit stopky**.
Při prvním vyhovujícím výsledku stiskni **První kontrola**. Po vysvětlení a uložení souhrnu zvol
**Celá úloha**. Stopky vyplní jen časy. O splnění kroků rozhoduješ ty. Před poskytnutím nápovědy
zvol **Zastavit**. Použít můžeš i vlastní stopky a časy zadat ručně. Zaokrouhli nahoru na celé
sekundy a nevyplňuj čas kroku, který účastník sám v limitu nezvládl.

Zkontroluj údaje a stiskni **Přidat pozorování**. Volba **Vymazat tento pokus** smaže rozpracovaný
vstup. Tlačítko **Odstranit** vyřadí už započítané pozorování. Před zavřením karty zvol
**Uložit souhrn · JSON**. Po změně ulož nový souhrn a starý odstraň. Z tohoto souboru nelze
obnovit jednotlivé pokusy. Pokud kartu mezi návštěvami zavřeš, vyhodnoť skupiny odděleně.
Mediány různých skupin neprůměruj.
