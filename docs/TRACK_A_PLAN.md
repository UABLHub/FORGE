# Track A: harden rc87

Goal: a FORGE Lite build that is rc87 plus only the fixes below, released only when every gate in the doctrine passes. Base file: `reference/lite_v25/forge_lite_v25_rc87.py` (sha `7ea2cd4f…`, verified against the RC87 workbook).

Decisions in force (2026-12-26): SLA 21/21/45/180 for vulnerabilities, CAT I 30 / II 90 / III 180 for compliance; macros blocked in prod, VBA is Dev-only.

## rc87 query graph today

| Query | Reads | Problem |
| --- | --- | --- |
| qry_RawSource | Folder.Files | none |
| qry_NormalizedSource | qry_RawSource | full-row text on every row (`allText`), slow on wide exports |
| qry_NeedsClassification, qry_VulnerabilityPOAM, qry_CompliancePOAM, qry_ApplicationPOAM, qry_ComplianceBaseline, qry_RouteReconciliation, qry_ExecutiveSummarySource | `tblNormalizedSource` worksheet table | **root cause**: reads another query's output back from the sheet; breaks after Normalized is refreshed |
| qry_VulnerabilityPOAM | qry_VulnerabilityRepository | Lite doctrine has no vulnerability history |
| qry_CompliancePOAM, qry_ApplicationPOAM | tblManualState | fixed input table: allowed |
| qry_ComplianceBaseline | qry_BaselineSeed (tblBaselineSeed) | fixed input table: allowed |

## Changes, in order (one commit each, gates run after each)

1. **Topology.** Every downstream query reads `qry_NormalizedSource` (RC8 pattern), never `tblNormalizedSource`. To keep the refresh cost bounded: drop unused columns right after import, remove the per-row full-field scan, and end Normalized Source with one `Table.Buffer`. Measure per-query refresh time on the corpus.
2. **Clear.** `DataBodyRange.ClearContents` instead of `DataBodyRange.Delete` on query-bound tables (RC8 behavior). Clear keeps seed and operator input.
3. **Info severity** routes to the Compliance Baseline as Passed (rc91 fix, ported).
4. **Cross Reference.** `CAT Source Value` renamed `Cross Reference` (rc92 fix, ported).
5. **Plugin Output grouping.** POAM row key for compliance uses the per-host result text, never `Description`. Which raw column carries it depends on your compliance export headers (open item).
6. **Colors.** Severity and CAT colors as conditional-formatting rules on the operator sheets, so they survive refresh with macros blocked.
7. **Lite scope.** Remove Vulnerability Repository from the Lite profile (kept in Full).
8. **Gates.** Remove `compliance_poam_direct_normalized_table`; add: no query reads a table that another query loads; operator-workflow check list; per-query timing budget; known gaps fail the build.

## Test data

- Corpus A: ChatGPT's 10,923-row "prod mirror" pack, regenerated from its own code in the history, labeled synthetic. Lets us compare against the recorded rc86–rc89 numbers (560 vulnerability, 123 compliance, 97 baseline).
- Corpus B: prod-shaped files built from your real export headers, including the wide SCA export, admin header lines, Info severity, blank Cross References and same-plugin different-output cases.

## What only the Dev Windows box can prove

Real refresh, the operator workflow (Clear → save → reopen → refresh), timings and parity with the Python lane. Those gates run there, by Claude Code on that machine or by you with one script that writes a single report.
