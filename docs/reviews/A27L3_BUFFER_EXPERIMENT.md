# A27L3: isolated normalization-buffer experiment

Workbook version: **V25.1 LITE A27LB** (the isolated A27L3 experiment; the existing gate requires an alphabetic suffix).

**DRAFT / NEEDS NATIVE A/B.** Apply only to A27L (named signal scanning), not
on top of A27L2's record-materialization experiment. Keep the production branch
frozen. This change is deliberately not a claim of improved native refresh time.

The sole M query changed is `qry_NormalizedSource`. In A27L, its final
`Table.Buffer(Normalized)` eagerly buffers all normalized records, including
long Plugin Output/evidence, before each downstream route filter. A27L3
returns the identical `Normalized` result without that wide table buffer.
There is no replacement all-row buffer. The existing per-row named signal
List.Buffer operations are not evidence-wide table buffers. The `Make` body,
`Table.ToRecords` / `Table.FromRecords` materialization, schema, order, keys,
routes, aliases, evidence values and consumer query formulas are unchanged.
The Python lane has no semantic change.

Do not equate removing a table buffer with removing materialization or with
streaming. The Mashup engine may still materialize records, re-evaluate the
source repeatedly, or make the unbuffered query slower. Native timings decide.
No new query, load, source access, staged table readback or privacy exception
is introduced.

## Scope of buffers

This removes the wide buffer from the targeted **normalization** path only.
Existing narrow projections in Manual State and Baseline key resolution,
ActiveComp/OpenChecks, and route reconciliation are kept. It does not purge
all pre-existing evidence-bearing buffers in the grouped output stages. Those
include fxAssignPOAMIds's Hashed table, the three POAM grouped results,
Baseline's GroupedB, and fxOverlayManualState's Joined. They sit after route
filter/grouping and may be required to prevent repeated hash, resolution, join
or sort evaluation (A25E was 13x slower despite its apparently cheaper M).
Removing these would introduce a second performance variable as well as risk
regression; review individually in another native A/B, rather than assuming a
global narrow-only buffer rule has been achieved. No new evidence-bearing
buffer is introduced here.

## Native A/B

Use the operator runner and fixed cohorts described in
[A27L_NATIVE_AB_PLAN.md](A27L_NATIVE_AB_PLAN.md). Compare A27L versus A27L3
(not A27L2), each at its exact reviewed SHA, on mirror, edge and synthetic
10k multiline CSV input. Record each table's T1/T2 refresh duration, T3 wall
time, separate xlPending grace, counts, advisory details and XLSX size;
capture peak Excel/Mashup process memory if feasible. Repeat in both orders.
Require native macro-free/privacy-on workflow PASS, identical full output
cells and no unintended corpus differences; compare all six table snapshots,
not merely counts, and check save/reopen. If sample memory or timings worsen,
withdraw rather than merge. A static parser or Python comparison cannot prove
lazy evaluation or native equivalence.
