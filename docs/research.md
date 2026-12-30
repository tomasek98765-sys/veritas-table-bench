# Veritas Table Bench 1.7.0 · Offline studies

[Česky](research.cs.md) · [Districts-576](../experiments/districts/README.md) · [Signal-48](../experiments/signal48/README.md) · [Paired Qwen2.5 study](../experiments/matched/README.md)

## Places-72

[Replay a conflict](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=smollm3-3b&set=en&case=a12#en) · [Results and raw replies](../experiments/places/RESULTS.md) · [Verify the archive](../experiments/places/README.md) · [Group review](review.md)

The Minnesota and Texas entries for Aurora share the same 2025 population estimate. A citation still has to identify the right state. Three local models answered the same 72 Czech and English questions twice, with the original prompt and with a reminder. Compare the 216 pairs and check for losses and unsupported numbers alongside any gains. The study uses selected U.S. Census Bureau data.

The reminder raised exact passes from **53/216 to 58/216**. Eight pairs improved and three got worse. Qwen3 4B and the Ward table each lost one net pass. Three pairs acquired a newly counted unsupported number. Two already showed a number under the wrong question ID in A. The registered rule keeps A. Neither prompt produced an exact pass on any of the 72 conflict cases in these configurations.

[Replay one gain](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&table=aurora&reader=qwen3-8b&set=cs&case=a09#en) in the Czech questions. Qwen3 8B gave 1,643 people both times. Its [first answer to A](../experiments/places/original/L/journal.jsonl#L82) cited Minnesota and Texas together. Its [first answer to B](../experiments/places/original/L/journal.jsonl#L142) cited only the [requested Minnesota row](../experiments/places/reference.jsonl#L41). A number-only check would accept both replies.

## Anchor-72 II

[Replay the comparison](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#en) · [Evidence and checks](../experiments/anchor/RESULTS.md) · [Try your own prompts](prompt-trials.md)

Compare the original instruction with a reminder about the question ID and citations. Five local configurations used three new fictional tables in Czech and English. The study covers 360 pairs. A selected model, table and language shows 12 pairs.

The [interrupted first series](../experiments/anchor/interrupted/README.md) has its own record. All replies in the second series were collected separately.

## Relay-48

[Open five recorded models](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#en) · [Evidence and independent checks](../experiments/relay/RESULTS.md)

The same four fictional rows produce 12 questions. Reverse the rows, rephrase the prompt or make both changes. Switch between Czech and English while keeping the same case. The five model configurations contributed 480 first replies. The variants share the same source rows, so treat them as repeated observations.

## Open an example

Start with [three questions](demo/FirstSteps.html) without installation. Choose an answer for a tied value, a conflict and a missing name. Without JavaScript, open the explanation after each question. Continue with [your own CSV](lab.md), [return checks](returns.md) or [version support](compatibility.md).

Download [Districts-576.html](demo/Districts-576.html) and open it locally. On GitHub use **Download raw file**. Switch from 2024 to 2025, leave Cheb excluded and inspect the row codes. The requested value and the citation now point to different ages. You can paste a JSON answer to check it in the page.

[Signal-48.html](demo/Signal-48.html) shows how a change of wording affected two locally trained language models. [Agreement.html](demo/Agreement.html) shows the costs of filtering shared mistakes across six studies. [Check your own submissions](agreement.md) or inspect the [684 follow-up replies](omission.md). [Filters.html](demo/Filters.html) lets you compare the same 54-row table with the name first or code first and [try the test on a CSV](filters.md). [Beroun.html](demo/Beroun.html) compares 28 differences between two equally scoring readers and lets you match 153 people to the correct year and column. [Names.html](demo/Names.html) lets you resolve a conflict between two of five municipalities called Olešná, then inspect the replies. All six pages work offline and contain the answers. Use an ordinary browser with JavaScript enabled for the Districts, Filters, Beroun and Names controls. Some mobile document viewers display only a preview. The static start page and guides also work with scripts turned off.

## One download

Download [**Veritas-1.7.0.zip**](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.7.0/Veritas-1.7.0.zip) and extract the entire folder. Open **index.html** for English or **index.cs.html** for Czech. GitHub’s automatic source ZIP includes the examples under **docs/demo/**. The prepared download adds both home pages, interactive reviews and the [original release](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0).

| Goal | Start in the research ZIP |
| --- | --- |
| Practice or test your CSV in 14 languages | **languages/Veritas-Languages.html** · The original study questions and results retain their recorded languages. |
| Check a citation on a real table | **languages/Veritas-Languages.html** → **Test AI** → **Places-72**. Select **Show a conflict with equal values**. |
| Compare five local models | **languages/Veritas-Languages.html** → **Test AI** → **Relay-48**. Select a metric and bar to inspect an answer. Switch the order or wording while keeping the same target. |
| Replay the 99.32 kPa citation error | **languages/Veritas-Languages.html** → **Replay the AI error** · Start with s09 or s10, then compare s32, s15 and s05. All 48 questions are available. See **developer/docs/replay-case.md** for the terminal commands. |
| Try three questions | **explore/FirstSteps.html** |
| [Compare two rules or systems](lab.md) | **Lab.py** · **guides/lab.html** |
| [Verify returns](returns.md) | **share/Veritas-Return.pyz** · **guides/returns.html** |
| [Check a new packet for reuse](overlap.md) | **overlap/Veritas-Overlap.pyz** · **overlap/comparisons.tsv** |
| [Compare two runs on identical pairs](paired-review.md) | **explore/Pairs.html** · **pairs/paired.json** |
| [Test your own CSV](value-probe.md) | **guides/value-probe.html** · **explore/Practice.html** for two programmed rules |
| [Inspect the measured development example](../experiments/values/README.md) | **explore/Values-96.html** · **values/audit.json** · Run `python -BS -m experiments.values.verify --out runs/values-replay` separately from the original nine reports. |
| Inspect the original model replies | **index.html** → **Inspect both replies** |
| [Check two places with the same name](../experiments/names/README.md) | **explore/Names.html** · **evidence/names/** |
| [Check the cited year](../experiments/cells/README.md) or [compare sentence order](../experiments/placement/README.md) | **explore/Beroun.html** · **evidence/beroun/** · **evidence/placement/** |
| [Compare three citation requirements](criteria.md) | **audit/criteria/SUMMARY.md** and **developer/docs/demo/criteria.svg** |
| Examine shared errors | **explore/Agreement.html** · **evidence/agreement/** |
| Check the cost of removing a row | **guides/omission.html** · **evidence/omission/** |
| Explore the four classifier studies | **classifiers.html** |
| Try a CSV | **explore/START.html** → **Build from CSV** |
| Choose a public replication task | **explore/reader-tasks/REQUESTS.txt** and just one of twelve ZIP files |
| Locate individual verdicts | **evidence/districts/** or **evidence/signal48/** → **review.html** |
| [Review questions without seeing the key](key-review.md) | **explore/Review.html** · **guides/key-review.html** |
| Set up a new comparison | **guides/fresh-study.html** |
| Compare word order or remove one municipality | **explore/Filters.html** · **guides/filters.html** |
| Import existing data without sending a request | **guides/batch-responses.html** |
| Install 1.7.0 or review the original release | **share/veritas_table_bench-1.7.0-py3-none-any.whl** for the current CLI. The 0.3.0 wheel is beside it and the original ZIP is in **audit/**. |

Keep [**CREDIT-NAMES.txt**](../experiments/names/CREDIT.txt) alongside **Names-240.zip**. Keep [**CREDIT-BEROUN.txt**](../experiments/cells/CREDIT.txt) alongside **Beroun-576.zip** and **Placement-768.zip**. These share the same 12 municipalities. Keep [**CREDIT-MUNICIPALITIES.txt**](../experiments/filters/CREDIT.txt) alongside **Filters-756.zip** and **Order-1512.zip**. These share the same 55 source rows. Keep **CREDIT.txt** alongside **Districts-576.zip**. The [data credit](../experiments/districts/CREDIT.txt) describes the two Czech Statistical Office editions, the 100 selected cells and the changes. The Territories pilot has its own [credit](../examples/study/territories/README.md). Never give the full collection, source tree, reports or answer keys to a reader.

## Verify a trusted extraction

First compare the archive SHA-256 with a separately retained record. A matching digest does not establish origin by itself. Use a short extraction path, particularly on Windows. The commands below start at the top level and use Python 3.10+ without optional packages. Use new output paths for each run.

~~~sh
cd developer
python -BS -m tools.recheck --collection --report check.json
~~~

The command checks all listed files, then rebuilds 188 evidence files and twelve English and Czech demo files in a temporary directory. It compares all 200 against the download, including the shared-error audit across six overlapping studies. An edited report fails even if the manifest was updated to match it. To supply an independently recorded digest of **SHA256SUMS**, add `--manifest-sha256 HEX`. For a quick file check alone, run `python -IBS verify.py` at the top level. Files outside the manifest stay outside the file check.

From a trusted **source checkout**, use `python -BS -m tools.recheck`. It checks the stored inputs, first replies, verdicts and six standalone demos. The optional `--report check.json` saves a new receipt on success. Use a fresh filename. Identical **reconstruction_sha256** values mean the same 200 files were produced, regardless of ZIP compression. This digest covers the sorted list of file hashes and relative paths. It differs from the digest of the download.

A successful check retains measured errors, including the JUnit failures. The receipt counts 9,636 neural replies across Signal (96), Districts (1,152), row removal (684), Filters (1,512), Order (3,024), Beroun (1,152), Placement (1,536) and Names (480). It records 4,848 additional deterministic rule checks separately. The shared-error analysis reuses earlier responses and adds no new model calls. By default **regenerated_replies** is zero. To also run the two small local models again, use `python -B -m tools.recheck --inference` in the [pinned numerical environment](../experiments/signal48/MODELS.md). A replay verifies existing results. Report independent evaluations separately.

The [Signal-48 replay](replay-case.md) covers two additional studies on the same public questions. Their first replies have separate records and do not enter the 9,636 above. From **developer/** or the repository root, verify both studies without loading any weights.

~~~sh
python -BS -m experiments.constrained.verify
python -BS -m experiments.matched.verify
~~~

Separately, `python -BS -m experiments.size_pair.verify` checks the [93 preserved Qwen3 replies](../experiments/size_pair/README.md). One attempted request has an unknown outcome after an interruption. This pair has no score and does not appear in the replay.

The [retrospective citation check](criteria.md) is a separate audit. Rebuild it with `python -BS -m experiments.criteria --out runs/criteria` and compare the generated **SHA256SUMS** to **audit/criteria/SHA256SUMS**. It shares the original first attempts.

## Build from source

In a clean Git checkout, place the [0.3.0 ZIP and wheel](collection.md#rebuild-from-the-companion-git-checkout) in **../frozen/**. The full download contains both under **audit/** and **share/**. Install pip, setuptools 77.0.3 or later and wheel in the build environment first. The builder works offline, checks the original artifacts and rebuilds all nine reports. This source checkout builds the 1.7.0 package and dashboard. The study version in plans, sessions and study reports still identifies the unchanged 0.3.0 engine.

~~~sh
python -B -m tools.public_release --baseline ../frozen --out runs/release
~~~

The output contains the full ZIP, the small multilingual ZIP, a standalone dashboard, the wheel and **SHA256SUMS**. The builder reopens the ZIP, compares each member with its source and verifies a fresh extraction. **BUILD.txt** records the source revision. **STUDIES.txt** identifies the original artifacts and plans. Different compression libraries can produce different ZIPs. Compare the individual files and the documented environment too.

To regenerate the standalone pages separately and compare against **docs/demo/**, run the following from the source root. The [development guide](../DEVELOPMENT.md) includes the broader test commands.

~~~sh
python -BS -m experiments.districts.page --lang en --out runs/Districts-576.html
python -BS -m experiments.signal48.page --language en --out runs/Signal-48.html
python -BS -m experiments.agreement.verify --out runs/paired
python -BS -m experiments.agreement.page --replay runs/paired --lang en --out runs/Agreement.html
python -BS -m experiments.omission.verify --out runs/omissions
python -BS -m experiments.filters.page --lang en --out runs/Filters.html
python -BS -m experiments.filters.verify --out runs/check-filters
python -BS -m experiments.order.verify --out runs/check-order
python -BS -m experiments.cells.verify --out runs/check-beroun
python -BS -m experiments.placement.verify --out runs/check-placement
python -BS -m experiments.placement.page --lang en --out runs/Beroun.html
python -BS -m experiments.names.verify --out runs/check-names
python -BS -m experiments.names.page --lang cs --out runs/Names.cs.html
python -BS -m unittest tests.test_research tests.test_agreement tests.test_omission tests.test_filtered_tables experiments.filters.test_page
~~~

Optional layout checks require an existing Playwright and Chromium installation. Pass the extracted folder to **python -B -m tools.research_layout --root PATH**. This checks the static menus, guides, shared-error report and paired explorer with the HTML loaded into memory, separate from end-user file handling. It never uses an account or web server.
