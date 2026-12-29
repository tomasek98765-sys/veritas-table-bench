# Reporting a security issue

If GitHub shows **Report a vulnerability** in this repository's security
section, select it to [submit a private report](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).
If the option is missing, use an existing private channel with a maintainer
or open an issue asking only for a private contact. Keep vulnerability details
and affected files out of public issues and pull requests.

Include the version or commit, operating system, affected command or page,
observed impact and steps to reproduce using a small fictional example.
Remove credentials, personal details and private paths.

## Handling benchmark data

- Use **--summary-only** to avoid writing source text, original identifiers and answers into reports. Check the counts before sharing, especially for small groups. Optional JUnit files still show the sequence of test outcomes. Validation errors can include input paths or excerpts.

- Dashboard HTML reports contain executable JavaScript and embed source rows, questions,
  reference answers and predictions. Filters only change what is visible.
  Share reports only with people allowed to see the entire dataset.
- A text export omits the answer key but still includes source documents.
  Check permission before sending an export to an external model or service.
- Open HTML only from trusted sources. Treat unfamiliar PDFs and prediction
  files as untrusted input. Use an isolated environment without credentials
  or access to sensitive files when you need to inspect them.
- For a [submitted study](docs/submissions.md#recompute-a-contribution), run the
  reviewer from a trusted source tree. Keep only the two incoming data files
  in a separate directory. Inspect the full diff and permissions before accepting
  a change. A passing review checks file integrity and grading. People still
  need to verify publication rights and check raw replies for private material.

## Prompt trials and local models

The [guided test](docs/prompt-trials.md) runs in the browser. A copied prompt includes the selected rows. A test file can contain the table, instructions, names and unedited model output. A failure subset preserves the table and instruction. History contains labels, request fingerprints, dates and aggregates. The guided HTML report is script-free. Its default omits private inputs, but individual outcomes remain visible unless you select **Summary only**. Review all exports before sharing.

Only the explicit `veritas-languages run-local` command connects to the selected local service. It sends HTTP to `127.0.0.1` on the chosen port. Verify who controls this listener and how it stores prompts. Disable cloud routing, remote models, LM Link, plugins and tools. Keep existing access controls in place. If the service requires credentials, use file capture. The client does not accept keys, proxy settings or remote URLs and cannot prevent a trusted local server from forwarding data itself.

Keep the run folder private. On POSIX the language CLI requests owner-only modes for new private tests, run journals and diagnosis files. Browser downloads, copies, shared storage and system access controls follow the rules of the host. Review those separately. It contains original attempts, the model identifier, settings and timestamps. Save the receipt digest separately. A trusted hash can reveal later changes. It cannot certify model authorship. Never retry a pending first attempt as if it were the original. Preserve an interrupted journal for inspection.
