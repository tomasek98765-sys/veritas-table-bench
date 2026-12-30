# Places-72 · Can an evidence reminder transfer to real place estimates?

[Česky](#česky) · [Data](places.csv) · [Plan](plan.json) · [Requests](requests.jsonl) · [Separate key](reference.jsonl)

This is the design for a prospective comparison. A prepared packet alone provides no model results. Record a public revision and the independently checked plan hash before collecting any study responses.

## Data

Two places called Aurora city share the same July 1, 2025 population estimate of **1,643**. Minnesota has code `2702872`, Texas has `4804672`. A response to a Minnesota lookup needs the Minnesota row. For the Minnesota code paired with the full Texas label, the expected decision is `conflict` with both codes and no number.

Source: U.S. Census Bureau, Population Division, [Vintage 2025 subcounty population estimates](https://www.census.gov/data/datasets/time-series/demo/popest/2020s-total-cities-and-towns.html), released May 2026. Use the [national file](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv) and [layout, pages 1–2](https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2025/SUB-EST2025.pdf). The source contains estimates using boundaries as of January 1, 2025. The 12 selected public observations retain their source identifiers and the one-based CSV record number, including the header. Veritas selected the subset, built the questions and assigned the string unit `people`. The Census Bureau does not endorse this benchmark.

1. Restrict to `SUMLEV=162` (19,483 incorporated places). Group by exact `NAME` and `POPESTIMATE2025`. Take every group with multiple entries. There are three pairs across states, with estimates of 1,643 (Aurora), 45 (Clayton) and 124 (Ward).
2. In each pair of states choose the alphabetically first other shared name with the same final designation (city or town), unique within both states, and two estimates distinct from each other and the shared value. Combine the two-digit `STATE` and five-digit `PLACE` as text. Use `NAME (STNAME)` as the full label. State alone cannot disambiguate every other record in the national file.
3. [Aurora](aurora.csv), [Clayton](clayton.csv) and [Ward](ward.csv) each trace a square of two names by two states. Rotate or reverse the square as specified in [source.py](source.py). Each adjacent conflict changes one component. Exactly one conflict per table concerns two rows with the same numeric estimate. Unknown questions use a deliberately absent selector. No missing or conflicting data is attributed to the source agency.

Run `python -BS -m experiments.places.source sub-est2025.csv SUB-EST2025.pdf` with the two original files. The check verifies both hashes and re-extracts all 12 rows. `python -BS -m experiments.places.register` checks the smaller included extract, source code, task balance, previous-suite overlap, bilingual alignment, answer key and prompt hashes offline.

## Design

Use the text track with all 12 cases in each table, once in Czech and once in English. Each table has four lookups, four conflicts and four missing selectors. Each language uses its own instructions. Labels, units and codes are identical across translations. A is the ordinary prompt in 1.6.0. B adds the existing [Anchor reminder](../anchor/notes.json), with the exact visible question ID. No changes to the question, row order or scoring key. B changes both instruction content and length. It was designed before this dataset was selected.

The three weight files use Q4_K_M. See the [plan](plan.json) for exact revisions, runtime and SHA-256 values. Compare SmolLM3 3B and Qwen3 4B and 8B as three concrete configurations. Tokenizers, size, training and language support differ. The common single-user ChatML wrapper and JSON grammar constrain the output. This is a test of direct replies under those constraints. There is no unconstrained reasoning stage. Do not rank model families or infer the effect of parameter count.

## Collection rule

- Verify all inputs and record the registration revision and UTC observation before inference. Issue fresh reader folders with `python -BS -m experiments.places.register --out READERS`. The operator gets the requests, plan, decoder and reader code. Keep the key and scoring code outside. This separation limits accidental exposure. Public data and a public key cannot prove absence from training.
- Check every model and every frame first. Take one response per model in S, M, L order. Only then complete each journal in the same model order, in consecutive blocks as needed. The fixed SHA-256 order interleaves A and B. Use fresh contexts, one attempt, no tools, feedback, editing or retries. Log the start before generation and flush the original reply, completion reason and token count. A length stop stays in the sample.
- On a missing end, stop that reader, retain the incomplete evidence and withhold the primary comparison. A clean prefix may continue only at its next request. If any reader cannot finish, describe the partial inventory separately. Never fill gaps or replace configurations.

## Evaluation rule

The primary result is the change in exact passes from A to B across **216 matched pairs** (36 selectors × 2 languages × 3 configurations). This requires 432 first replies. Keep every failure in the denominator. The strict result requires the question ID, status, value, unit and citations. A correct number with the wrong source fails. Report passes on both, gains, losses and failures on both.

Also report by configuration, language, table, target and equal-value conflict. Separate invalid format, wrong ID, budget stop, citation error and unsupported number. Recount visible unsupported numbers in otherwise valid wrong-ID replies separately. Never guess at malformed content or repair a result. Show any losses hidden by aggregation and the range of net changes when omitting one table at a time. Three selected tables do not support population inference. Translations and models share the same selectors.

Treat B as a candidate for another independent test only if exact passes rise overall, no configuration, language, table or target loses net passes, invalid replies do not increase and no new strict or visible unsupported number appears. Otherwise retain A and review the paired errors. There is no automatic production approval.

## Česky

Plán měří, zda se dřívější připomenutí pravidel pro citace osvědčí na nových veřejných datech. Samotná příprava otázek nedokládá výkon žádného modelu. Před prvním pokusem je nutné zveřejnit plán a nezávisle zkontrolovat jeho otisk.

Z odhadů počtu obyvatel amerického Census Bureau k 1. červenci 2025 vybíráme všechna místa, která mají v různých státech stejné jméno i počet obyvatel. Ve skupině 19 483 obcí splňují obě podmínky tři dvojice. Pro každou z nich doplňujeme dvě obce se stejným názvem ve stejných dvou státech a s různými hodnotami podle pravidla výše. Sedmimístný kód zachovává počáteční nuly. Zvlášť uvádíme název a stát. Uměle vytváříme otázky s rozporem nebo chybějícím údajem. Původní tabulky úřadu tím nijak neopravujeme.

Aurora v Minnesotě i v Texasu má odhad **1 643 obyvatel**. Kód `2702872` a název `Aurora city (Texas)` vyžadují odpověď `conflict` s oběma kódy a bez čísla. Při dotazu na Minnesotu je citace Texasu chyba i se správným číslem.

Pro tři konfigurace jsou připravené stejné otázky v češtině a angličtině. V každé tabulce budou čtyři prostá vyhledání, čtyři rozpory a čtyři otázky s chybějícím údajem. B přidá připomenutí s ID otázky. Vše ostatní zůstane stejné. Každá odpověď vznikne ve vlastním kontextu, bez předchozích odpovědí a klíče, s omezením výstupu gramatikou JSON. Každý pokus se zaznamená jednou. Nedokončený pokus se neopakuje a brání vyhlášení hlavního výsledku.

Pro srovnání potřebujeme 432 prvních odpovědí, tedy 216 dvojic A/B. Zveřejníme změnu počtu správných odpovědí i případy, kdy B ztratí bod. Uvedeme chyby formátu, ID a citací, ukončení délkovým limitem i nepodložená čísla. Čitelné číslo pod chybným ID zůstane chybou. Porovnáme výsledky podle jazyka, konfigurace, tabulky a typu otázky včetně změny po vynechání každé tabulky.

B doporučíme k dalšímu nezávislému ověření jen při celkovém zlepšení bez čistého propadu v některé sledované skupině, bez nárůstu neplatných odpovědí a bez nového nepodloženého čísla včetně čitelných odpovědí s chybným ID. Jinak zůstane výchozí A. Pouhé tři vybrané tabulky a opakované překlady nedovolují vyvozovat obecné závěry o modelech ani o bezpečnosti nasazení.
