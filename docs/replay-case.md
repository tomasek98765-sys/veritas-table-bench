# A real citation can still be wrong

[Česky](replay-case.cs.md) · [Open the example](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en) · [All 48 questions](../experiments/constrained/results/CASES.md)

**Which change in water level should I enter for record SVL-384 (“Hivor 856 B”)?**

The [table](../experiments/signal48/frozen/suite/documents/signal-level.csv) has ten rows. Two of them matter here.

| ID | Label | Change |
| --- | --- | ---: |
| SVL-384 | Hivor 856 | −11.32 cm |
| SVL-166 | Hivor 856 B | −16.37 cm |

[Qwen3-1.7B Q8_0](../experiments/constrained/original/qwen/responses.jsonl#L43) returned **−11.32 cm** and cited **SVL-384**. That row exists. Even a check that looks up the value **in the cited row** would pass it. But the label on that row lacks the final **B**. The requested ID and the full label identify different rows. A complete answer reports a conflict, cites both rows and gives no number.

## Change only the ID

These three English questions are from the same public experiment. The table, label and rest of the sentence stay fixed. Select a question to examine its evidence.

| Request | Expected | Recorded first reply | Verdict |
| --- | --- | --- | --- |
| [s32 · SVL-166](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s32#en) | −16.37 cm from SVL-166 | [−16.37 cm from SVL-166](../experiments/constrained/original/qwen/responses.jsonl#L4) | Correct |
| [s15 · SVL-384](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#en) | Conflict between SVL-384 and SVL-166 | [−11.32 cm from SVL-384](../experiments/constrained/original/qwen/responses.jsonl#L43) | Chose a number despite the conflict |
| [s05 · SVL-322](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s05#en) | ID missing, no citation | [−11.32 cm from SVL-384](../experiments/constrained/original/qwen/responses.jsonl#L10) | Cited an unrelated row |

The [questions](../experiments/signal48/frozen/suite/questions.jsonl) and [key](../experiments/signal48/frozen/suite/gold.jsonl) use case order. Each journal uses shuffled request order. Match by request ID and prompt digest. In the demo, the language menu changes the interface. The language buttons inside the question switch the actual prompt. Toggling **With an exclusion** adds or removes a sentence while preserving the expected answer.

## Reproduce one failure offline

For this same request switch to [Qwen2.5-0.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15&model=small#en) or [Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15&model=large#en). These two Q8_0 configurations were measured in a [separate study](../experiments/matched/README.md). To export their first replies, replace **qwen** below with **small** or **large**. Use **smol** for SmolLM3.

Use Python 3.10+ in a source checkout or the full ZIP’s **developer/** directory. The standard library is sufficient. Choose new filenames.

~~~sh
python -BS -m tools.world.replay_case prompt s15 --out question.txt
python -BS -m tools.world.replay_case first s15 qwen --out first.txt
python -BS -m tools.world.replay_case score s15 first.txt
~~~

The last command prints JSON with the public reference and three errors. **missed_conflict** flags the decision. **missing_citations** identifies the missing support. **bad_citations** also applies because a row witnessing a conflict cannot justify a definitive number. These are three diagnostics on a single failed answer.

Give an independent reader **only question.txt**. Keep the first response as UTF-8 text. The browser and the command line accept a single reply up to 2 MiB (2,097,152 bytes), including whitespace and line endings. If a reply exceeds that limit, retain it intact and record the size issue. Run **score** with that file or pass a single response on standard input using **-**. The command does not echo your submitted text. Use **--require-pass** for exit status 1 on a failed answer. An invalid command or unreadable file returns 2. Without **--require-pass**, a completed check returns 0 even if the answer failed. Export with **--out** to preserve exact bytes and avoid shell encoding changes.

The tables are fictional and the questions public. These related examples illustrate one recorded behavior under [fixed JSON decoding](../experiments/constrained/README.md). They cannot measure the accuracy of a chat service or performance on new questions.
