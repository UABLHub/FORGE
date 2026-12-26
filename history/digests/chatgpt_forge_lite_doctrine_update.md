# Digest: ChatGPT chat "FORGE LITE DOCTRINE Update" (2026-07-18 → 2026-09-02)

Source: `history/chatgpt/chatgpt_forge_lite_doctrine_update_transcript.md` (8,950 lines, read in full), cross-checked against `reference/LINEAGE.md`, `history/*GATE_RESULT.json` (RC78, RC81, RC88, RC89), `history/pasted_markdown_3.md` (Claude RC81→RC86 test log the user pasted on 08-24) and `history/chatgpt_patches/` (steps 156–208 = RC87–RC90 patch scripts).

**Lineage warning (applies to every section).** Two code lineages ran side by side in this chat, and both used the same RC numbers:
- **ChatGPT built these:** RC2, RC6 HF1, RC8, RC8 HF1, RC9, RC10, RC10 HF1, RC66, RC69, RC72 HF1, RC77, RC87, RC88, RC89, RC90, and the synthetic test packs.
- **The user ran and uploaded these:** RC6, "RC8", "RC9", "RC10", RC46, RC65, RC68, RC70, RC72, RC73, RC74, RC76, RC78, V79, RC81 and RC86. They came from the user's other lineage (Claude), with test narration pasted from Claude. The user said so twice: "THIS IS A DIFFERENT RC10 then yours" (07-19) and "these test and rhetoric were not made with any version you generated even if its the same number" (08-20).
- **What was run where:**
  - None of the ChatGPT builds RC66–RC77 shows any evidence of a native run.
  - RC87–RC89 are ChatGPT patches on Claude's RC86. The user ran them in Dev and Prod.
  - RC90 was never run.

---

## 1. Requirements and business rules the USER stated

**Workflow and prod constraints**
- 2026-07-18 (RC2 workbooks). USER: after "Clear Current Run", the "seed/user input didnt stick for adding to baseline". The user expects Clear to keep the seed and operator input that feed the Baseline.
- 2026-07-18. USER: the "Load for Prod" macro got stuck at "Gathering data", and the "Actual PQ [was] not binded to sheet". After that the user ran the "Sanitized for prod" macro. This is the intended order: Dev prebake → Clear/Sanitize → Prod.
- 2026-07-18. USER, quoting a pasted review, asked for:
  - a mashup-integrity gate that fails the build if `xl/connections.xml` has `Microsoft.Mashup.OleDb.1` but `xl/_rels/connections.xml.rels` has no dataMashup relationship;
  - static fallback must not be named `.xlsm`, or must be stamped "static preview — PQ not live";
  - real content in CODEX sections 47/48;
  - a populated Defect Register;
  - stub VBA either wired up or explicitly disabled.
- 2026-07-18. USER asked: "Decide what LITE actually is". Write a LITE addendum to the CODEX ("sheet list, helper-function names, the Baseline Seed carry-forward model in place of ManualStateKey") or fold LITE back into the main doctrine. "Create updated Codex and follow the rules of Codex ensure FORGE LITE is included."
- 2026-07-19. USER runs the prebake on Windows with `py forge_lite_v25_rcN.py --input-dir C:\ACAS\Run01 --out-dir C:\ACAS\Reports --run-id … --environment PROD|Dev`. Later runs add `--baseline-book …Compliance_Baseline.xlsx --com-timeout 300`.
- 2026-07-19 (RC10). USER: "make sure you dont get this same issue" (the `timeout_seconds` NameError). The user expects ChatGPT's builds to be hardened against defects seen in other lineages.
- 2026-08-02 (RC65). USER: "Give me the py so I can run in dev and test." Deliverables must be runnable standalone `.py` files.
- 2026-08-19 (RC76). USER: "Improve and re-add the elements that were deferred for precaution. Add test gates, error message so we can know where/why things stall/fail."
- 2026-08-20. USER: "for now generate test files to mirror prod". Then: "dont need application, db,, or ppsm. just standard vul and standard compliance."
- 2026-08-20. USER: "other bindings should still be occuring because we want the component to still operate during testing. We are trying understand why last prod run stalled". Do not strip bindings during diagnosis.
- 2026-08-20. USER: "keep the deferred items ready to interject into new version."
- 2026-08-24 (RC86/RC87). USER's prod process:
  - Prebake in Dev, then "Cleared and ran PQ after Python in Dev", then "cleared again and opened in prod".
  - In Prod the user refreshes queries one at a time ("Re-Ran PQs in sequence"; "Tried compliance before Vul").
  - The user does not know what Normalized Source or Route Reconciliation are for ("not even sure what values those bring").
- 2026-08-24. USER: "Compliance Baseline external file I thought to be not required". The user expects Compliance POAM to load without the companion file.
- 2026-08-24. USER: "Compliance POAM should be running." Current findings must load regardless of the state features.
- 2026-08-31. USER: "V24_9 RC 8 was the last functional enough version of Forge in PROD that ran/created a Compliance POAM." The workbook they attached "is not the actual workbook run in prod. Likely the test after prebake in dev".

**Compliance severity, CAT and routing**
- 2026-07-21. USER: "since failed and medium need operator to take action they Both go to Compliance POAM for action and input."
- 2026-07-21. USER, the authoritative rule: "Low compliance scan severity is passed check, medium severity compliance check needs manual review, High severity compliance scan is a failed check."
  - Low → Compliance Baseline (Closed/PASSED).
  - Medium and High → Compliance POAM.
- 2026-07-21. USER:
  - "there should be some level of cross referencing. by my definition medium and passed cant be a thing."
  - "yes the severity should take precedence but the actual severity should be properly captured as well."
  - Severity outranks raw Result. Conflicts must be visible.
- 2026-07-21. USER: CAT must be found exhaustively. Find "all the interations of CAT, where to Find it, ensure you scan the full scope so to not stop short, check for actual number and roman numerals."
- 2026-08-24. USER: "I need to be able to sort my STIGS for true severity". They clarified this is not Excel sorting but "sorting through all the iterations CATegory of a STIG can come in and combing through all the data/columns to get the true severity to pair and resolve with whats in the severity column."
- 2026-08-24. USER rejected extra structure: "You are suggesting adding another step and another tab? It sounds like the code aleady supports the reconciliation happening. Why wont it load?"

**Baseline, manual state and persistence**
- 2026-07-23 and 2026-08-02 (RC46, RC65). USER challenged the claim that PQ cannot carry seeds or retain user inputs, or "refresh into a baseline per fresh with only using self contained workbook no PY no Macro". The user asked whether this works.
- 2026-08-02. USER: "This shouldnt be self contained. Isnt there an external workbook because input cannot carryover with PQ run within same workbook?"
- 2026-08-02. USER: "If we were using Python, VBA, Office Script, or manual commit mechanism then an external document would not matter. 'Automatically' may be causing confusion. Is it possible in any way you run a PQ that will carry over input self contained or with companinon workbook?"
- 2026-08-20. USER asked ChatGPT to address two things:
  - "the claims that carry over cant be managed internally by single worknook";
  - the "potential pivot of archetiture to maintain and mirror columns from poam to baseline in terms of feasibility and optimization."

**Doctrine and CODEX content**
- 2026-07-18. USER: the Doctrine should cover:
  - "build up and Historic components, cyber professional mission, functional outline engineering specifications, logical implications, key features, operational dependencies, lessons learned, anti-reggression elements, gates, warnings, forecasts, etc since version 1";
  - "the current run focus of Lite VS Full Capability of FORGE including future pathways (and how to execute these)".
- 2026-07-19. USER (review): code embedded in the DOCX must be runnable. Appendix N lost its indentation, which made it "IndentationError … line 54". Manifest hashes must match files that were actually delivered.

**Sheet and column facts (from the build contract, not stated by the user; shown for reference)**
- Visible sheets: Executive Summary, Vulnerability POAM, Compliance POAM, Application POAM, Compliance Baseline.
- Hidden sheets as of RC89: Executive Summary Source, Needs Classification, Route Reconciliation, Baseline Seed, Vulnerability Repository, Manual State, Lite Config, Raw Source, Normalized Source, Color Matrix, Dropdown Selections.
- Trace columns hidden on each operator sheet: FindingKey, POAMRowKey, EvidenceVariantKeyList, SourceRowCount.
- Compliance SLA by CAT (doctrine ChatGPT cited from earlier chats; the user accepted it): CAT I = 30 days, CAT II = 90, CAT III = 180.

## 2. Test gates, acceptance criteria and doctrine checks, and what happened to them

| Date / ver | Gate or criterion (by whom) | Later violated or missed? Evidence |
|---|---|---|
| 07-18 RC2 | DataMashup relationship gate: `connections.xml.rels` must resolve a dataMashup whenever a Mashup provider is present (USER asked; CHATGPT built it) | Held. RC81/88/89 gates show `native_pq_package_gate PASS`. But the gate certifies the **build-time** package only. RC88/89 passed while Prod Compliance would not refresh. |
| 07-18 RC2 | Ten (later 9, then 8) required Load-To bindings must be valid from table → QueryTable → connection; "Getting Data" placeholders block release (CHATGPT) | Held at build time: 8/8 valid in RC88/89. No gate ever covered the post-Clear / post-reopen / post-refresh state, which is where Prod failed (09-02 Test 1/2). |
| 07-18 RC2 | Static fallback is `.xlsx` only, stamped STATIC_PREVIEW (USER/CHATGPT) | The gate first false-failed valid static previews. This was fixed on 07-18 (user review "Pasted text(41)"). Later it held: runs report FAILED_NATIVE_BUILD instead of fake `.xlsm`. |
| 07-18 RC2 | "Clear Current Run preserves Baseline Seed and Compliance Baseline; Sanitize clears both" (CHATGPT doctrine) | Missed. Nobody gated how Clear treats QueryTable bodies. On 08-31 ChatGPT found V25 Clear does `DataBodyRange.Delete` on all query tables, where RC8 used `ClearContents`. Test 2 on 09-02 (Clear→save→close→reopen in **Dev**) left Compliance unable to load. |
| 07-18 RC2 | Defect Register; CODEX §47/48 filled in (USER) | Delivered once (07-18/19). The CODEX was never updated again in this chat, so none of the RC8–RC90 defects went into the Register. |
| 07-19 | CODEX appendix source must match the delivered file: "Full runnable source" with hashes in Appendix O (CHATGPT claim) | Violated. ChatGPT delivered the old 312-line gate instead of the 573-line one, and Appendix N's indentation was flattened (USER found both, 07-19). The appendix was relabeled "Verified Source Mirror". |
| 07-19 RC6 HF1 | Static M delimiter/formula gate run before COM (CHATGPT) | Held. The missing-comma class did not recur in the tested runs. |
| 07-19 RC8 | Raw Source must be firewall-safe: no `Excel.CurrentWorkbook`/`qry_Parameters` mixed with `Folder.Files` (CHATGPT) | Partly violated. RC65 (08-02) put `Excel.Workbook(File.Contents(...))` external state into PQ. Later the whole V25 chain came to rely on `Excel.CurrentWorkbook(tblNormalizedSource)`. ChatGPT named that round-trip as the primary regression on 09-02. |
| 07-19 RC8 HF1 | No per-query `Workbook.Queries` enumeration (CHATGPT) | Reintroduced in RC68 (08-03, ChatGPT's review) and removed again in RC70. |
| 07-19 RC9 | Anti-regression gate: no PIPE-based COM child logging (CHATGPT, after the USER found the deadlock) | Held. RC46 and later wrote child output to files. |
| 07-19 RC10 | No `CalculateUntilAsyncQueriesDone`; bounded per-QueryTable polling/cancel (CHATGPT) | Violated repeatedly. The global wait came back in RC46 (07-23), RC65 (08-02), RC68 (08-03), RC70 (08-13), RC72 and RC73 (08-13). The Python path dropped it only at RC76. The embedded VBA Refresh still had it at RC81 (ChatGPT, 08-20) and it was never shown removed in the tested lineage. |
| 07-19 RC10 | Executable identity attestation: script name + SHA-256 in the result JSON; internal VERSION must match the filename (CHATGPT) | Violated often in the uploaded lineage: RC46 identified itself as RC8, RC68's BUILD_NAME said RC65, RC70's DISPLAY_VERSION said RC68, RC86/88 had a stale "RC86" display label (fixed in RC89). `executed_script_sha256` only appears from RC73/RC78. |
| 07-19 RC10 HF1 | Symbol-table audit: no unbound globals in the COM worker (CHATGPT) | No later NameError was reported. |
| 07-21 | Compliance doctrine (USER/CHATGPT): Severity Low → Passed → Baseline; Medium → Manual → POAM; High/Critical → Failed → POAM; raw Result only cross-checks; conflicts flagged; CAT never inferred from Severity; Severity never inferred from CAT | Violated in the uploaded builds:<br>• RC46: the Python lane still built CAT from Severity, and `is_base = Low or Status==Closed or Justification==PASSED`.<br>• RC65: Low+Failed rows were dropped by a `Severity != Low` filter, and CAT Unknown got a 90-day SLA.<br>• RC70: Severity fell back to CAT.<br>• RC72: the Python `comp_rows` Low exclusion was still there (fixed in RC73). |
| 07-21 | CAT extraction: tiered and exhaustive (structured → cross-refs → evidence → full row); III before II before I; Roman and numeric; bare `I/II/III/1/2/3` allowed only in CAT-specific fields (USER/CHATGPT) | Violated:<br>• RC70: M did not accept bare values.<br>• RC77 (ChatGPT lineage): the gate claimed "bare structured CAT in Python and M PASS", yet the tested RC81 M still lacked it and also missed trailing punctuation ("Category I.").<br>• Result: 66 of 97 Baseline rows were CAT Unknown, 50 of them falsely (CHATGPT analysis, 08-20).<br>• RC81's gate was PASS anyway. Fixed by RC83/86 (33/32/16/16). |
| 07-21 | Required parity test vectors: 10 Severity × Result × CAT cases run through both Python and M (CHATGPT, RC46 review) | Not enforced on M in the tested lineage. ChatGPT's RC66/69/77 ran synthetic cases in the Python/static lane only; there is no evidence of M-side parity tests in the user's builds. |
| 07-23 (RC46 review) | Known-incomplete features must be release-blocking booleans (`baseline_seed_merge_active`, `manual_state_merge_active`, `executive_summary_live`, `python_pq_compliance_parity`) (CHATGPT) | Violated. RC78, RC81, RC88 and RC89 gates still record `executive_summary_live_pq: STATIC_ONLY_TEMPORARY_refresh_hangs_indefinitely_root_cause_unresolved` and `route_exceptions_kpi: OMITTED_TEMPORARY` as text while the overall status is PASS. |
| 08-02 RC66 | Manual closure is valid only with Status=Closed + approved non-PASSED Justification + Admin Comments/Evidence; Manual State applied **before** routing (CHATGPT) | Never achieved in the tested lineage:<br>• RC70: `_Manual.Status` was dropped and the join came after routing.<br>• RC73/81/86: the join is still after the route filter (CHATGPT, 08-13 and 08-20).<br>• RC88: Manual State was removed from Compliance POAM entirely. |
| 08-02 RC66 | Reopened Baseline Seed suppression: a seed row is dropped when the same identity is active in Compliance POAM (CHATGPT) | RC69's version hung `qry_ComplianceBaseline`. RC70 reverted it (Baseline then took 11 s). As of RC81/86 it is still absent from PQ (CHATGPT, 08-20 and 08-24). ChatGPT's RC77 left-anti version was never run. |
| 08-02 RC66 | No external `File.Contents` state in PQ: "self-contained" (CHATGPT) | Reversed the same day after USER pushback (see §6). |
| 08-03 RC69 / 08-13 | Companion state commit happens only after native certification (CHATGPT) | RC70 and RC73 wrote the companion during the static build. RC76 fixed this. RC81/88/89 show `state_commit: PASS_AFTER_NATIVE_CERTIFICATION`. Held after RC76. |
| 08-13 (RC70 review) | A 15-item gate list: display-version mismatch, manual state before routing, Closed consumed, stale PASSED cleared, reopened-suppression parity, CAT⇄Severity inference, bare CAT, global async wait, full-row COM enumeration, per-cell paint, commit before certification, Vulnerability Repository active, Exec Summary refresh-aligned, script SHA missing (CHATGPT) | Mostly missed in the tested lineage:<br>• Vulnerability Repository is still a hidden sheet in the RC78/81/88/89 gates, although LITE doctrine says the Baseline is the only retained history.<br>• The Exec Summary is still static.<br>• The VBA async wait was still present at RC81.<br>• Only the visuals, the commit timing and the script SHA were fixed. |
| 08-19 RC77 | 56 clean-build checks; acyclic PQ graph; `Table.Buffer` only on a small key table (CHATGPT) | RC77 was never run natively. The user continued on RC78+ from the other lineage. |
| 08-20 | RC78 representative-record grouping must be verified on the 10,923-row set; add a group-consistency diagnostic before trusting first-row fields (CHATGPT) | Grouping was verified indirectly (RC81 native pass on the synthetic mirror). The group-consistency check was never implemented. |
| 08-20 | Headline metric must be the native post-refresh Baseline count, not pre-refresh estimates (CHATGPT, after "57/87") | Missed. The RC88/89 gates still report `compliance_baseline_seed_merge_estimate: 194` with 97 seed rows and 97 committed. |
| 08-20 | Persist per-query timings; WARN above 60 s, CRITICAL above 180 s (CHATGPT) | Not seen in the RC81/88/89 gate JSON. |
| 08-24 | Freeze the RC86 reference: Source Pivot gone, "seven expected native bindings", 560/123/97, CAT 33/32/16/16, 0 duplicate FindingKey, commit 97, Mashup PASS (CHATGPT) | Numbers held in RC88/89 Dev builds. The binding count did not: RC88/89 have **8** bindings (Raw, Normalized, NeedsClassification, Vul, Comp, App, Baseline, RouteRecon). The freeze passed in Dev while Prod Compliance failed. |
| 08-24 | Hidden-sheet visual doctrine: no row-range wrap/alignment/dropdowns/value-painting on support sheets; gate it permanently (CHATGPT, from the RC81/86 findings) | Implemented in RC86 (Claude lineage). No dedicated gate seen in the gate JSONs. |
| 08-24 | One declarative contract (`LITE_OUTPUT_LOADS`) must drive the runner gate, the package gate and the standalone verifier (CHATGPT, after the stale Source Pivot verifier false-fail) | Not implemented in this chat. |
| 08-24 RC87–RC90 | Compliance-specific gates: `direct_normalized_table`, `no_baseline_dependency`, `no_manual_state_dependency`, `representative_grouping`, `narrow_before_group`, `buffered_filtered_subset`, `local_deterministic_grouping`, `narrow_aggregate_only`, `representative_distinct` (CHATGPT) | All PASS in RC88/89 while Prod Compliance still failed. `compliance_poam_direct_normalized_table=true` certified the exact pattern (`Excel.CurrentWorkbook(tblNormalizedSource)`) that ChatGPT named the root cause on 09-02. **The gate enforced the bug.** |

## 3. Prod and Dev test results the USER reported

- **2026-07-18, RC2 (RUN-0005 and RUN-001 retry):**
  - Clear Current Run cleared the tabs but the seed/user input did not carry to the baseline.
  - "Load for Prod" stuck at "Gathering data"; no OLEDB connections were created.
  - CHATGPT forensics: RUN-0005 had 5 of 10 bindings plus 5 "Getting Data" placeholders; the retry had 0 QueryTables (a static workbook named `.xlsm`); both lacked `connections.xml.rels`.
- **2026-07-19, "RC6" on the workstation (`--environment PROD`):**
  - Data engine: 1,003 source rows; VulnPOAM 159, CompPOAM 54, AppPOAM 4, Baseline 30, seed 30; 0 Needs Classification.
  - Excel COM failed creating 8 query tables (0x800A03EC). The file identified itself internally as RC2.
- **2026-07-19, "RC8" (ChatGPT's RC6 HF1 renamed):** COM/VBE timed out at 180 s; same counts.
- **2026-07-19, RC8 (ChatGPT's):** timed out at 300 s. Queries 1–13 were added; it stopped before query 14 (`fxDueDate`). The summary JSON wrongly showed query 1.
- **2026-07-19, "RC9" (another lineage; internally RC8):**
  - With `--environment Dev`, all 40 queries were added and all 10 bindings created.
  - It then stalled at `ASYNC_WAIT_BEGIN` (`CalculateUntilAsyncQueriesDone`) for 300 s.
- **2026-07-19, "RC10" (another lineage; internally RC8):** failed with `name 'timeout_seconds' is not defined`, after the queries and bindings were created.
- **2026-08-13, RC70 (user's lineage, Claude narration pasted):**
  - `qry_ComplianceBaseline` finished in 11 s after the RC69 suppression was reverted (RC69 had hung).
  - Everything through `VBA_EMBED_DONE` passed.
  - `VISUALS_BEGIN` then hung for 30 minutes until the hard ceiling.
  - RouteReconciliation took 71 s.
- **2026-08-19/20, RC73→RC74→RC78 (user's lineage, pasted):**
  - The RC73 SHA `e8dbf9ed…` matched ChatGPT's review.
  - A real Prod-scale run (10,923 rows, 24 files) on a pre-RC78 build: Raw and Normalized completed; VulnerabilityPOAM and CompliancePOAM were both "independently slow" and never finished.
  - RC78 on the small 851-row set succeeded. It read 30 seed rows committed by RC76 (first cross-run continuity). The delivered Baseline had 30 rows with 0 duplicates, but the JSON reported 57 (and an 87 estimate).
- **2026-08-20, RC78 on ChatGPT's synthetic 10,923-row Vul/Comp mirror (gate JSON):**
  - Python lane: 560 Vul / 123 Comp / 97 Baseline / 0 App.
  - Native: Raw finished in about 3 s, then `qry_NormalizedSource` was inactive for 300 s and was killed.
  - The ApplicationPOAM binding took about 40 s with 0 rows.
  - `baseline_seed_rows 0` (the wrong companion, DEV_RC76, was used).
- **2026-08-20, V79 (user's lineage):** run once against ChatGPT's samples; no details given.
- **2026-08-20, RC81 (user's lineage; gate JSON + XLSM):**
  - First full native pass at 10,923 rows: `NATIVE_PQ_XLSM`, 42 queries, 9 bindings valid, 560/123/0/97.
  - State commit after certification: 97.
  - Claude's narration said this was "the exact dataset that failed" in Prod. The counts are identical to ChatGPT's synthetic pack, and on 08-25 ChatGPT itself called the workbook "clearly the synthetic PROD-mirror workload".
  - CAT: 66 of 97 Baseline rows Unknown.
  - "2 of 4 trace columns hidden" was reported; ChatGPT showed this was false.
- **2026-08-24, RC80→RC86 (pasted_markdown_3):**
  - RC80/81: the Source Pivot re-evaluation fix let the full PQ chain finish. Visuals then stalled painting the hidden Source Pivot (Status 75 s, Justification 36 s, stuck on Severity).
  - RC86: the first run stalled at NormalizedSource (300 s). A second run with no code change succeeded. Result: 16 sheets, Source Pivot absent, "7 bindings", 560/123/1/97, CAT 33/32/16/16, 0 duplicate FindingKey, companion 97.
- **2026-08-24, RC86 in PROD:**
  - "PQ failed in Prod for compliance POAM again."
  - Raw and Normalized: 10,923 rows each. Vulnerability: 120 rows, loaded "almost instantaneously". Route Reconciliation: 654 rows.
  - With or without the external Baseline file: no change.
- **2026-08-24, RC87 (ChatGPT patch):** In Dev, Clear then PQ succeeded. In Prod, after Clear, Compliance did not run (even when run before Vul) and Vul ran, with "the same row numbers". Manual State and Route Reconciliation were not run.
- **2026-08-25, RC88:**
  - Build gate (Dev): `NATIVE_PQ_XLSM`, 41 queries, 8 bindings valid (Compliance on connection 5), 560/123/0/97, seed 97 read, commit 97.
  - The user uploaded the artifacts without comment. ChatGPT treated the Prod result as still failing.
- **2026-08-25/26, RC89:** the Dev gate was the same as RC88 plus the buffered/local-grouping gates (all PASS). The user, 08-26: "no change in prod, compliance doesn't load".
- **2026-08-31:** the user named V24.9 Lite RC8 as the last version that produced a Compliance POAM in Prod. The attached RC8 workbook was a Dev post-prebake test, not a Prod run.
- **2026-09-02, the user's two no-code tests:**
  - **Test 2 (Dev):** fresh RC89 → Clear → save → close → reopen → refresh only Compliance. **Compliance did not load.**
  - **Test 1 (Prod):** fresh prebaked RC89, no Clear → **Compliance loaded rows**. After the user refreshed Raw Source, then Normalized, then Compliance, **Compliance did not load**.

## 4. Bugs and root causes identified, and whether the fix was confirmed in prod

| Date / ver | Bug → root cause (who found it) | Fix confirmed in prod? |
|---|---|---|
| 07-18 RC2 | Baseline Seed lost on Clear: `FORGE_ClearCurrentRun` calls `PromoteBaselineSeed`, then clears "Baseline Seed" in the same loop; promotion is a positional copy with errors suppressed (CHATGPT) | Fixed in RC2 (header-mapped, POAMRowKey→FindingKey). Never confirmed in prod. |
| 07-18 RC2 | Native packages missing `connections.xml.rels`; 5 of 10 bindings; static retry saved as `.xlsm` (CHATGPT) | The gate catches it. No prod confirmation. |
| 07-19 RC6 | Missing comma after the `Make` record in `qry_NormalizedSource` M; 7 downstream queries cascade-fail. RC6 also dropped the row-level `try` guards and called a nonexistent `FORGE_LiteApplyVisualsSilent` (CHATGPT) | Next run got past table creation (Dev workstation). Confirmed in Dev only. |
| 07-19 RC6/RC8 | `qry_RawSource` mixed `qry_Parameters`/`Excel.CurrentWorkbook` with `Folder.Files` (firewall risk); 10 sequential refreshes (CHATGPT) | Fixed in RC8. The next run stalled for an unrelated reason. |
| 07-19 RC8 | Stall after query 13. CHATGPT blamed per-query `Workbook.Queries` enumeration (RC8 HF1). **USER found the real cause**: the COM child used `stdout=PIPE/stderr=PIPE`, the parent never drained them, and the pipe buffer filled | RC9 (file logs). The next user run (other RC9) got past query add. Dev only. |
| 07-19 RC8 | Watchdog `last_checkpoint` stuck on query 1 because it tracked the stage name only (CHATGPT) | Fixed RC8 HF1, reworked again in RC77. |
| 07-19 "RC9" | Stall inside `CalculateUntilAsyncQueriesDone` (unbounded) (CHATGPT) | RC10 bounded polling. Not confirmed; the pattern recurred in later uploaded builds. |
| 07-19 "RC10" | `timeout_seconds` NameError in the other lineage's refresh loop (CHATGPT) | Not ChatGPT's code. Hardened in RC10 HF1. |
| 07-21 | Compliance routing used OR rules (`Low or Closed or PASSED` → Baseline), so Passed+Medium went to Baseline; CAT came from compliance Severity; CAT search was only `CAT`/`Category` (CHATGPT, after USER correction) | Fixed progressively in the uploaded RC65/RC73 lineage. The Severity-routing behavior was never isolated in a prod test. |
| 07-23 RC46 | Internally RC8; seed merge disabled (`current_pass_only_TEMPORARY_seed_merge_disabled`); `qry_ManualState` orphaned; Exec Summary not bound; Python/PQ parity failure; likely `PKG_REL_NS`/`_resolve_part` naming defect (CHATGPT) | Partially fixed in later uploaded builds. Exec Summary was still static at RC89. |
| 08-02 RC65 | External `File.Contents` state in PQ; Manual State not authoritative; Low+Failed conflict dropped by the POAM filter; CAT Unknown given a 90-day SLA; seed not suppressing reopened rows (CHATGPT) | The SLA fix is visible in RC68. Others: see §2. |
| 08-03 RC68 | BUILD_NAME RC65; `wb.Queries` loop returned; global async waits returned; total-runtime watchdog; no reopened suppression; stale PASSED survives (CHATGPT) | n/a (the user moved on). |
| 08-13 RC69→RC70 | RC69 reopened-suppression M hung `qry_ComplianceBaseline` (user's lineage); reverting it gave 11 s (USER/Claude) | Confirmed in Dev (RC70 run). Suppression is still missing. |
| 08-13 RC70 | VISUALS hang: `for c in ws.Rows(1).Cells` (16,384 columns, sticky UsedRange) plus per-cell COM painting on 10 sheets including hidden 1k-row sheets (CHATGPT) | Fixed in the uploaded RC72 (ListObject header, bulk range paint). The RC73 fallback `list(ws.Rows(1).Cells)[:200]` was fixed in RC74. Confirmed in Dev (RC81 passes visuals). |
| 08-13 RC70 | `_Manual.Status` dropped; Manual State joined after routing; static build ran `normalize_rows(raw, {}, {})` and ignored prior Manual State; companion written before certification; Vulnerability Repository persisted; Severity fell back to CAT; bare CAT missing (CHATGPT) | Commit timing fixed in RC76 (gate PASS_AFTER_NATIVE_CERTIFICATION). Manual State routing was never fixed. Vulnerability Repository is still present at RC89. |
| 08-13 RC72 | Python `comp_rows` kept `Severity != Low`, dropping Low+Failed (CHATGPT) | Adopted in the user's RC73. |
| 08-19 pre-RC78 | Real 10,923-row prod: Vul and Comp POAM very slow because `fxFirstText`/`fxFirstAny` re-scan each group about 15–18 times in `Table.Group` (Claude lineage, endorsed by CHATGPT) | RC78 representative-row grouping. In the 08-24 Prod run Vul loaded "almost instantaneously". Confirmed for Vul in prod; Comp never loaded. |
| 08-20 RC78 (synthetic) | NormalizedSource >300 s. Cause per pasted_markdown_3: downstream queries re-evaluating `qry_NormalizedSource` through `qry_SourcePivot`. RC80 made Source Pivot read `tblNormalizedSource` via `Excel.CurrentWorkbook`; RC86 removed Source Pivot (Claude lineage) | Fixed the Dev build. **This topology change is the one ChatGPT later named the Prod regression (09-02).** |
| 08-20 RC81 | Hidden Source Pivot / Normalized Source value-painting (75 s per column), then full-row WrapText/alignment on hidden sheets (Claude lineage) | RC81/RC86. Dev only. |
| 08-20 RC81 | 50 of 66 false CAT Unknowns: M Tier-1 matcher rejected bare `I/2`, and the bounded matcher did not strip trailing punctuation ("Category I."), in both Python and M (CHATGPT, traced from the XLSM) | RC83/86 gives 33/32/16/16 in Dev. Not checked against real prod STIG data. |
| 08-20 RC81 | "Only 2 of 4 trace columns hidden" was a false defect: the verifier misread an OOXML `<col min=18 max=20 hidden>` span (CHATGPT) | Closed. Needs a span-aware gate (not built). |
| 08-24 RC86 | The standalone verifier still hardcoded `qry_SourcePivot` / 9 bindings, a false FAIL (Claude, pasted) | Fixed in Claude's verifier. |
| 08-24 RC86 | NormalizedSource stalled on the first run and passed on an identical rerun. CHATGPT: "intermittent Excel/PQ runtime stall; root cause not isolated"; proposed one automatic retry for that signature only | Not implemented. |
| 08-24 RC86 | `load_prior_manual_state(baseline_book)` called after the stage workbook was saved, and the result never used, so Manual State was never loaded (CHATGPT) | Not fixed in this chat. |
| 08-24 RC86 | Route Reconciliation (654 rows) loads while Compliance POAM does not. PQ lazy evaluation lets RouteRecon pull only `POAMRowKey` (CHATGPT, reversing its first inference) | n/a |
| 08-24→08-26 RC87–RC89 | Hypotheses tested against Prod Compliance failure, in order:<br>• post-group Manual State join (RC87);<br>• any Manual State read (RC88);<br>• lazy enumeration and generic grouping (RC89: `Table.Buffer` + `GroupKind.Local`);<br>• wide grouped subtables (RC90) (CHATGPT) | All failed in prod. RC90 was never run. On 08-31 ChatGPT said the group-size premise was "largely disproven": RC8 and V25 have the same group sizes (about 24.7 rows per group, max 26, about 122 groups). |
| 09-02 | **Root cause (CHATGPT, from the user's Tests 1/2):**<br>• Primary: V25 downstream queries read the PQ output `tblNormalizedSource` back with `Excel.CurrentWorkbook()`. After `qry_NormalizedSource` refreshes, `qry_CompliancePOAM` cannot materialize. RC8 kept the chain inside the query graph (`qry_RawSource → qry_NormalizedSource → qry_SourcePivot → qry_CompliancePOAM`).<br>• Secondary: V25 Clear uses `DataBodyRange.Delete` on QueryTable-backed tables; RC8 used `ClearContents`.<br>ChatGPT added: "I don't want to overstate the undocumented Excel internals" | **Not confirmed.** No fix was built or tested in this chat. |

## 5. Missteps

**False certainty and wrong fixes**
- 2026-07-18/19 (CODEX RC2). CHATGPT said the CODEX had "Full runnable source", "full visual review completed" and hashes that matched the delivered files. The delivered gate was the old 312-line file; Appendix N's indentation was flattened and would not run. USER caught both.
- 2026-07-19 (RC6 HF1). CHATGPT posted two different "RC6 HF1 root cause confirmed" answers with two different SHA-256s (`300148…`, `371b48…`) for the same request. That left two different files under one version name.
- 2026-07-19 (RC8). CHATGPT said the timeout was "consistent with a hidden Power Query privacy/firewall wait". It moved to single `RefreshAll` and raised the timeout to 300 s. The real stall came later.
- 2026-07-19 (RC8 HF1). CHATGPT then said, firmly: "That repeated collection scan is the blocking call." Wrong. The USER (via another AI) found the PIPE deadlock. CHATGPT: "Your diagnosis is correct."
- 2026-07-21. CHATGPT's first compliance answer put Passed+Low into Baseline and called "Passed + Medium" routable. The USER corrected it: "Have you pulled from other chats, this seems off." CHATGPT: "I misapplied them."

**Architecture flip-flops**
- 2026-08-02 (RC66). CHATGPT rebuilt the tool as fully self-contained (no `File.Contents`). The USER objected, and within the hour CHATGPT gave three positions:
  1. "external workbook should" hold state ("I overcorrected");
  2. "Power Query can carry forward … either … same workbook or a companion workbook. The external workbook is not technically required";
  3. RC69 hybrid.
- 2026-08-20. CHATGPT recommended stripping Application out of the binding sequence as "noise". It reversed after the USER said bindings must keep running.

**Parallel-lineage drift**
- CHATGPT delivered RC66, RC69, RC72 HF1 and RC77 with long PASS gate lists (for example "56 clean-build checks", "bare structured CAT … PASS"). The user was testing a different lineage. None of these was run natively.
- CHATGPT's PASS claims did not carry over. The uploaded RC81 still had the bare-CAT and punctuation defects (68% Unknown).
- Effort was spent re-adding "deferred" features to builds nobody ran.

**Unrepresentative test data**
- 2026-08-20. CHATGPT generated a synthetic 10,923-row mirror pack. It first came with App/DB/PPSM, which the USER removed.
- RC78 on it stalled in NormalizedSource. CHATGPT first read this as "the new bottleneck is the row-normalization layer", then had to say the pack "did not successfully reproduce the original PROD failure mode".
- After that, the "PROD-scale" milestones (RC81, RC86, RC88, RC89: 560/123/97) were all on this synthetic data. In the 08-24 real Prod run Vul was 120 rows.

**Accepting the wrong claim and freezing the wrong architecture**
- 2026-08-20 (RC81). CHATGPT accepted Claude's "actual PROD scale … the exact dataset that failed" and called it a "golden native-build milestone". It was the synthetic pack.
- 2026-08-24. CHATGPT declared:
  - "We have enough production evidence to stop treating FORGE Lite's fundamental runtime architecture as experimental … protected against unnecessary refactoring";
  - "The production-scale performance question … is sufficiently resolved";
  - Source Pivot elimination is "the right architecture", "keep it gone".
- The same day the USER reported Prod Compliance failing. On 09-02 CHATGPT identified exactly that architecture (the `tblNormalizedSource` round-trip) as the primary regression.

**Misread requests and reversed reasoning**
- 2026-08-24. CHATGPT read "sort my STIGs" as Excel row ordering. The RC87 drafts (patch steps 156/157) added "deterministic scanner-Severity sort before POAM ID assignment". The USER corrected it.
- CHATGPT then proposed a separate "Compliance Resolution Layer". The USER pushed back: "another step and another tab?"
- 2026-08-24. CHATGPT first argued that Route Reconciliation loading proves the Compliance M evaluates. It reversed within minutes, citing lazy evaluation.
- 2026-08-24 (RC87). CHATGPT reported a "concrete RC87 bug" (a blank `tblManualState` row defeats the skip), then retracted it ("the actual Manual State join is skipped").

**Four builds in the wrong place**
- 2026-08-24→08-26. Four successive Compliance POAM rewrites (RC87, RC88, RC89, RC90), each sold as the decisive isolation test.
- RC88/RC89 messages asserted "Prod-specific … Excel/Mashup-runtime problem until proven otherwise". Two of the speculations were "constrained PROD Excel" and "tighter on memory".
- CHATGPT on 08-31: "we have been optimizing the wrong part of the problem." The user's Test 2 then failed in **Dev**, which disproves "Prod-specific".
- 2026-08-31. CHATGPT first claimed RC8 used a hidden `pq_CompliancePOAM` landing table, then corrected itself: the final RC8 override was direct Load-To.

**Gates that passed while the product was broken**
- RC88/RC89: the native package gate passed, all 8 bindings were valid, and all compliance gates passed, yet Prod Compliance would not refresh.
- `compliance_poam_direct_normalized_table=true` enforced the root-cause pattern.
- RC81: the gate passed with 50 false CAT Unknowns.
- No gate ever exercised the operator workflow: Clear → save → reopen → refresh Raw → Normalized → Compliance.

**Other inconsistencies**
- CHATGPT's 08-24 freeze specified "seven expected native bindings"; the RC88/89 builds have 8.
- RC66 claimed the Exec Summary was formula-driven from loaded tables; every tested gate through RC89 says `STATIC_ONLY_TEMPORARY`.
- The Vulnerability Repository was "removed from LITE" in ChatGPT's RC69/RC77. It is still in the RC78–RC89 hidden sheets, and on 08-24 CHATGPT accepted it ("Vulnerability carry-forward state (currently repository)").

**Scope drift**
- 2026-07-18. A 144–152-page CODEX with pathways for M365/Power Automate, Power App/Dataverse, AWS GovCloud, eMASS, Power BI and AI Assist. At that point the base `.xlsm` could not bind PQ.
- The test pack first included App/DB/PPSM.
- The mirrored POAM/Baseline schema and the "ComplianceStateKey" were proposed while Compliance POAM could not load in prod.

## 6. Architecture decisions and reversals

- **LITE vs Full (07-18, CHATGPT).**
  - LITE is a "sanctioned operating profile": a current-run workbook whose only retained history is Compliance Baseline.
  - Full FORGE keeps Manual State, history, lifecycle, PPSM, eMASS, DB lanes, baseline deltas and archive.
  - LITE uses Baseline Seed carry-forward (POAMRowKey, then FindingKey) instead of ManualStateKey.
- **Clear vs Sanitize (07-18, CHATGPT).**
  - Clear Current Run preserves Baseline Seed and Compliance Baseline. Sanitize for Production clears both after confirmation. `FORGE_SetupLoadTo` explicitly disabled.
  - Reversal candidate on 08-31/09-02: V25 Clear deletes QueryTable bodies (`DataBodyRange.Delete`). CHATGPT recommends going back to RC8's `ClearContents`.
- **Static fallback (07-18).** Must be `.xlsx` with a STATIC_PREVIEW banner and flags. A failed native build hard-fails, and `--static-fallback` is not used for prod tests.
- **Code delivery (07-19).** The standalone `.py` is authoritative. DOCX appendices are "Verified Source Mirror" only.
- **COM refresh mechanics:**
  1. per-query refresh (RC6);
  2. one `RefreshAll` + `CalculateUntilAsyncQueriesDone` (RC8);
  3. bounded `QueryTable.Refreshing` polling + `FastCombine` (RC10);
  4. explicit synchronous per-table refresh with checkpoints (RC66/RC70 onward).
  - Watchdog: total runtime → inactivity timeout + hard ceiling (RC8 HF1, RC77).
  - Child logs: PIPE → files (RC9).
- **Raw Source.** Source-only literal input path; no `Excel.CurrentWorkbook` mix (RC8).
- **Compliance authority (07-21).** Severity sets the result and route (Low = Passed → Baseline; Medium = Manual and High/Critical = Failed → POAM; Unknown → POAM/review). Raw Result is a cross-check with conflict flags. CAT is extracted independently and drives the SLA only.
- **Routing location.** V25 computes `ExpectedRoute` in Normalized Source and filters POAMs on it. RC8 filtered `Compliance AND Status<>Closed AND Severity<>Low AND not DB/App` (CHATGPT, 08-31).
- **State persistence, in order:**
  1. 07-23: "PQ can read in-workbook input tables; cannot write back".
  2. 08-02 RC66: self-contained `tblBaselineSeed`/`tblManualState`.
  3. 08-02: external state workbook "required".
  4. 08-02: either is fine; the companion is optional.
  5. 08-03 RC69 hybrid: the companion bootstraps a new workbook and PQ reads in-workbook tables.
  6. 08-20: "stop reconsidering the external companion" after the RC76→RC78 cross-run proof.
  7. 08-20: the single-workbook claim restated as "too absolute". The companion matters because Python makes a new workbook each run.
- **State commit timing.** The companion is written only after native certification and from the refreshed `.xlsm` (RC69 design; working in the user's lineage from RC76).
- **Manual State placement:**
  - Full-graph dependency (RC66, ChatGPT);
  - "narrow" `qry_ComplianceResolved` with Source Pivot left state-free (RC77, unrun);
  - post-group join in Compliance POAM (user's RC73–RC86);
  - direct buffered `tblManualState` read, skipped when empty (RC87);
  - **removed from Compliance POAM entirely** (RC88: "Current findings must always load first. State carry-forward can be layered on afterward").
- **Reopened suppression:**
  - RC69 version hung, reverted in RC70.
  - RC72 HF1 / RC77 proposed a buffered small active-key LeftAnti.
  - Still absent in the tested lineage.
- **Vulnerability Repository.** Doctrine: not part of LITE history. Removed in ChatGPT's RC69/RC77, retained in the user's lineage through RC89, and accepted by CHATGPT on 08-24.
- **Executive Summary.**
  - The `qry_ExecutiveSummarySource` binding hung and was left unbound (static Python values).
  - RC66 (ChatGPT) proposed formulas over loaded tables.
  - The tested lineage stayed static.
- **Visuals.**
  - Per-cell painting became a ListObject-bounded bulk-range pass (RC72/RC74).
  - Full visual doctrine applies to operator sheets only. Hidden sheets get widths and trace-hiding only: no wrap/alignment/dropdowns/paint (RC81/RC86).
  - Validation/dropdowns only on true operator inputs (Status, Justification), not on Severity/CAT/SLA (CHATGPT proposal, 08-13).
- **POAM grouping.**
  - Representative-record grouping (RC78).
  - Compliance narrowed before grouping (RC87).
  - `Table.Buffer` + sort + `GroupKind.Local` (RC89).
  - Split representative-row / 4-column aggregate (RC90, shelved).
- **Source Pivot / `Excel.CurrentWorkbook` round-trip (the key reversal).**
  - RC8 chain: `qry_RawSource → qry_NormalizedSource → qry_SourcePivot → qry_CompliancePOAM`, all inside PQ.
  - RC80/81 made `qry_SourcePivot = Excel.CurrentWorkbook(){[Name="tblNormalizedSource"]}` to stop re-evaluation.
  - RC86 dropped Source Pivot; downstream queries read `tblNormalizedSource` directly.
  - CHATGPT 08-24: "keep it gone".
  - CHATGPT 09-02: this round-trip is the primary Prod regression. Recommends `Src = qry_NormalizedSource` for Compliance (keep the worksheet copy for inspection only), knowing it may bring back the re-evaluation cost.
- **Proposed, not built:**
  - Mirrored Compliance POAM/Baseline schema: one resolved compliance-state record, with POAM and Baseline as filtered views, keyed on a stable `ComplianceStateKey`/`BaselineIdentity` (Control + Plugin/rule + scope, no Severity, no volatile output; POAMRowKey kept as the evidence key) (CHATGPT, 08-20).
  - Full CAT candidate harvesting with separate "CAT Evidence Validation" and "Severity/CAT Validation" columns in Normalized Source, with no new tab (CHATGPT, 08-24).

## 7. Open items and the state at the end of the chat (2026-09-02)

**State at the end**
- Dev prebake builds certify natively at the synthetic 10,923-row scale. RC89: 41 queries, 8 valid bindings, 560/123/0/97, Baseline seed 97 read, 97 committed.
- In Prod, Vulnerability POAM refreshes but Compliance POAM does not, after Normalized is refreshed or after Clear → save → reopen (the latter fails in Dev too).
- No V25 build produces a Compliance POAM in Prod. The last one that did, by the user's recollection, is V24.9 Lite RC8.

**CHATGPT's final recommendation**
- Do not test RC90.
- Build an **"RC8-topology / V25-logic hybrid"**:
  - In `qry_CompliancePOAM`, change `Src = Excel.CurrentWorkbook(){[Name="tblNormalizedSource"]}[Content]` to `Src = qry_NormalizedSource`.
  - Keep the V25 CAT harvesting, CAT Source Field/Value, Severity independent of CAT, ExpectedRoute, remediation, representative aggregation and the visible schema.
  - Restore `ClearContents` in place of `DataBodyRange.Delete`.
  - No new tab and no RC8 CAT-from-Severity rollback.
  - If it still fails, restore the full RC8 query-to-query staging boundary.
- Accept a possible slowdown: "correct and reliable beats fast-but-nonfunctional".

**Still-deferred correctness items (CHATGPT's list, 08-20/08-24)**
- Manual State before compliance routing.
- Valid closure → Baseline; invalid closure stays in POAM.
- Reopened Baseline suppression in PQ.
- Stale PASSED cleared on reopen.
- Mirrored schema with a stable key.
- Python↔PQ parity gates.
- Re-adding Manual State carry-forward into Compliance, which RC88 removed.
- The RC86 bug where `load_prior_manual_state` is never used.

**Still-deferred runtime items**
- Bounded VBA refresh (remove `Application.CalculateUntilAsyncQueriesDone`).
- Per-query elapsed-time records with WARN/CRITICAL thresholds.
- A group-integrity check for representative-row aggregation.
- An automatic single retry, only for the silent NormalizedSource timeout.
- One declarative `LITE_OUTPUT_LOADS` contract driving every gate and verifier.
- A span-aware trace-column gate.

**Cleanup**
- Vulnerability Repository vs Manual State.
- A live Executive Summary (its query still hangs; the cause is unknown).
- Replace the misleading pre-refresh baseline metrics with native post-refresh counts. RC88/89 still report a "194" estimate; the 57-vs-30 Python/PQ identity gap was never explained.

**Unverified on real Prod STIG data**
- The CAT distribution and false-Unknown fix (only checked on synthetic data).
- The 10,923-row RC78 grouping fix for Compliance (Vul confirmed only by loading fast).
- Cross-run Baseline continuity with real Prod data.

**Usability**
- The user does not know what Normalized Source and Route Reconciliation are for. Operator documentation of support sheets is missing.

## 8. CODEX and DOCTRINE documents

**What was produced on 07-18/19 (and never revised later in this chat)**
- 07-18. "FORGE CODEX V25.0 RC2" (`FORGE_CODEX_V25_0_RC2_RUN0005_FULL_MASTER_UPDATED.docx`, 126 pages).
  - Added the RUN-0005 findings and a LITE profile.
  - Sections 47 (Native PreBake boundary) and 48 (Static XLSX boundary) got real content.
  - The Defect Register starts with RUN-0005, Baseline Seed loss, false success, incomplete binding and static retry.
  - The prior V24.9 full master was appended as the history and anti-regression base.
- 07-18. Lifecycle rebuild (`…LIFECYCLE_DOCTRINE_FULL_MASTER.docx`, 144 pages). Contents:
  - mission and use cases (AO, ISSM/ISSO, CCB, assessor);
  - capability build-up V1→V25 using "historical eras where exact minor-release evidence was unavailable";
  - historic component registry;
  - functional model;
  - engineering planes, invariants, lessons and anti-regression rules;
  - the Full vs LITE persistence model;
  - layered gates;
  - forecasts and promotion criteria;
  - executable pathways (local Excel/PQ LITE, Full, M365/SharePoint, Power App/Dataverse, AWS GovCloud, app/container/SBOM, DB, eMASS, Power BI, AI Assist/remediation watcher).
- 07-18/19. Canonical consolidation (`…CANONICAL_LIFECYCLE_FULL_MASTER.docx`, 152 pages). Changes, driven by a user-supplied review:
  - **one canonical CODEX**; the separate RUN-0005 and lifecycle masters were superseded;
  - real Heading 1–3 (63/100/16);
  - duplicate K02–K40 and L06–L20 padding removed;
  - Appendix K is a regression template, Appendix L has 5 contracts, Appendices M/N hold the script sources, Appendix O the manifest.
  - Then the source-delivery-corrected version: Appendix N relabeled "Verified Source Mirror", with indentation-loss warnings and reconstruct-and-hash instructions; manifest V3 (gate 573 lines, SHA `c6205793…`).

**CODEX and DOCTRINE: one document or two?**
- The user asked for a "FORGE LITE DOCTRINE" and an "updated Codex".
- ChatGPT never produced a separate DOCTRINE file. LITE doctrine was folded into the single canonical CODEX as an operating-profile section.
- In this chat, "doctrine" means the rule content and "CODEX" means the master document that holds it. They are effectively the same artifact.

**Doctrine referenced later but not written down**
- From 07-21 on, ChatGPT cites an "earlier compliance authority doctrine" and "prior regression tests":
  - Low = Passed / Medium = Manual / High = Failed;
  - CAT I/II/III = 30/90/180;
  - Low + CAT II valid; High + CAT III = 180-day SLA;
  - CAT III before II before I.
- These come from uploaded earlier-chat files, not the V25 RC2 CODEX revision.

**Gaps**
- The CODEX was not updated after 2026-07-19. None of these are in it:
  - the compliance severity/CAT authority clarification and the "Medium + Passed cannot be a thing" cross-check (07-21);
  - the PQ state model (read-only input tables vs outputs; same-workbook vs companion; no write-back);
  - the hybrid companion and commit-after-certification rule;
  - representative-record grouping;
  - Source Pivot elimination and its 09-02 reversal;
  - the hidden-sheet visual doctrine;
  - the single declarative verifier contract;
  - the intermittent-retry policy;
  - Clear semantics (`ClearContents` vs `Delete`);
  - the Defect Register entries for RC6–RC90.
- The CODEX says Clear preserves seed/baseline but does not specify QueryTable-safe clearing. The 09-02 secondary root cause sits in exactly that gap.
- The scripts carry their own doctrine strings that contradict the code, for example "Compliance Baseline is the sole retained historical component" while Vulnerability Repository persists (CHATGPT, 08-13).
- The CODEX's Full-FORGE pathways and forecasts were never revisited after LITE failed in prod.
