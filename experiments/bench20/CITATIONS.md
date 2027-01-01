# Citation checks with a fixed amount

[Česky](#dva-testy-citací) · [Frozen protocol](CITATION-PROTOCOL.md) · [Plan](citation-plan.json) · [First replies](../../veritas/studio/web/citation-pilot.json)

## Try the two checks

Open **Benchmark → Citation checks**. The top panel fixes the correct amount and lets you
edit the citations. The cards beneath it replay the first model outputs. Clicking a row
never changes those recordings. **Export** offers the current baseline prompt separately
from the full study. Original inputs and replies are in English.

1. **Sum.** Add only the two counters, 120 + 80 = 200 CZK. R2 already shows 200, but it
   is a summary. R2 alone fails. R1 alone fails. R1 and R3 together pass in either order.
   Adding R2 to that proof makes it fail again.
2. **Date exception.** Both rows show a day pass costing 90 CZK. Keep R1 selected. It
   fails on 1 June 2026 and passes on 2 June. R2 does the reverse. Citing both always fails
   on these dates because one row is suspended. The amount and the row data stay fixed.

These checks implement [two suggestions from Kreout](https://discuss.huggingface.co/t/right-number-wrong-row-would-your-table-qa-metric-catch-it/194910/9).
The examples were written for this test. Each date exception is explicit and applies on a
single calendar day. The evaluator does not interpret prose or decide whether a source is true.

## What the models actually returned

The inputs and reference answers were fixed before this run. Each cell represents the
first response from one local Qwen2.5 Instruct Q8_0 configuration. The last column changes
the instruction for the smaller model. An invalid reply has no graded value, unit or citations.

| Request | Required answer | 0.5B | 1.5B | 0.5B with reminder |
| --- | --- | --- | --- | --- |
| counter-total | 200 CZK · R1, R3 | 100 CZK · R1, R2, R3 | 280 CZK · R1, R2, R3 | 120 CZK · R1 |
| pass-01 | 90 CZK · R2 | invalid reply | 90 CZK · R1, R2 | invalid reply |
| pass-02 | 90 CZK · R1 | 90 CZK · R2 | 90 CZK · R1, R2 | invalid reply |

**Three replies had the right amount and unit but failed on the date exception.** The 1.5B
model cited both rows on both days, so the extra citation invalidated each answer. The 0.5B
baseline cited just the suspended row on the second day. All three sums were numerically wrong.
The correct sum with only a summary citation is a controlled example. No model returned that
specific failure in this run.

All nine attempts failed the full check. The first failure was a wrong value in three cases,
a date exception in three and an invalid reply in three. The first failure categories are
exclusive. A reply can have additional errors. Both date questions use the same rows. The
questions are known development examples with no independent human validation. These nine
replies remain separate from the original 90 and support no model ranking, general error
rate or assessment of models that were never run here.

## Verify the evidence offline

From a checkout containing this supplement, run the following without model weights.

~~~sh
python -BS -m experiments.bench20.citation_cases plan
python -BS -m experiments.bench20.citation_cases audit
python -B -m unittest tests.test_studio_citations tests.test_studio_citation_pilot
python -BS -m veritas.studio.webpage --citations citation-preview.html
~~~

Node.js enables the independent JavaScript checks. The [table guide](../../docs/studio-tables.md#date-exceptions-and-complete-proofs)
rebuilds the questions from CSV. For a fresh replication follow the [protocol](CITATION-PROTOCOL.md)
in a new directory. The plan was saved locally before inference.
Its file SHA-256 is `c376aefbe07bb102b1d399ad4eaa1ba6342549f11e370768cff2f82771d06cc1`.
The original record file has SHA-256 `51999b06e295cfe19bd4aa3a3d2ca7d803dab4e0911ee37f48282fa565683128`.
The canonical content inside that file has SHA-256 `068881a8d7d478fb34e3e71142fddb70d9a62ae9c3dad53ec918a489556af2ba`.
These digests detect changes. They cannot authenticate authorship or establish the run time.

## Dva testy citací

V nabídce **Benchmark → Testy citací** si nahoře vyzkoušej vlastní výběr řádků.
Částka je zadaná správně. Dole jsou přesné první odpovědi modelů. Výběr řádků je nemění.

- **Součet.** Pokladny R1 a R3 mají 120 a 80 Kč. Samotný řádek R2 s denním součtem 200 Kč
  výpočet nedokládá. Vyber jen R1 a R3. Na pořadí nezáleží.
- **Výjimka podle data.** Obě jízdenky stojí 90 Kč. Nech vybraný řádek R1 a přepni datum
  z 1. na 2. června 2026. První den je platný pouze R2, druhý pouze R1.

Ve třech skutečných odpovědích souhlasila cena i jednotka, ale model uvedl neplatný
řádek. Ve třech dalších odpovědích se spletl už v součtu. Poslední tři odpovědi měly
neplatnou strukturu, takže jejich čísla ani citace nehodnotíme. Příklad se správným
součtem a chybnou citací je připravená zkouška, takovou odpověď žádný z modelů nevrátil.
Dvojice s datem používá stejná data. Jde o vývojové příklady bez nezávislé kontroly lidmi.
Devět pokusů evidujeme odděleně od původních devadesáti.
