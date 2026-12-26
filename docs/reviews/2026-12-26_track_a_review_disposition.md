# Disposition of the 2026-12-26 independent Track A review

| Finding | Verified | Action | Status |
|---|---|---|---|
| HIGH-1 Normalized Source evaluated about 8 times per refresh (one per loaded downstream query) | Yes, by design: Table.Buffer does not cross queries | Not fixable without moving to Track B (one load step). Dev gate now times each table (T1/T2) and Refresh All (T3, 900 s budget) | Measured on Dev box, not yet fixed |
| HIGH-2 Formula.Firewall: qry_CompliancePOAM mixed a direct tblManualState read with a qry_NormalizedSource reference | Yes, the only mixed query | a07: reads Manual State through qry_ManualState. New gate `no_query_mixes_sources_and_query_references` covers every query | Fixed (needs Dev proof with FastCombine off) |
| HIGH-3 Dev gate could report a false PASS | Yes | Gate rewritten: expected counts from the Python build; non-blank row counts; macros disabled and FastCombine off by default; T3 errors, still-refreshing tables and total time checked; kills only its own Excel PID; absolute paths; a hang during Quit is not a failure. Verdict logic has 6 tests | Fixed |
| MEDIUM-1 Relative formula in the fallback colour rule taken from the active cell | Yes | a07: activates the sheet and selects the column's first data cell before adding the rule | Fixed (Dev check) |
| MEDIUM-2 VBA Clear never runs in prod, and Clear does not save Manual State first | Yes | Prod Clear is manual (select table data, press Delete = ClearContents; the gate tests that). Saving Manual State before Clear: Track B register model | Open |
| MEDIUM-3 Release blockers are a label, not a gate | Yes | Next: lift release_status to the top level and fail the build on unknown blockers | Open |
| MEDIUM-4 Cross Reference is a rename, not the split the user asked for | Yes | Next: Cross Reference = the raw Cross References field; CAT source stays in its own column | Open |
| LOW: Info SLA 180 is an assumption | Yes | Asked the user | Open |
| LOW: a06 changes POAMRowKey, so Manual State keyed on old rc87–rc89 keys no longer matches | Yes | Those keys came from the merged-row bug. Next: fallback match on FindingKey + host for one upgrade run | Open |
| Operator edits on POAM sheets are overwritten on refresh when macros are blocked | Yes, this is architectural | Doctrine: operators edit Manual State (the register), never query output. Track B | Open |
