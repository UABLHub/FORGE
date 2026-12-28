# Dev box run, V25.1 LITE A25C, 2026-12-28 06:39 ET

Runner: `tools/Run-ForgeDevTest.ps1 -StopOrphanExcel -GateTotalBudget 2400`. Excel 16.0, macros
disabled, privacy on (FastCombine False as built, under test and after reopen). Tests 59/59 on Windows.

## Result: gate PASS, 102/102 checks
| Table | T1 s | T2 s | A22 T1 s |
|---|---|---|---|
| Raw Source | 7.7 | 6.8 | 7.6 |
| Needs Classification | 10.7 | 8.6 | 48.0 |
| Vulnerability POAM | 52.4 | 50.4 | 201.6 |
| Compliance POAM | 21.2 | 20.8 | 91.9 |
| Application POAM | 15.1 | 13.9 | 51.9 |
| Compliance Baseline | 22.2 | 22.6 | 90.2 |
| Normalized Source | (connection-only) | | 389.1 |
| Route Reconciliation | (connection-only) | | 277.9 |
| **Total** | **129.3** | **123.1** | **1158.2** |

**T3 Refresh All: 121.3 s** (A22: stopped by the watchdog at about 1158 s). Down about 89%, before A25.
NeedsClassification (0 rows), which approximates one evaluation of the normalization chain, fell from 48 s to 10.7 s:
A25A's no-error lookups cut the per-evaluation cost by about 4.5×, on top of A24's removal of the two
diagnostic loads.

## Parity
- The gate (list cells compared as sorted sets): 0 only-Python / 0 only-Power-Query rows in T1, T2 and T3.
- Claude's exact, order-sensitive comparison of `workflow_raw.json` against the Python reference:
  **0 differing cells in all 12 phase/table pairs**. Header order, row order (POAM IDs) and host-list
  order are identical. This confirms A25C (sorted list joins) in native Excel.
- Not exercised by this corpus: Security Center date strings (the mirror uses ISO), so A24B's M
  parser is still unconfirmed natively. Needs the edge fixture.

## Defect found: the amber "unexpected value" CF rule has failed on every build
`cf_fallback_failures` (new in A25B) recorded the COM error on all 15 columns:
`-2147352567 / inner -2147352561 = 0x8002000F DISP_E_PARAMNOTOPTIONAL`.
`FormatConditions.Add(Type=2, Formula1=...)` omits Operator, while the working value rules pass `Operator=3`.
Fixed in **a25d** (Operator passed; positional and old forms kept as fallbacks). The gate now
fails a column with no amber rule; re-scored against this run, exactly those 13 checks fail and all 102 others pass.

## Release status
NOT_RELEASABLE: executive_summary_live_pq, executive_summary_route_exceptions_kpi.
