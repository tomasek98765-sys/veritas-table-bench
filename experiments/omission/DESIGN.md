# What happens if the cited row disappears?

## Hypothesis and limitations

Two readers can agree on a real cell for the wrong district. Can an evaluator
flag some of these agreements **without seeing the key**, at a reasonable cost
in false alarms? Ask both readers the original question twice more with one
row removed each time. This is a consistency check under the Veritas lookup
contract. It must never silently replace the submitted answer.

This is a new, prospective intervention on previously studied public questions.
We already know the results from [the paired archive](../agreement/DESIGN.md).
The earlier errors motivated the design. This is neither a fresh holdout nor a
test of general assistants. We have not run either intervention at this point.
All results, including null results, false alarms and unusable attempts, count.

## Fixed sample and inputs

Use all numeric agreements accepted by `numeric_row` in the pinned first pass
at `f2e2459c0ccfe8b1ae4755d4a404ef2d442123cc` for the two small neural language
models. Read only the original reader ZIPs and first submissions when deriving
the new requests. Keep the two studies separate throughout.

- **Districts-576** is primary. 157 agreements include 139 successes and 18
  shared failures. The 50 rows for each year use real [ČSÚ ages](../districts/CREDIT.txt).
  Omitting a district creates a test extract and leaves the other 49 values
  untouched. Carry the original credit plus this transformation with the ZIP.
- **Signal-48** checks transfer to a different, synthetic task. 14 agreements
  include 10 successes and 4 failures. Each intervention retains 9 of 10 rows.

The initial screen hashes are in [screens.json](../agreement/screens.json).
Each table must have at least two rows. In each question keep the original
document tag, question, language, instructions and all surviving rows in
the original order. Recompute the public request ID and digest. Generate both variants.

1. **Cited row removed.** Remove exactly the common cited row. If the original
   number was correct, the active code and name now have no row. Both readers
   must return the valid decision `unknown` with no citations.
2. **Next row removed.** Remove the next row after the common citation, wrapping
   to the first row at the end. If the original number was correct, that row
   cannot be required. Both readers must return the same decimal, unit and
   single row ID as before. If the original was wrong this deletion can remove
   a relevant row. Do not assume it is always irrelevant.

These are implications of a correct original answer under a unique ID and
unique label contract. They are **not** answer keys for changed prompts.
For example a correct answer to the changed table can expose a prior mistake.

## Controls before measuring

Freeze the complete mapping, assignment digests, code and plan before either
model sees a probe. Independently validate the projections and verify no
question, value or order changed beyond the specified row and ID. Reject a
missing or duplicated probe. Sort by the new public request ID, keeping the
map and references outside the operators. Use the same assignment packet for
both readers and no source submission, answer key or generation history.

Run [the original Window and GRU fits](../signal48/MODELS.md) unchanged.
Set exposure to `public` for these follow-up probes. One thread, same source,
same weights, greedy decoding, 64-token cap, NumPy 2.3.5, fresh state per
request. Collect one complete first run in each clean directory. Preserve
failures. Stop if collection is interrupted or uncertain. No retries, extra
sampling, feedback, training, network or commercial service. Commit both logs
and receipts before measuring. The expected cost is **684 new generations**
for 171 agreements in two studies. Later replays only check reproducibility.

## Registered outcomes

First freeze both readers' feedback **without** a key. Each deviation from
the predictions above, including abstentions and unusable responses, flags
the original for review. The primary check flags a pair when either reader
fails either condition. Score against exact correctness of the **original**
pair. Primary outcome on Districts is shared errors flagged out of all 18,
always accompanied by the number of the 139 correct agreements also flagged.
Report the residual wrong and retained counts. A zero denominator has no rate.

For both studies show the same counts for each removal alone, each reader
alone, the existing one-ID rule (no new generations), and the combined review
queue with that rule. Split the main check by original language. Count each
agreement once per check. Show errors that survive and false alarms using
the first request ID of each kind. Calculate added errors found, additional
correct cases withheld and probe cost versus the one-ID rule. Do not pick a
winner after seeing results. Provide the raw counts even if a rule is useless.

Finally reconstruct the **true** target after each removal directly from
the trusted original ID and name. Separately report each reader's exact
accuracy on those probes, including invalid attempts. Check individual
flags, original verdicts and changed-table results by a second calculation.
Shared training, selected cases, repeated tables and translations limit the
inference. The experiment estimates neither general risk nor independent
samples. The replay uses local computation and needs no API.
