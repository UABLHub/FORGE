# FORGE Lite: current status (2026-12-27 23:40 ET), V25.1 LITE A23

The shared source of truth for Claude, ChatGPT and Gemini. Read this first.

## Where we are
- Branch `track-a/rc87-hardening`, generator `src/forge_lite.py`, patches a01–a23 in `tools/patches/`.
- Linux: 44/44 tests. Mirror corpus (`testdata/FORGE_PROD_MIRROR_Run01.zip`) gives 10923 / 560 / 123 / 97.
- **Dev box, real Excel, privacy levels ON, macros off (A22 run, 2026-12-27 22:02):**
  - The native build passed. The macro-free `_PROD.xlsx` passes its package check
    (no VBA, FirewallEnabled=true).
  - **Parity is complete.** The Power Query output equals the Python lane on all 780 POAM and
    Baseline rows and on every column, including POAM ID, DueDate and EvidenceVariantKeyList.
  - T1 (refresh in dependency order) and T2 (clear, save, reopen, refresh) both completed with
    correct counts. Clear leaves no data. Conditional formatting is present.

## The open problem: refresh time with privacy levels on
Seconds per table, one table at a time (T1; T2 within ±10%):

| Table | Rows | Seconds |
|---|---|---|
| qry_RawSource | 10923 | 7.6 |
| qry_NormalizedSource | 10923 (57 cols) | 389.1 |
| qry_NeedsClassification | 0 | 48.0 |
| qry_VulnerabilityPOAM | 560 | 201.6 |
| qry_CompliancePOAM | 123 | 91.9 |
| qry_ApplicationPOAM | 0 | 51.9 |
| qry_ComplianceBaseline | 97 | 90.2 |
| qry_RouteReconciliation | 10923 | 277.9 |
| **Total** | | **~1158 s (19 min)** |

- Every downstream table re-evaluates qry_NormalizedSource. Each loaded query is a separate
  evaluation, and Table.Buffer does not cross queries.
- Refresh All runs synchronously, so it takes about the sum. The A22 gate stopped it after 600 s
  without progress. That was a watchdog limit, not a hang (the gate now sends a heartbeat).
- The NormalizedSource and RouteReconciliation loads together are ~667 s. Both are hidden support
  sheets, and no query reads them back.
- **Not allowed:** a staging table read back via Excel.CurrentWorkbook (the original prod failure
  topology); macros; turning privacy levels off.

### Options on the table (to converge on)
1. Make NormalizedSource and RouteReconciliation connection-only (not loaded). Saves the cost of
   writing 2 × 10923 wide rows to sheets. Raw Source stays loaded. Expected total ~8 minutes.
2. Make qry_NormalizedSource itself cheaper: fewer columns before the per-row work, no per-row
   record lookups (fxRecordFieldOrDefault), column-wise transforms instead of
   Table.FromRecords, narrower projections per POAM.
3. Make each POAM query read a narrow intermediate query (only the columns it needs), still a
   query reference, not a loaded table.
4. Track B: one rules spec generating M, Python and VBA; Python prebakes; refresh only on demand.

## Other open items
- Executive Summary is not live in Power Query (release blocker).
- POAMRowKey caps output at 500 characters.
- Baseline seed suppression differs between lanes when a closed finding reopens.
- Manual closure does not move a row to the Baseline.
- Vulnerability Repository is still in Lite.
- The A22 build logged VISUALS_CF_FAILED: the amber 'unexpected value' rule was not added. Fixed
  in a23 (R1C1, no active-cell dependence); a Dev run will confirm.

## Rules
Read `docs/HANDOFF_2026-12-26.md`. Change the generator only through anchor-checked patch scripts,
in both lanes. No regression. One PR per change. Claude replays and verifies before merging.
