# A27L2 — isolated materialization experiment (HOLD for native A/B)

Workbook version: **V25.1 LITE A27LA** (the isolated A27L2 experiment; the existing gate requires an alphabetic suffix).

**Do not bundle this with A27L signal-scan changes or merge it before a measured native pass.** The A25E column-wise rewrite was withdrawn after a roughly 13x slowdown in Excel. Static syntax and a smaller number of M operators cannot establish an engine speedup.

## Prototype and static evidence

- Preserve the complete existing Make function and its ordered 61-field record. Replace only the final ToRecords(Src) / FromRecords(List.Transform(...)) materialization with one Table.AddColumn using Make and one Table.ExpandRecordColumn. Immediately project to the single record column *before* expand so raw headers overlapping normalized names cannot collide and need not be carried through expansion.
- Choose the temporary record column name once, against the canonical source's schema (not row data), from n+1 distinct candidates for n column names; use ordinal-ignore-case membership. No per-row reference to source table or its column list is introduced.
- Keep the existing final buffer for this experiment only. Do not add one ahead of Make or on a wide/evidence-bearing intermediate. Removing the inherited final buffer would confound the materialization measurement; test that separately if desired. Buffer only the column-name list for name selection.
- Preserve the existing empty-source zero-column output by checking the already-buffered result. A native empty-source check still matters: an empty expanded table or engine error may differ from what static M parsing predicts.
- Schema drift fails closed when the generated Make field names/order or the original materialization/buffer anchors change. No new workbook query/source access, no new loaded tables, no Python normalization changes.
- Stacked on the A27L signal-scan candidate as a separate anchor-checked patch. No Python rule changes. The variant has its own version and is not a release artifact.

## Native A/B design

Perform two independent comparisons. First compare A27J versus A27L (signal-scan optimization), then compare the reviewed A27L commit **A** versus the same reviewed A27L commit plus only this experiment **B**. Do not compare B directly with A27J to attribute speed, and never combine a materialization change with a final-buffer relocation in this trial. Neither trial may change formula behavior, data, privacy, load topology, or macro state.

For A/B use the exact same unmodified files in isolated folders: 10,923-row synthetic mirror, A25 edge, and FORGE_A27J_MULTILINE_Run01.zip (10,000 rows, 20–60 evidence lines). Use the existing Run-ForgeDevTest.ps1 with separate clean checkouts at immutable reviewed commits; follow A27J_NATIVE_AB_PLAN.md for branch alias, -SkipPull, identical venv and reports directory outside the checkouts. Keep Excel build, machine conditions, privacy levels ON, macros OFF, Fast Data Load setting and timeouts identical.

1. Alternate A/B/B/A. Record per-table native build refresh timings, T1/T2 synchronous QueryTable refresh times and T3 Refresh All wall time separately from the pending-calculation wait. Retain all six loaded-query outputs and gate logs; record Raw Source time separately (its code is identical A and B).
2. Verify native outputs match exactly on every row and column across A and B on all three datasets, except independently documented volatile wall-clock values. Compare not merely gate verdicts or row counts: even advisory lane differences that were identical in A and B must be reported; a new difference is a failed experiment.
3. On disposable workbook copies only (outside timed runs), inspect Table.Schema(qry\_NormalizedSource) in the Power Query Editor using a temporary **connection-only** diagnostic query. Compare names, positions and types across 61 fields; compare a normalized sample with multi-line Plugin Output, CVE references, non-ASCII text, dates and nulls. Do not save the diagnostic into a deliverable; no seventh worksheet table/load.
4. Retarget the same disposable A and B copies to an empty temporary folder via pInputFolder; inspect the normalized query preview and dependent table behavior with privacy ON. Expect old zero-column, zero-row normalized result when Raw Source has no rows (if import creates diagnostic placeholder rows, both must handle them identically). Do not override the build's zero-source-rows blocker to obtain a release PASS. Include a small synthetic header-collision sample and check that required normalized columns are retained, no raw output column collides, and no repair/query errors occur.
5. Record peak Excel process memory, UI freezes/errors, and timeouts as failures. **HOLD** B on any new error, unexpected output/schema difference, material runtime increase, appreciable memory growth, or noisy/inconclusive timing. No claim of speedup unless repeated same-box timings are consistently better by more than run-to-run noise. If B is slower, drop it and retain A. Test final buffer removal as another isolated variant only, never as a rescue within this measured experiment.

Native M evaluation is the only proof of actual expansion/record laziness costs, actual column types, empty-table expansion, and performance. The 68-query Microsoft parser and static tests establish syntax and formula contracts, not execution.
