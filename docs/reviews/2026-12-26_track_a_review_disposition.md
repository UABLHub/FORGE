# Disposition of the 2026-12-26 independent Track A review

| Finding | Verified | Action | Status |
|---|---|---|---|
| HIGH-1 Normalized Source evaluated about 8 times per refresh (one per loaded downstream query) | Yes, by design: Table.Buffer does not cross queries | Not fixable without moving to Track B (one load step). Dev gate now times each table (T1/T2) and Refresh All (T3, 900 s budget) | Measured on Dev box, not yet fixed |
| HIGH-2 Formula.Firewall: qry_CompliancePOAM mixed a direct tblManualState read with a qry_NormalizedSource reference | Yes, the only mixed query | a07: reads Manual State through qry_ManualState. New gate `no_query_mixes_sources_and_query_references` covers every query | Fixed (needs Dev proof with FastCombine off) |
| HIGH-3 Dev gate could report a false PASS | Yes | Gate rewritten: expected counts from the Python build; non-blank row counts; macros disabled and FastCombine off by default; T3 errors, still-refreshing tables and total time checked; kills only its own Excel PID; absolute paths; a hang during Quit is not a failure. Verdict logic has 6 tests | Fixed |
| MEDIUM-1 Relative formula in the fallback colour rule taken from the active cell | Yes | a07: activates the sheet and selects the column's first data cell before adding the rule | Fixed (Dev check) |
| MEDIUM-2 VBA Clear never runs in prod, and Clear does not save Manual State first | Yes | Prod Clear is manual (select table data, press Delete = ClearContents; the gate tests that). Saving Manual State before Clear: Track B register model | Open |
| MEDIUM-3 Release blockers are a label, not a gate | Yes | a10 (ChatGPT, PR #2): top-level release_status and blockers; an unknown blocker fails closed; blocked builds cannot certify the baseline | Fixed, verified |
| MEDIUM-4 Cross Reference is a rename, not the split the user asked for | Yes | a09 (ChatGPT, PR #1): raw Cross Reference column plus a separate CAT Source Value; old baselines still load | Fixed, verified |
| LOW: Info SLA 180 is an assumption | Yes | User decided Info has no due date (a08) | Fixed |
| LOW: a06 changes POAMRowKey, so Manual State keyed on old rc87–rc89 keys no longer matches | Yes | a11 (ChatGPT, PR #3): exact key first, then a unique FindingKey + host-set match; ambiguous merged rows are not migrated | Fixed, verified |
| Operator edits on POAM sheets are overwritten on refresh when macros are blocked | Yes, this is architectural | Doctrine: operators edit Manual State (the register), never query output. Track B | Open |

## Verification of ChatGPT PRs #1–#4 (Claude, 2026-12-26 17:47 ET)
- Replaying patch scripts a09–a12 on A8 reproduces ChatGPT's src/forge_lite.py byte for byte.
- pytest: 30/30 pass. Mirror corpus static build: 10923 / 560 / 123 / 97, unchanged.
- M: 47 queries (6 new functions), no syntax errors. No query mixes sources and references; no query
  reads a loaded output table. The same 7 queries reference Normalized, so no new evaluation fan-out.
- Sheet diff against A8: Vulnerability POAM identical. On Compliance POAM and Baseline, only Cross
  Reference changed (102 and 81 cells, now the raw field), plus new CAT Source Value, Scanner Result
  and Scanner Result Validation columns.
- Merged as a fast-forward into track-a/rc87-hardening (now V25.1 LITE A12).

## New findings from ChatGPT's review (history/reviews/chatgpt_2026-12-26.md), all open
| Priority | Finding | Next |
|---|---|---|
| Critical | The native build sets FastCombine = True in the built workbook | Set it off in the build; the Dev gate tests it off |
| Critical | The native build always embeds VBA and saves .xlsm | Need a macro-free .xlsx release path for prod |
| High | Unknown CAT keeps an earlier inferred due date (Python) | Fix + test |
| High | CAT/Severity cross-inference still present in both lanes (against doctrine) | Remove fallbacks + tests |
| High | EvidenceVariantKey differs between lanes (Python SHA1 vs truncated Base64 in M) | One algorithm in both lanes |
| High | Baseline identity and seed suppression differ between lanes | Track B rules spec |
| High | Manual closure changes Status but doesn't move the row to Baseline | Track B state model |
| High | Ingest: Python dedups identical files and its SourceRow starts at 2; M recurses folders, no dedup | Align |
| Medium | Vulnerability Repository still in Lite | Step 7 |
| Medium | Compliance result validation uses substring tests ("NONCOMPLIANT" counts as PASS) | Exact-token match |
| Medium | Different CAT text caps between the two lanes | Align |

## Gemini review (history/reviews/gemini_2026-12-26.md)
Staging-table design rejected: it is the prod failure topology. Register, orphan view and key-drift
warning accepted for Track B. Column names added to ACAS_COLUMNS.md for verification.

## Verification of ChatGPT PRs #5–#8 (Claude, 2026-12-27 21:05 ET)
- a17 EvidenceVariantKey identical in both lanes (no truncated Base64 collisions); a18 no
  Severity/CAT inference; a19 exact result tokens (NONCOMPLIANT is never PASS); a20 source ingest
  parity (recursion, exact-byte dedup, SourceRow from 2 in both lanes).
- Replaying a17→a20 on Track A gives ChatGPT's stated cumulative SHA256 0ee42232…; each PR's
  generator equals its own patch on A16.
- 43/43 tests pass. Mirror 10923/560/123/97. Same-day sheet diff against A16: only
  EvidenceVariantKeyList changed, as ChatGPT predicted. 47 queries, clean syntax, no query mixes
  sources and references.
- Merged by replay (1381831), PRs closed with a note. Version V25.1 LITE A20.
- **Follow-up a21 (Claude):** a20's Power Query dedup turned every file into a Base64 string, about
  1.33x the input held in memory and re-run with each Normalized evaluation. It now compares lengths
  first and bytes only on equal length, with the same result (V25.1 LITE A21).
- **Process slip:** df82a73 was pushed with one test still failing, because a pipeline ignored
  pytest's exit code. 0b9ebaf fixed it a minute later. Rule from here: push only after an explicit
  "no failures" check.

## Still open after A21
- Native Excel proof: the Dev-box run in progress (A21 build, gate with Python parity).
- Baseline identity and seed suppression parity between lanes; manual closure moving to Baseline.
- Vulnerability Repository in Lite. The 500-character output key cap (a17 keeps the full evidence in
  EvidenceVariantKey, but the POAMRowKey cap remains).
- Executive Summary not live in Power Query (release blocker).
