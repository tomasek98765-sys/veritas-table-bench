# Development, private assessment and future controls

This boundary is set before building the larger collection, generating derivatives or
dispatching separate assessment trials. The 30-task development pilot is already exposed.
Its settings and first attempts are fixed. No pilot prompt or output is used as a worked
answer in the next assessment.

## Decisions fixed in advance

* Both annual editions of the municipal tables belong to one public development source.
  Include every district, related edition and translation on that side. The entire invoice
  simulator belongs there too. Its scripts, measurements and variants remain development work.
* For this collection, a table question family is the pair of operation and selector.
  The list in [split.py](split.py) fixes the development families. Changing names, values,
  order, citation permissions, omission settings, file type or language cannot reclassify
  one of those families as a new independent measurement. No invoice agent measurement
  qualifies as separated from this pilot.
* Set aside four other operation/selector combinations from four separately authored
  fictional source series, six assignments each, for a 24-case paired assessment. Set aside
  three more disjoint combinations from three other fictional sources, four cases each,
  as unused future controls. None use the statistical tables, invoice records, their
  translations or descendants. Keep the source definitions, keys, per-case signatures,
  assignments, recordings and future controls outside the distribution. Do not generate
  variants for these sets before evaluation. Independently transcribe intended answers and
  verify the complete proof sets with the primary engine and SQL/decimal reference.
* Both private groups are made by this project and share Studio's table contract.
  Separation pertains to the collection's declared sources and task families. It does
  not imply independent authorship, external review, absence from pretraining, or that
  general operations are unprecedented in the software's unit tests.
* Reserve all groups before assigning examples. A source must use the same series name
  across revisions, translations and presentations. Descendants must cite a previously
  registered parent and keep its partition, source and family. Rejected duplicates
  remain rejected even if the case ID, display order or order of permissions changes.
  These checks cannot recognize semantic copies with false source declarations. Have a
  reviewer inspect source identity and novel claims before accepting external data.

## Assessment protocol

Use the original pilot's **small** and **large** configurations only, unchanged.
Run a single first attempt for each of the 24 fresh table tasks in that order per arm.
Use identical initial messages in both arms. Freeze their hashes along with the expected
answer sets, weights, Studio version, settings, sequence and private source descriptions
before inference. Save a private commitment to the unused controls at the same time.
Only the assessment cases are eligible for dispatch. Use a fresh process for each
configuration and reset context before each task. No demonstrations, model retries,
feedback, online services or searches. Use the same host class, runtime and settings as
the [development protocol](PROTOCOL.md). Do not use shared CPU timing as a performance metric.

Archive every request and first reply including format failures and truncation. For each
arm report passes / 24 with descriptive Wilson 95% interval, passed, failed, incomplete,
blocked, invalid replies, first issues and separately the number of cases with correct
quantity and unit but invalid citations among all questions requiring a number. For paired
comparisons report both pass, left only, right only, neither and ungraded, plus exact
difference / 24. Record coverage and domain counts in the private audit. Never drop a
failure or replace a missing run. A blocked key invalidates the plan. If a journal is
interrupted, save the partial evidence and report the gap. A collected or exposed case is
retired before any further tuning. Do not spend the future controls in development.

Results remain private until the underlying evidence is available for verification.
The separate captures are outside the 30-case demonstration, outside the count of
development tasks and outside any statistical ranking. Do not pool the two cohorts.
The unused controls still require a future custodian, protocol and independent review.
