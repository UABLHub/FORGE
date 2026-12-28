# FORGE Lite A23: product logic maturity from the operator's side

Worker: product_logic. Copy: `/home/claude/swarm/product_logic` @ 7ea9bbe (unchanged; 44/44 tests pass).
Harness and scenario scripts: `/home/claude/swarm/work_pl/` (harness.py, data.py, scen1–5.py). Outputs: `/home/claude/swarm/work_pl/runs/<case>/out`.
Every run: `python3 -B src/forge_lite.py --input-dir runs/<case>/in --out-dir runs/<case>/out --run-id RNN --environment TEST --static-only [--baseline-book X]`.
The static lane never writes the companion (`state_commit = SKIPPED_NATIVE_BUILD_NOT_CERTIFIED`), so month-to-month carry was simulated with `save_baseline_book(<prior Compliance Baseline rows>, <Manual State rows>)`, the same call the native commit makes.
Inputs use `SC_HEADERS` (real Security Center names, `First Discovered = "Jan 1, 2026 08:00:00 EST"`) unless noted.

## Use-case results

| # | Case | Result | Evidence (observed values) |
|---|---|---|---|
| A | First run (5 vuln, 1 info, 6 compliance rows) | **Partial** | Vuln POAM 5, Comp POAM 3, Baseline 2 (1000103 Info, 1000104 Low), Recon 11 PASS. Routing and the output split are correct (200001 hostA/hostB on separate rows). **Every row: DueDate empty, SLAStatus "No Due Date"**, including the Critical (200002) and the CAT I (1000105). |
| B | Second month: 200002 and 200001/hostA remediated, 200006 new, 1000104 reopened (PASSED to FAILED), 1000103 absent | **Partial** | Vuln 4, Comp 5, Baseline 1. 1000104 left the Baseline and appeared as COMP00003 "Open (New)", with no Reopened marker. Remediated rows simply vanish: no "closed this run" record, no ActualCompletionDate. Continuing rows still read "Open (New)". **POAM IDs renumbered:** 200003 was VUL00004 in R01 and is VUL00003 in R02; 200001/hostB went from VUL00003 to VUL00002. |
| C | Operator edits Manual State, then reruns | **Partial / fail** | 1000101 Closed + False Positive + evidence gives Status "Closed", but the row **stays on the Compliance POAM** (in R02 too) and never reaches the Baseline. 1000102 Closed + PASSED was refused: the row reverts to "Open (New)" but shows Justification "PASSED", with no message. 1000105 Closed + Accepted Risk with no evidence was refused, and a second Manual State row for the same key (AssignedTo "K. Lee") **made both rows drop silently** (AssignedTo None). On 200003, In Progress, J. Smith, the milestone and TargetCompletion carried. 200004 vuln Closed + evidence stays "Open (New)" but shows the evidence: Vuln POAM has no closure path. |
| D | Baseline carries forward | **Pass (Python lane)** | 1000103 is absent from the R02 scan and is retained in the Baseline (hosts hostA; hostB). The seed reopened by 1000104 was suppressed in Python. The M `qry_ComplianceBaseline` has no anti-join against the Compliance POAM (code read), so in prod 1000104 would be in both places. |
| E | Clear and rerun (R02 rerun twice from its own commit) | **Pass** | Identical counts 4/5/1, Manual State 6 rows (not duplicated), POAM IDs identical across reruns. Clear itself is VBA/COM only and cannot be tested here. |
| F | Vulnerability export only (with seed) | **Pass** | Vuln 4, Comp 0, Baseline 1 (the seed is kept). |
| G | Compliance export only (with seed) | **Pass** | Vuln 0, Comp 5, Baseline 1. |
| H | Empty folder | **Fail (no guard)** | Builds normally: 0/0/0/0, release blockers unchanged (no "no input" blocker). With a seed: Baseline 1, all POAMs empty. To the operator this looks like "everything remediated". |
| I1 | The same file twice | **Pass** | Byte-identical copy de-duplicated: 9 source rows. |
| I2 | Overlapping exports (full + partial rerun) | **Partial** | 14 source rows, POAMs correct (4/5), but every SourceRowCount = 2 and the Source Rows KPI is inflated. |
| L | Last month's file left in the folder | **Fail** | R01 + R02 merged silently. Remediated 200002 and 200001/hostA come back. 1000104 is **Open on the POAM (FAILED) and Closed/PASSED in the Baseline at the same time**, and Route Reconciliation reports 20/20 PASS. |
| J | Wide SCA (152 extra columns, incl. `Status`, `State`, VPR, Accepted Risk) | **Pass** | Same routing as the narrow run (5/5/0). An extra `Status=Active` column did not leak into status. "Oracle Java" text did not misroute. |
| K | Real SC header names | **Fail on dates** | Columns are recognized. `First Discovered` in SC's native format does not parse (`parse_date('Jan 1, 2026 08:00:00 EST') -> None`; M `Date.FromText` will most likely fail the same way). With ISO dates the SLA is right: High 2026-11-01 → 2026-11-22 OVERDUE; CAT II → +90; CAT I → +30. |
| M | Nessus CSV (`Risk`, `Host`, no date column) | **Partial** | A High routes, with "No Due Date" and no flag explaining why. |
| N | Unclassifiable Critical (unknown provenance, no plugin/CVE) | **Fail** | It goes to the hidden *Needs Classification* sheet only. It is on no POAM, and the operator has no column to route it. |

## Findings (ranked)

**F1. CRITICAL: real Security Center dates give no due dates (confidence 4).** Every POAM row from a native SC export reads "No Due Date", so overdue Critical and CAT I items look compliant. Python `parse_date` takes only ISO and m/d/y. The mirror corpus uses ISO `First Observed`, so the 10923/560/123/97 parity never exercised this. *Fix:* parse `MMM d, yyyy HH:mm:ss TZ` in both lanes, with an explicit culture in M (`Date.FromText(Text.BeforeDelimiter(t," ",2), [Culture="en-US"])`). Raise a DataQuality flag and a summary count whenever a dated severity yields no due date. Add a native-format fixture to the mirror.

**F2. CRITICAL: Needs Classification hides actionable findings (confidence 5).** A Critical with unproven family is on no visible sheet. The only signal is a count on the Executive Summary, and that count is static (F3). *Fix:* show unclassified rows on a visible sheet, or on the Vulnerability POAM with RouteStatus "Needs Classification". Add an operator override in Manual State: a `RouteOverride` column, applied in the routing step in both lanes.

**F3. HIGH: the Executive Summary is static and incomplete (confidence 5).** Its numbers are the prebake values in `tblExecutiveSummarySource`, so after a prod refresh they are *wrong*, not blank. Against what the history requires:
- No SLA section (no OVERDUE, Due Soon or No Due Date counts).
- No lifecycle section.
- No ownership header: `--system-owner` and `--isso-issm` are accepted and ignored. There are no scan dates, scan types or audit-file version.
- The refresh tracker still lists the removed `qry_SourcePivot`.

*Fix:* formulas over the loaded POAM tables only (COUNTIFS on tblVulnerabilityPOAM[SLAStatus], etc.), with no ES query. Add SLA, lifecycle and ownership sections, and a test that fails when any ES cell refers to the static source table.

**F4. HIGH: no defined path for prod operator edits to reach next month (confidence 4).**
- The companion commit reads Manual State and the Baseline from the *Dev-certified* .xlsm, which never contains edits made in prod.
- Macro-free prod cannot run `FORGE_LitePromoteBaselineSeed`, so the Baseline Seed never advances inside a prod workbook.
- Passing last month's prod workbook as `--baseline-book` works in the static lane (seed 2, Manual State 6, J. Smith carried). But on a successful native build, `main()` calls `save_baseline_book()` on that same path, which **overwrites the operator's workbook** with a 3-sheet companion.

*Fix:* add a separate `--prior-workbook` input that is read and never written, and a documented monthly runbook (prod workbook → Dev → new build). Write the commit only to the companion path.

**F5. HIGH: closure does not behave the way the user decided (confidence 5).** The user's rule (06-19): Closed + justification + Admin Comments moves the item to the Baseline. A23:
- A valid closure stays on the POAM as "Closed" every month, never reaches the Baseline, and is counted neither as open nor as baselined.
- A refused closure is silent and keeps a stale "PASSED" justification on an open row.
- There is no Vulnerability POAM closure at all (no Justification column, by user decision), yet the evidence is displayed on an open row.

*Fix:* route valid closures to the Baseline with their justification and evidence in both lanes. Strip PASSED from open rows, and add a visible `ClosureCheck` column ("Refused: PASSED not allowed" / "Refused: evidence missing"). Get a decision on vulnerability false positives (D2).

**F6. HIGH: Manual State is hard to use and loses input silently (confidence 5).** It starts empty and hidden, and it is keyed by a hidden POAMRowKey of up to 500 characters that the operator must copy. Two rows for one key cause *both* to be dropped (ambiguity rule). Orphaned rows accumulate forever with no indicator. *Fix:* prefill one Manual State row per current POAM row, or make the POAM ID plus visible columns the key. Treat a duplicate key as a visible conflict, last-edited wins with a flag, never as a silent drop. Add a `MatchStatus` column (Matched / Orphan / Conflict).

**F7. HIGH: the two lanes disagree on reopened findings (confidence 4).** Python drops the seed row when the same identity is active on the Compliance POAM. M does not, so prod shows the check Closed/PASSED in the Baseline and Open on the POAM. Neither lane marks the row "Reopened" or clears the stale Baseline evidence. This is the known A23 open item. It is an operator-visible contradiction and should be a release blocker. *Fix:* a buffered LeftAnti on the small active-key list, plus `LifecycleState = Reopened` when a seed identity is matched.

**F8. MEDIUM: POAM IDs are not stable across months (confidence 5).** IDs are positional (severity, plugin, key). They shift whenever an earlier row disappears, so any ticket, eMASS line or email that cites "VUL00004" points at a different finding next month. *Fix:* derive the ID from a hash of POAMRowKey, or carry the ID forward in the companion and assign new ones only to new keys.

**F9. MEDIUM: no lifecycle (confidence 5).** `LIFECYCLE_VALUES` exists, but every row is `LifecycleState = Current` and "Open (New)" every month. Remediated items vanish without a record. The ISSO cannot report "closed this month" or New vs Continuing. *Fix:* keep the prior run's POAMRowKey list in the companion and derive New / Continuing / Reopened, plus a "Closed This Run" count from keys that are absent.

**F10. MEDIUM: mixed or stale inputs are not detected (confidence 5).** Two months' files merge silently and produce contradictory rows that Route Reconciliation passes. *Fix:* report the scan-date range per file. Block or warn when files differ by more than N days, or when the same check is both PASSED and FAILED on one host.

**F11. MEDIUM: an empty input is not a failure (confidence 5).** *Fix:* make zero source rows a release blocker and show a red ES banner. A refresh that drops source rows by more than X% from the prior run should warn.

**F12. LOW: overlapping exports double SourceRowCount** (5). Dedupe on row content, not file bytes.

**F13. LOW: Route Reconciliation adds little for the operator.** It cost 278 s on Dev and missed the L contradiction. Make it connection-only with its exception count on the ES (STATUS option 1).

**F14. LOW: there is no eMASS output in Lite** (confidence 5; `EMASS_HEADERS` exists but no sheet is built). Decision needed (D7).

## Open doctrine decisions that block a dependable monthly workflow

- **D1. State carrier and monthly runbook.** Who moves the prod workbook's Manual State and Baseline to Dev, under what file name, and whether the prod workbook itself is the next month's input (F4).
- **D2. Closure.** Confirm "valid Compliance closure → Baseline" for Lite. Decide whether vulnerability False Positive or Accepted Risk can be recorded and closed, given the user's "no Justification on Vuln POAM" rule.
- **D3. Lifecycle in Lite.** Lite doctrine allows only the Baseline as history. New / Continuing / Reopened / Closed-this-run needs a prior-key list. Decide whether that list counts as "history".
- **D4. POAM ID identity.** Positional per run, or stable per finding (F8).
- **D5. Executive Summary.** Formulas over loaded tables, or a query (F3). Also confirm the required sections and the 4 charts against the RC3.5.6 template.
- **D6. SLA clock.** First Discovered vs scan date. Does a reopened finding restart the clock? What does "No Due Date" mean for a dated High?
- **D7. eMASS export.** In Lite or Full only, and which official columns.
- **D8. Needs Classification.** Operator override mechanism and visibility (F2).
- **D9. Vulnerability Repository.** Doctrine says it is not part of Lite, yet it is still a hidden sheet read by `qry_VulnerabilityPOAM`.
- **D10. Multi-file policy.** Several exports per month, overlapping or stale (F10, F12).

## Recommended acceptance tests (before "production-ready")

Run each in both lanes (pytest and the Dev PQ gate) with parity.

1. **AT-DATE-SC:** SC export with `First Discovered = "Nov 1, 2026 08:00:00 EST"`, a High vulnerability and a CAT I compliance row. Expect DueDate 2026-11-22 and 2026-12-01, and SLAStatus OVERDUE (today ≥ 2026-12-02).
2. **AT-DATE-MISSING:** a High with no date column. Expect "No Due Date" plus a DataQuality flag, and an ES "No Due Date (dated severities)" count of 1.
3. **AT-REOPEN:** R01 has 1000104 Low/PASSED, so it goes to the Baseline. R02 has 1000104 High/FAILED. Expect it on the Compliance POAM with LifecycleState "Reopened", absent from the Baseline, with the same count in Python and PQ.
4. **AT-CLOSE-VALID:** Manual State Closed + False Positive + evidence on a Compliance row. After refresh, expect it gone from the Compliance POAM and in the Baseline with Justification "False Positive" and the evidence text. Compliance POAM −1, Baseline +1, and no FindingKey on both sheets.
5. **AT-CLOSE-REFUSED:** Closed + PASSED, and Closed with blank evidence. Expect both to stay Open, Justification blank in the PASSED case, and a ClosureCheck reason on each.
6. **AT-MANUAL-DUP:** two Manual State rows for one key. Expect one applied, Conflict flagged, and no silent loss.
7. **AT-MANUAL-ORPHAN:** a Manual State row whose finding is remediated. Expect MatchStatus Orphan, kept, and counted on the ES.
8. **AT-ID-STABLE:** R01 → R02 with an earlier row remediated. Expect every surviving finding to keep its POAM ID.
9. **AT-MONTHLY-LOOP:** prebake R01 on Dev, edit Manual State in the macro-free _PROD.xlsx (owner, milestone, closure), save, then build R02 on Dev from that file. Expect the edits present in R02, and the R01 prod file byte-identical afterwards (not overwritten).
10. **AT-BASELINE-CARRY:** a check that passed in R01 and is absent in R02. Expect it in the R02 Baseline in both lanes. After three months, the Baseline is monotone except for reopened rows and has no duplicate identities.
11. **AT-EMPTY:** empty folder, and a folder of zero-row CSVs. Expect `release_blockers` to contain "no_source_rows" and a red ES banner, with the Baseline still retained.
12. **AT-STALE-MIX:** R01 and R02 files together. Expect a mixed-scan-date warning or blocker, and no identity both Open on the POAM and PASSED in the Baseline.
13. **AT-DUP-OVERLAP:** full export plus a partial re-export. Expect SourceRowCount = 1 per host-row and Source Rows equal to the unique rows.
14. **AT-WIDE-SCA:** 150+ extra columns including `Status`, `State` and `Result`. Expect routing identical to the narrow file, and refresh time recorded with an agreed ceiling.
15. **AT-NEEDS-CLASS:** an unknown-provenance Critical. Expect it visible to the operator, then routed by a Manual State RouteOverride after refresh.
16. **AT-ES-LIVE:** after a prod refresh on new data, every ES number equals a COUNTIFS on the loaded tables. Expect SLA, lifecycle and ownership sections present, the owner and ISSO values shown, and no reference to the static source or removed queries.
17. **AT-CLEAR-RERUN-IDEMPOTENT:** Clear → save → reopen → refresh twice. Expect identical POAM IDs, Manual State rows and Baseline (already partly covered by T2; add the ID and Manual State checks).
