# Independent review: Track A (rc87 → src/forge_lite.py, patches a01–a05)

Reviewed 2026-12-26. Base: `reference/lite_v25/forge_lite_v25_rc87.py` (sha 7ea2cd4f…). Reviewed new file: sha b8cbc8a2… (a01–a05). During the review `src/forge_lite.py` changed again (a06_tenable_columns_row_key, sha 745898ca…) and `tests/test_rules.py` grew from 128 to 217 lines. Findings below are about a01–a05 unless marked a06.

## Verified facts

- Tests: `pytest -q tests/test_rules.py` gave 10 passed on the 128-line file and 14 passed on the 217-line file. Both cover the Python lane only.
- Static build on Run01_PROD_MIRROR, rc87 and src: 10923 source rows / 560 vulnerability / 123 compliance / 97 baseline in both, and again after a06.
- Static cell-by-cell diff, rc87 vs a05: DueDate changed in 420 Vulnerability POAM cells. SLAStatus changed in 14 cells (Near Due → Due Soon; Due Soon 14→28, Near Due 70→56). The header "CAT Source Value" became "Cross Reference" on Compliance POAM, Compliance Baseline and Baseline Seed. The version label changed on the Executive Summary title and in Lite Config. Nothing else changed. In the a06 build LastModified also differs, because it is the build timestamp.
- Final M query graph (41 queries): no query reads a table that another query loads. All 7 downstream loaded queries reference `qry_NormalizedSource`. `Excel.CurrentWorkbook` remains only in qry_Parameters, qry_ManualState, qry_BaselineSeed, qry_VulnerabilityRepository and **qry_CompliancePOAM (tblManualState)**.
- Lanes agree on Info → Passed, the SLA days, Unknown severity → no due date, and Due Soon ≤5.

## Findings by severity

### HIGH-1: the topology change brings back the RC78 re-evaluation pattern, and its cost is unmeasured
- In Excel each loaded query is its own evaluation. `Table.Buffer` only lives inside one evaluation and is not shared between queries. The persistent cache saves the CSV reads, not the per-row `Make` transform.
- Loaded queries that evaluate Normalized Source: Normalized itself, NeedsClassification, Vulnerability, Compliance, Application, Baseline and RouteReconciliation. RouteReconciliation also references the four POAM queries; if the firewall partitions them, they evaluate again inside it.
- Honest estimate: about 7–8× the cost of one Normalized evaluation per full refresh, up to about 11×. rc87 paid it about once. The prebake (ListObjects.Add per query) pays it serially.
- History: RC78 hit "NormalizedSource >300 s, downstream re-evaluating qry_NormalizedSource through qry_SourcePivot" with this exact pattern, and rc86 stalled once at 300 s.
- The mitigations are weak. The 3000-character cap on `allText` only feeds `dbFlag`/`dbEngine`. The per-row tier scans in `fxExtractCAT`/`fxDetectProvenance` are untouched. The plan's "drop unused columns right after import" was not done.
- Whether this hangs can only be settled by Dev-box timing.

### HIGH-2: new Formula.Firewall / privacy-level risk, masked on Dev by FastCombine
- rc87's downstream data all came from Excel.CurrentWorkbook. Four queries now combine Folder.Files data (through qry_NormalizedSource) with CurrentWorkbook data:
  - qry_CompliancePOAM: a direct `Excel.CurrentWorkbook(){[Name="tblManualState"]}` step in the same query that references qry_NormalizedSource.
  - qry_ApplicationPOAM, through qry_ManualState.
  - qry_ComplianceBaseline, through qry_BaselineSeed.
  - qry_VulnerabilityPOAM, through qry_VulnerabilityRepository.
- Microsoft's rule: "A partition might either access compatible data sources, or reference other partitions, but not both". The errors are "…references other queries or steps, so it may not directly access a data source" and "…privacy levels which cannot be used together".
- The generator sets `wb.Queries.FastCombine = True` (line 1236), which turns the firewall off on Dev. History says that did not carry to prod: "FastCombine fallback only held during prebake (rc84)", and at RC10 in prod "the Ignore Privacy bypass did not help".
- The combination only runs once tblManualState has rows (the `HasManual` fast path) or a seed exists. So a build can work on the first run and fail after the operator enters Manual State, or on run 2. That matches the history's "worked once" pattern.
- The surviving rc87 gate `compliance_poam_no_manual_query_dependency` now *enforces* the direct CurrentWorkbook read inside the query that references Normalized.
- Fix: read ManualState through qry_ManualState (as ApplicationPOAM does). Then run the Dev gate with FastCombine off and privacy levels set the way prod has them.

### HIGH-3: the Dev workflow gate can give a false PASS and does not mirror prod (`tools/dev_workflow_gate.py`)
1. The T0 "prebake counts" are the PQ load done during prebake, not the Python lane. If the prebake already had 0 Compliance rows, every "rows equal prebake" check passes, and the "Compliance non-empty" check is skipped because it requires T0 > 0. The docstring says this check shows "the Python lane and Power Query agree", which is false. Fix: compare against the GATE_RESULT metrics (560/123/97…).
2. T2 runs ClearContents and then counts `ListRows.Count`. Cleared tables keep their N blank rows. If a refresh "succeeds" without loading anything (the prod symptom), the row count still equals the prebake count, so both checks pass. Fix: count non-blank POAM ID / key cells.
3. T3: exceptions from `QueryTable.Refreshing` are swallowed, so the wait can exit at once and read stale T2 counts. Errors from RefreshAll itself are never captured.
4. Macros run. The gate never sets `excel.AutomationSecurity = 3`, and the automation default enables macros. Workbook_Open (FixCompanionPaths rewrites query formulas) and Workbook_SheetChange fire. The T2 ClearContents makes Workbook_SheetChange run per-cell paint and `FORGE_StackNoteWithDate` over thousands of cells. Prod has macros blocked, so this is a different code path.
5. Privacy levels and FastCombine are not controlled or recorded, so HIGH-2 cannot be detected.
6. T2 uses its own Python ClearContents and never runs `FORGE_V25_ClearCurrentRun`, so the a02 VBA change is never exercised.
- Other gate problems:
  - A relative `--workbook` path reaches Excel unresolved. Excel resolves it against its own current directory, so Open fails. Fix: `.resolve()`.
  - The watchdog kills *every* EXCEL.EXE started after the gate began, including one the user opens meanwhile, which could lose unsaved work. The docstring says it kills only processes the script started. Fix: get the child's PID from `excel.Hwnd`.
  - A hang in `Quit()` after DONE becomes a false FAIL ("STALLED at DONE").
  - The CF check only tests count > 0.
- The original workbook is never opened or written. Only `<stem>_WORKFLOW_TEST` and side files next to it are.

### MEDIUM-1: the conditional-formatting fallback rule uses relative references through COM
- `FormatConditions.Add(Type=2, Formula1='=AND(X2<>"",NOT(OR(X2="…",…)))')` is added without selecting X2 first. When CF is set from VBA/COM, relative references are taken relative to the *active cell*, not the range's top-left (MS KB 895562, "The conditional formatting may be set incorrectly when you use VBA in Excel").
- With the active cell at A1, the rule tests another column, one row down. Blank cells, such as Justification, would get the pale-yellow fallback, and real off-list values may not.
- The Type=1 value rules (`Operator=3`, `'="High"'`) are fine, case-insensitive and correctly shaped for pywin32. Interior/Font sit on the returned FormatCondition, and `ws.Rows.Count` works.
- Fix: `ws.Activate(); ws.Cells(2,col).Select()` before Add, or convert the formula.
- The CF range (rows 2 to 1,048,576 × 5 columns × 4 sheets, up to 9 rules) is fine for size and speed.
- Nothing later in the COM flow deletes it: Cells.Clear runs before the loads and visuals run after; the VBA has no FormatConditions calls. VBA PaintValue and the SheetChange event still add static fills on Dev.
- A CF failure is non-fatal (it is only logged), and `colors_are_conditional_formatting` is a source-string check.

### MEDIUM-2: the Clear fix does not reach prod; Clear still loses operator input
- `lo.SourceType = 3` is the right constant: xlSrcQuery = 3 and xlSrcExternal = 0 per Microsoft's XlListObjectSourceType table.
- Tables made by `ListObjects.Add(0, "OLEDB;Provider=Microsoft.Mashup.OleDb.1…")` are QueryTable-backed and are expected to report 3. Microsoft's docs do not state this explicitly, so the gate should record `lo.SourceType` per table.
- If the property errors under `On Error Resume Next`, VBA continues into the Then branch (ClearContents), which is the safe direction.
- But macros are blocked in prod, so this VBA never runs there, and the prod Clear procedure is undefined.
- `FORGE_V25_ClearCurrentRun` does not save Manual State first, which conflicts with the user rule of 07-18 (Clear must keep operator input).

### MEDIUM-3: release blockers are a label, not a gate
- `release_status` sits inside `metrics.clean_build_integrity`. The top-level result has no release field.
- A native success still writes `state_commit: PASS_AFTER_NATIVE_CERTIFICATION` and commits the baseline.
- Detection is by keyword (`TEMPORARY`/`disabled`), so a future gap worded differently slips through.
- With the Executive Summary static, the status is permanently NOT_RELEASABLE.
- The plan said "known gaps fail the build". The new integrity checks (clear, CF, cross reference, SLA) are source-substring checks: the self-certifying pattern the history criticizes.

### MEDIUM-4: "Cross Reference" is a rename, not a split
- Both lanes fill it with the value of *whichever* field yielded the CAT: a CAT Level value such as "II", the STIG Severity column after a06, Plugin Output, or 200 characters of the whole row for FullRowFallback. It is blank when no CAT was found, even when Cross References has content.
- Old companion baselines carry a "CAT Source Value" column. `load_baseline_seed_rows` keys rows by BASELINE_HEADERS, so the old value is silently dropped. `merge_baseline_rows` never refills CAT fields once CAT is known, so carried-forward rows keep a blank Cross Reference for good. Nothing crashes.
- The VBA `FORGE_LitePromoteBaselineSeed` copies neither CAT Source Field nor Cross Reference.

### LOW
- `allText` truncated to 3000 characters in M only. Python scans the full row with 23 DB markers; M uses 6 markers plus the cap, a new parity gap. It affects only DatabaseOverlay, TechnicalDomain and Database Technology; routing is unaffected in the v25 lane.
- SLA: Info = 180 is not part of the user's decision, which gave four numbers (21/21/45/180). Unknown severity → no date in both lanes, and no downstream code assumes a date (checked `due_date`, `sla_status` and the M functions).
- Info routing: an Info row whose raw Result is not PASS-like becomes a CONFLICT and goes to the POAM (by design). The synthetic corpus has no Info compliance rows, so only the unit tests cover it.
- Not done from the plan: Vulnerability Repository is still in Lite (step 7). The VBA RefreshAll still has an unbounded `CalculateUntilAsyncQueriesDone`.
- The Executive Summary has no SLA, Lifecycle or ownership header sections, and its tracker still lists `qry_SourcePivot`/`tblSourcePivot`. This predates Track A and Track A does not claim it.
- a06 (arrived during the review): it changes `fxNormOutput` and removes Description from the output fallback, so POAMRowKey changes. Existing Manual State and seed rows keyed by the old POAMRowKey are orphaned on upgrade. Python's `\s+` also collapses NBSP and other Unicode whitespace; M collapses only space, tab, CR and LF.

## Open items and rules Track A claims but does not fully meet
- Prod Compliance POAM load: the root-cause read-back is removed, but HIGH-1 and HIGH-2 are untested risks, and the gate (HIGH-3) cannot prove the fix.
- Cross Reference split: rename only (MEDIUM-4).
- Colors that survive a refresh: yes for the value rules; the fallback rule is defective (MEDIUM-1).
- Normalized slow on wide SCA exports: the scan is capped, not removed; columns are not pruned; the 7× re-evaluation makes total time worse.
- Clear keeps operator input: not met, and not reachable in prod (MEDIUM-2).
- Known gaps fail the build: label only (MEDIUM-3).
- Python/M parity tested on the M side: not done. The tests are Python-only, and the gate compares PQ against PQ.
- Lite drops the Vulnerability Repository: not done.
- Not claimed, but it blocks prod use: with macros blocked, nothing captures operator edits on the POAM sheets. A refresh overwrites query-output columns ("Manual State before routing" is still open).
