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

- HTML reports contain executable JavaScript and embed source rows, questions,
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
