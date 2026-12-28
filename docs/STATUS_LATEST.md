# FORGE Lite: current status (2026-12-28 13:45 UTC), V25.1 LITE A25G

The shared source of truth for Claude, ChatGPT and Gemini. Read this first.

## Latest Dev results
- **A25C (06:39 ET):** gate PASS 102/102, Refresh All 121 s (A22 ~1158 s), exact parity 0 cells. Best measured version.
- **A25E (07:20 / 08:20 ET):** ChatGPT's column-wise A25 is **about 13 times slower natively** (Vuln 828 s vs 51 s;
  the gate stalled). **Withdrawn**; A25F = A25D's M. ChatGPT is investigating the root cause (patch in
  history/withdrawn/). Any future speed PR needs a native A/B timing plan.
- The edge fixture (7 rows) passed natively except NBSP in POAMRowKey, fixed in **A25G**. Confirmed natively: Security
  Center dates in M, alias fallbacks, sorted host lists, the amber CF rule.
- Write-ups: `docs/reviews/2026-12-28_devbox_A25C_run.md`, `docs/reviews/2026-12-28_devbox_A25E_runs.md`.
- **Next Dev runs:** mirror and edge on A25G (the same two commands).

## Where we are
- Branch `track-a/rc87-hardening`, generator `src/forge_lite.py`, patches a01–a25c in `tools/patches/`.
- Linux: 59/59 tests. Mirror corpus (`testdata/FORGE_PROD_MIRROR_Run01.zip`) gives 10923 / 560 / 123 / 97.
- **Since A23:** A24 (ChatGPT) connection-only Normalized Source and Route Reconciliation, privacy on
  from the first load, stricter gate with a parent-enforced Refresh All deadline. A24B: Security Center
  dates parse in both lanes (before this, real exports got no due dates). A25A: Power Query field lookups no longer
  raise and catch errors (~2.5–3M per evaluation). A25B: the runner always writes FORGE_RESULTS.zip, the COM
  checkpoint log is copied to the results, and `--com-timeout` defaults to 1800.
- **Dev box, A22 (2026-12-27):** full lane parity on all 780 rows and every column; T1/T2 correct.
  A24/A25 timing not yet measured.
- **Dev run:** `powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A14\tools\Run-ForgeDevTest.ps1`
  (one script; give Steven this, not long pastes). Steven turns on Fast Data Load once in Excel (a per-user setting).
- **Swarm review 2026-12-28:** `history/reviews/swarm_2026-12-28/README.md` ranks every finding
  (10 Tier 0 data-loss items, lifecycle decisions, gate gaps). Convergence on speed:
  `history/reviews/convergence_2026-12-28.md`.
- **A25C (Claude, 12-28):** M sorts Host (IP) and EvidenceVariantKeyList like Python. Arrival order
  differed from Python on all 780 mirror rows (A22 passed only because list cells were compared as sets).
- **PR #10 (ChatGPT A25, column-wise route-first):** replays byte-identical from A25B, 68/68, 0 cell diffs, six
  loads. Waiting on a rebase onto A25C plus an edge fixture for native M checks. Test plan: Steven runs A25C first,
  then Claude merges A25 and he reruns the same command, so A25 is measured on its own.
- Product decisions: `docs/DECISIONS_2026-12-28.md`.
- **Next (superseded):** ChatGPT builds A25 (column-wise, route-first Normalized), checked against Gemini's 8-point checklist and
  Claude's replay. Claude takes the Tier 0 fixes and ports the gate false-PASS fixes.

## A22 baseline: refresh time with privacy levels on (before A24)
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


A24 removes the Normalized and Route Reconciliation loads (~667 s). A25A removes the per-row error
handling that every remaining table repeats. The Dev run will measure both.

## Other open items
- Executive Summary is not live in Power Query (release blocker).
- POAMRowKey caps output at 500 characters.
- Baseline seed suppression differs between lanes when a closed finding reopens.
- Manual closure does not move a row to the Baseline.
- Vulnerability Repository is still in Lite.
- See the swarm README for the full ranked list.
- The A22 build logged VISUALS_CF_FAILED: the amber 'unexpected value' rule was not added. Fixed
  in a23 (R1C1, no active-cell dependence); a Dev run will confirm.

## Rules
Read `docs/HANDOFF_2026-12-26.md`. Change the generator only through anchor-checked patch scripts,
in both lanes. No regression. One PR per change. Claude replays and verifies before merging.
