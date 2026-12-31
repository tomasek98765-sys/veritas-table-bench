# Choose, check and upgrade Veritas

[Česky](compatibility.cs.md) · [Run a comparison](lab.md) · [Verify returns](returns.md)

Veritas 1.7.0 introduced [group review](review.md) and supports up to 200 rows. Files above the previous limits require the newer app.

Veritas 1.8.0 adds a separate complete-evidence check. Open **Which rows prove the answer?** in the multilingual app or run `python -m veritas.evidence demo --out example`. This format and the classic one-row test use different rules. Keep their results separate.

Veritas 1.9.0 adds [side-by-side replies](evidence.md) and a question check. Earlier workspaces keep their original scoring rules. Review files stay separate from the reader export.

## Choose a file

| What you want to do | Start here | Requirements |
| --- | --- | --- |
| Practice or use a CSV in 14 languages | Extract **Veritas-Languages-1.9.0.zip** and open **Veritas-Languages.html** | A modern browser with JavaScript |
| Browse the studies in English or Czech | Extract **Veritas-1.9.0.zip** and open **index.html** | A modern browser |
| Compare two readers and review evidence | **Lab.py** at the top of the full ZIP | Python 3.10+ |
| Carry a single dashboard | **Veritas-1.9.0.html** | A browser with JavaScript |
| Install the command line tools | **veritas_table_bench-1.9.0-py3-none-any.whl** | Python 3.10+ and pip |
| Work on the code | **developer/** or the v1.9.0 source checkout | Python 3.10+ and the relevant test dependencies |

The small ZIP contains one offline HTML file. The same file appears at **languages/Veritas-Languages.html** in the full ZIP. It uses the first supported language in your browser settings, with English as the fallback. Change the language in the top menu. Where local storage is available, a manual language selection saves a language code. If you choose **Save score**, the browser also keeps a series name, a timestamp, a request fingerprint and scores. Other people with the same browser profile can see them. **Clear history** removes these entries and keeps the language preference. Save your workspace before leaving the page. A saved workspace contains the table and your responses. Share only the requests with readers, after checking every table row for sensitive data.

The full ZIP includes the multilingual app, the original Czech and English guides, the complete toolkit, all twelve replication packets, the originals and the answer keys. The classic HTML dashboard includes the five original packets. The wheel provides `veritas-table-bench`, `veritas-review`, `veritas-overlap` and `veritas-languages`. The **Lab.py** launcher and the collection guides travel with the ZIP. GitHub’s **Source code (zip)** is the source checkout. To practice there use `python -BS -m tools.lab practice --out runs/trial`.

The home page, instructions and three questions have a script-free path. Use a browser with JavaScript and Web Crypto for the CSV builder and result recovery. If a mail viewer or mobile preview shows source text or an empty panel, save and extract the whole ZIP and open the HTML in a browser allowed to display local files. For long paths on Windows, extract to a short directory. Follow your organization’s security rules.

## Verify the download before running it

Compare the SHA-256 of the entire ZIP with the value for that filename in a trusted release record. Use `Get-FileHash Veritas-1.9.0.zip -Algorithm SHA256` in PowerShell, `shasum -a 256 Veritas-1.9.0.zip` on macOS or `sha256sum Veritas-1.9.0.zip` on Linux. A checksum delivered with a modified file can also be modified. Preserve a trusted copy of the expected value separately.

After this check, extract the full ZIP into an empty folder. Run the first command there. For the second, replace `INTERNAL` with the recorded SHA-256 of **SHA256SUMS inside the ZIP** from an independent release record. It differs from the ZIP hash and the external list of four downloads.

~~~sh
python -IBS verify.py --strict --json
python -IBS verify.py --strict --manifest-sha256 INTERNAL
~~~

Redirected text from Lab, the return checker and the collection verifier uses UTF-8. The JSON result reports success, the file count, the internal manifest digest and whether an expected digest was supplied. Exit 0 means the checks passed. Exit 1 means verification failed. Exit 2 means invalid command syntax. Stop if files have changed. Preserve any work and obtain a fresh trusted extraction.

**Strict mode** also rejects extra entries, including directories created by practice runs, Python caches or the operating system. Keep a clean copy separate. The default check verifies every listed file and ignores additions. It says nothing about the safety of extra files. Use a clean, trusted copy for running code.

## Rebuild the research reports

From the full ZIP run the following in a fresh terminal. No model or provider is called. The second command compares 200 regenerated files with the shipped research evidence. The first command checks the whole collection, including material outside those 200 files.

~~~sh
python -IBS verify.py
cd developer
python -BS -m tools.recheck --collection
~~~

To regenerate the separate four-row exercise, use `python -BS -m experiments.values.verify --out runs/values` inside **developer/**. The optional inference mode requires the documented NumPy version. These checks reproduce recorded inputs and results. Public cases can be reused for regression tests. Reserve new tables and questions for any independent measurement.

## Retain earlier work

- Veritas 1.7 reads guided tests from 1.4, 1.5 and 1.6. Standard tests with one or two readers still save as v1. Stability tests and larger comparisons use v2. The separate multilingual workspace continues to support two answer files.
- Prompt trials and failure subsets require 1.6 and use `veritas-prompt-trial-v1`. Save the original file and the combined trial digest. Keep the blank test and run directory together for `verify-local`. See **languages/README.md** for instructions.
- Back up original inputs, first replies, plans, assignment digests and result digests. Keep versions in separate folders. Finish an in-progress collection with the runtime used to start it.
- Dashboard JSON and the registered study format serve different purposes. A dashboard uses the distribution version. The registered study engine remains **0.3.0**. Changing its scoring rules would require a separate evaluation.
- The dashboard accepts supported report versions from 0.2.0 through 1.9.0, including the listed 0.3.0 development and release candidates. Use **Verify and open** or `python -m veritas restore saved.json --out runs/restored` in the source checkout. Preserve the matching original suite for authored cases and PDF data. Use `--suite` for that directory and the original source format. Scores are recalculated from predictions. Unrecognized versions or mismatched questions require the original environment.
- Verify a completed 0.9.0 Lab comparison with the saved project and result digests. Leave out `--return-sha256` on earlier records. For new planned runs, [record both operators’ digests](returns.md) before transfer.
- To extend the project with another language, preserve the original prompts and paired IDs. Create a separate task, review each translation independently, check overlap and record the language conditions before measuring. Do not mix the resulting counts with CS/EN pairs.

## Test historical downloads

From **developer/** or a trusted source checkout, point the commands below to a local copy of the **downloads** branch. The first command needs just **v1.7.0/** and its five files. The second checks every stable download from **v0.3.0/** through **v1.7.0/**. No files are fetched or executed from those folders.

~~~sh
python -BS -m tools.check_history ../downloads --version 1.7.0
python -BS -m tools.check_history ../downloads
~~~

Each version contains the same seven dashboard panels with 18 runs and 3,468 predictions. The check rebuilds the underlying suites and compares every prediction, verdict and summary. Running it on multiple versions measures compatibility with the same data. The version count adds no new experiments.
