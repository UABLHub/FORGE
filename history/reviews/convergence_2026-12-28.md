# Convergence on refresh speed: Claude, ChatGPT and Gemini (2026-12-28 05:30 UTC)

## Recommendations
| Topic | ChatGPT | Gemini | Claude (with the perf swarm worker) |
|---|---|---|---|
| First step | Make Normalized and Route Reconciliation connection-only (built as A24) | Same | Agreed; replayed and merged A24 (b22632c) |
| Main cost inside Normalized | Table.ToRecords/FromRecords over 57 columns, eager alias searches, buffering before the route filter | Table.FromRecords GC churn, per-row record lookups | Per-row `try Record.Field` raises about 2.5–3M caught errors per evaluation; fixed in A25A |
| Next rewrite | A25: route-first, selective enrichment, column-wise (3.6–6.2 min target) | Column-wise Normalized, POAMRowKey after the filter (under 2 min for 10.9k rows) | Agreed; ChatGPT builds A25 after A25A is timed |
| Sharing one evaluation across loaded queries | Table.Buffer does not cross queries | Not possible in Excel without a sheet read-back (sure) | Agreed; read-back is banned (the original prod failure) |
| Settings | (not covered) | Fast Data Load ON (**per-user**, set by Steven); background refresh off; parallel loading situational; matching privacy levels | Build can't set Fast Data Load; added to the operator setup steps |

## Where they disagree
- **Size of the A25 win.** Gemini expects under 2 minutes; ChatGPT expects 3.6–6.2 minutes. Not
  settled until the Dev box measures it. A25A's timing will show how much of each
  evaluation the error storm accounted for.
- **Order.** ChatGPT wanted to isolate one change per version. A25A is small, leaves output
  unchanged and removes one specific cost, so it goes before the bigger rewrite, which fits that rule.

## Decisions
1. A24 (connection-only, privacy on from first load) stays. Six loaded tables: Raw, Needs
   Classification, Vuln/Comp/App POAM, Baseline.
2. A25A (no-error field lookups) and A25B (runner always zips; COM diagnostics kept) are merged.
   Tonight's Dev run measures A25B.
3. ChatGPT builds A25 (column-wise, route-first) as a PR, using its own orchestrator-worker split with an
   independent verifier. It must pass Gemini's eight-point pre-merge checklist: alias precedence,
   null vs "", Plugin ID typing, culture-sensitive comparisons, Text.Upper on non-ASCII, sort
   tie-breakers, Table.Group order, and 0 POAMRowKey diffs vs A24. It must also pass Claude's replay.
   ChatGPT was out of usage at 05:25 UTC; the assignment is waiting in its chat.
4. The swarm's Tier 0 data-loss fixes (history/reviews/swarm_2026-12-28/README.md) come before
   A25 is merged if they touch the same code; otherwise they proceed in parallel.
5. Steven turns on Fast Data Load once in Excel. The build cannot set it.
