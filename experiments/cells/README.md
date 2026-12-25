# Beroun-576 · Does the cited cell match the year and column?

[Česky](README.cs.md) · [Open the offline explorer](../../docs/demo/Beroun.html) · [Design](DESIGN.md) · [Data credit](CREDIT.txt) · [Source cross-check](SOURCE-CHECK.md) · [Follow-up](../placement/README.md)

A correct number can point to the wrong observation. Asked for men in Chrustenice on 1 January 2025, GRU returned **536 people** and cited **B022**, the excluded count of **547 women**. The requested cell was B032. In the explorer, choose **Cell evidence** and **Chrustenice error**. Expand the input and reply to see the unedited first attempt.

The main outcome was narrower. Would a model cite the **excluded** observation when it contained the **same count** as the target? Neither model did so in **44** equal-count opportunities across years or **12** across columns. The three cells containing 153 in Měňany illustrate the distinction in a constructed exercise. Neither model made that particular error.

| On the same 576 prompts | Window | GRU | Text rule |
| --- | ---: | ---: | ---: |
| Correct number and unit on lookups | 288/288 | 288/288 | 96/288 |
| Also cited the required cell | 288/288 | 287/288 | 96/288 |
| Conflicts with both required cells | 237/288 | 275/288 | 96/288 |
| Exact passes | 525/576 | 562/576 | 192/576 |
| Invalid replies repeating a citation | 51 | 12 | 0 |

A test that discards the entire citation field would accept all 576 replies from each model. Checking the value in the cited cell catches the Chrustenice error. Strict grading also requires the right row identities and rejects duplicate IDs on conflicts. The ID-and-label rule abstained 384 times. Its results are reported separately.

## What was held out

We matched 54 municipalities on page 3 of both [ČSÚ tables](CREDIT.txt), checked 108 totals and selected every municipality with equal counts across a year or column in the two-by-two table. Each of the 12 selected municipalities contributes four cells. Each cell has two languages, two decisions and three contexts. The exclusion contexts change the conflicting selector, so differences between their conflict scores cannot isolate the effect of an extra sentence.

We screened this internal study against the nine then-known request sets before running two fixed [local conditional language models](../signal48/MODELS.md). Both were fitted on 500 development requests. Each original message had a fresh context, no tools, one greedy attempt and a 64-token output limit. The models read structured rows. PDF extraction, other model families and the frequency of these errors in the population are outside the study. Exact overlap checks cannot establish independent authorship or rule out prior exposure. There was no external registration or independent human adjudication.

## Verify the evidence

Run from the research source root with Python 3.10+ and a new output directory. In the research ZIP, start in **developer**.

~~~sh
python -BS -m experiments.cells.verify --out runs/beroun
python -BS -m experiments.placement.page --lang en --out runs/Beroun.html
~~~

Compare [results.json](results.json) with **runs/beroun/results.json**. Its SHA-256 is `be2b415c6428a2ac4f3b2e2c351bf71270742045ac003ce86054407c3f53b44b`. The [frozen registration](frozen/registration/registration.json) retains the original nine-task screen. Only this exact receipt and its original inputs can replay that screen. New plans check twelve tasks. All [original responses](original/) predate scoring. For Chrustenice find `q-c6f7f466d53936f11c9f7d2d` in [GRU responses](original/gru/responses.jsonl).

To regenerate replies use the [pinned NumPy environment](../signal48/MODELS.md) and `python -B -m experiments.cells.verify --inference --out runs/beroun-repeat`. Reproduction requires the failures to remain intact.

## Test another reader

Use [Reader.zip](frozen/registration/reader-1/Reader.zip) with [CREDIT.txt](CREDIT.txt) kept beside it. In the research collection these files are **Beroun-576.zip** and **CREDIT-BEROUN.txt**. The complete download contains the answers. Pass only each original prompt to the reader. Record the first output even if malformed. Use [the two-file submission format](../../docs/submissions.md) and describe the actual exposure. Repeat evaluations on this known packet cannot claim `unseen`.

~~~sh
python -BS -m tools.review_run --task beroun-576 --submission runs/my-reader --out runs/my-review --html --evidence
~~~

For a self-contained practice run, substitute **experiments/cells/original/both** for **runs/my-reader**. Expect 192 exact passes and a flag for identical archived bytes. The command can check the record and score the answers. A reviewer must still check model provenance and collection conditions.
