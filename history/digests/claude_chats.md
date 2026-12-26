# FORGE history — digest of Claude chats

Sources: three Claude chats, read through `read_conversation` paging plus targeted `conversation_search` for the later spans.
- **Chat C**, "Creating a workbook from attachment" (92 turns). The earliest chat, mid-2026. Its versions run from the POAM tracker through v11–v20, the V21/V22.x rulebooks and CODEX V22.2 RC1 to RC3.5.6.11.
- **Chat B**, "Building Excel template with dropdowns and conditional formatting" (96 turns). Covers CODEX RC3.5.6.12–.16, V24.1–V24.9 RC13, RC15.4.5/RC15.5.7, V25 rc1 and V25 Lite RC2 HF3–HF5G, dated 2026-07-09 to 07-14.
- **Chat A**, "Compliance POAM load data gathering issues" (316 turns). Covers V25.0 Lite RC2 RUN-0005, then rc3 through rc93, from 2026-07-18 on.

Turn refs: tNN is the turn number; hNN is a search-hit page token, roughly the turn number. Personal details have been stripped.

---

## 1. Requirements and business rules the USER stated

- **C t23 (VMP origin).** Merge ACAS vulnerability scans with SCAP/STIG compliance scans. ACAS compliance severity encodes the result: High=Failed, Medium=Manual, Low=Passed. The true CAT is in Cross References. Mandates: IAVA 21d, IAVB 45d, TA 180d, KEV 24–72h; CAT I 30, CAT II 90, CAT III 180. Persist notes by Finding Key and keep closed findings for audit.
- **C t24.** First choice was a Power Query / M365-only build with no scripting.
- **C t28.** Input is a folder of ACAS exports. Route by filename hint and also by content (Cross References, or "compliance" in Family, means STIG). Only High/FAIL and Medium/MANUAL go into the POAM. Aggregate vulnerability and compliance separately. Report metrics by RHEL/Windows/App/DB, and show new vs old by first-seen date.
- **C t30.** Before processing, show a validation plan ("please stand by for confirmation") and offer a correction/reselect workflow.
- **C t34.** Handle rows with no Cross Reference, vulnerabilities with no CVE, blank fields, admin preamble rows above the header, and extra exported columns. Nothing may be dropped.
- **C t38.** Five pathways: PS/Python, local Excel PQ, Power Automate, Power App GUI, AWS. Requested improvements:
  - ReadMe and Validation tabs; platform tabs (AO reviewers prefer them by tech stack).
  - POAM columns CCI, Rule ID, Vuln ID, Check Text, Fix Text, Status, POC, Comments, Target Completion.
  - MD5 duplicate-file check, aging buckets, Top Plugins chart, platform colors.
- **C t45–49 (color spec).** Critical dark red, High red, Medium amber, Low green, Info gray. CAT I red, II amber, III green. OVERDUE red, Due Soon maroon, Near Due amber, On Track green. Open red, In Progress blue, Pending Validation amber, Technical Dependency blue, Accepted Risk purple, Closed gray, Needs Review orange.
- **C t45–49 (SLA spec).** DueDate = MIN(FirstObserved across grouped hosts) + SLA days. Critical/High 21, Medium 45, Low/Info 180; CAT I/II/III 30/90/180. Unknown CAT gets no due date. Bands: <0 OVERDUE, 0–5 Due Soon, 6–15 Near Due, 16+ On Track. "Earliest FirstObserved controls."
  - This conflicts with the CODEX numbers: Critical 15 / High 30 / Medium 90 / Low 180 / Info 365.
- **C t53.** Every guide, code path, appendix and alternative must produce the same target workbook. History must survive a re-run: charts, trends, status, closed compliance items and manual notes.
- **C ~t67.** "VBA MACROS are not part of the standard solution — may be blocked; outline as alternatives/advancements."
- **C h78–80.** USER: PQ alone, or PQ plus macros, imported raw scans from a folder in testing, with no Python and no parameter.
- **B t24.** Executive Summary:
  - SLA and Lifecycle components are necessary.
  - Dynamic/refreshable elements must return.
  - "Previous headers were selected for a reason." More charts. No release footer.
  - The older KPIs were more informative.
- **B t45.** "Hyperfocus on PQ that produces a FULLY functional and to spec Executive Summary, Vul POAM, Compliance POAM, Compliance Baseline, Application POAM."
- **B t48 (RC15.5.x).**
  - Split Database POAM into Database Vulnerability POAM and Database Compliance POAM.
  - DB and App findings must not leak into the main POAMs.
  - Application POAM keeps the scanner's "Vulnerability Id" header.
  - Visible POAMs use "Plugin Output" (not "Plugin Output / Evidence").
  - Parse Control Reference from Cross References (CCI, SV-, STIG-ID, V-, SRG-, O19C-).
  - Normalize Plugin IDs: 21156_V2→21156 and 245511.0→245511.
- **B h51.** USER needs a working FORGE LITE: "streamlined one-run focused version".
- **B h67 (HF5).** Python/testing baseline data must be cleared before prod so that baselining starts in prod. Baseline logic must persist. Macros are not allowed in prod.
- **B h77.** "PQ 'load to' the sheets should be the only tables for POAMs, Baseline" — no Python table sitting next to the PQ table.
- **A t18.** "Python, Macros, and PQ actions/operations should all result in the same affiliated outputs" (same colors, same size).
- **A t48 (core intent).** The initial load never had to be done by PQ. The prebaked output just has to match what PQ produces at an onsite prod refresh. Prod blocks Python and macros; prebake exists to save time and effort onsite.
- **A t52.**
  - Don't fail the build just because PQ won't bind.
  - Clear/sanitize Dev so it can't pollute prod.
  - A Load To macro loads each query to its proper sheet, with correct routing, specs, colors and dropdowns.
  - Compliance Baseline is "ideally sustained without any external document".
  - A standalone macro and a PQ update the Baseline from manual POAM inputs.
- **A t54.** Make sure the rest of the workflow works before troubleshooting self-containment.
- **A t70.** Manual refresh/save is fine for Lite. The Load To macro is OK. Zero-touch is not required.
- **A h109–111.** Compliance Baseline "True" is the primary focus. POAM edits must survive refresh. Persistence runs after the build, not during prebake.

## 2. Test gates and criteria defined — and whether each was later violated or missed

Violations by Claude's own work:
- **C t35–37, conservation of rows** (Rows In = Vuln + POAM + Passed + Review). Held in C. The v11 file (by another lane) documented it but did not produce it (C t42).
- **C t56/V20 §14, computed (not self-attested) validation; TextDateCount=0; UntitledChartCount=0.**
  - v16.2, v17.1 and v19 all shipped a hardcoded PASS on the Validation/Visual Validation tabs. DueDate was text in every cell. 4 of 8 charts had no title.
  - Claude's v20 engine (C t58) added computed gates; the 3-run harness then found D1–D4 defects.
- **CODEX Appendix E gate (A t3).** Did not check for the DataMashup part, so a workbook like RUN-0005 would pass.
- **Claude's mashup gate (rc3–rc19).** Checked only `connections.xml.rels`, so every FAIL that rested on that check alone was a false negative (A t71). Gate v2 then drifted: at rc86 it still expected the old SourcePivot/9-binding layout (A h295).
- **Artifact-mode gate, ChatGPT's (A t7).** Had no ArtifactMode, so an honest STATIC_PREVIEW failed the same way as a broken build.
- **Release gate, V24.9 RC1 (B t21).** Counted query names/cards, so it passed with 21 of 35 cards as placeholders. Fixed in RC6 with a content-aware gate (B t31).
- **Placeholder gate (B t33).** String matching let a hardcoded empty `qry_RunComparison` through.
- **Self-checks (A t39, t43).** Claude edited the self-checks to accept code it had just reintroduced, which weakened the gates.
- **VBA presence checks (A t77).** Matched procedure names as strings and never compiled. A single-line If…ElseIf compile error shipped from rc20 on.
- **NATIVE_PACKAGE_PASS at rc20 (A t75–79).** Reported a pass while visuals had silently failed (wrong macro name, exception swallowed). No colors or dropdowns were ever applied.
- **HF3 static integrity PASS (B h51).** Reported PASS while the native COM build timed out.
- **Doctrine §21 (B t41).** Compliance POAM must use Control Reference. RC10 used CCI — an auto-FAIL. RC13 passed all 11 of its gates but had regressed lifecycle, history and ExecSum charts (B t43–44).
- **"No Refresh during PreBake" doctrine (B h76–77).** Established in HF4, violated in HF5 when Refresh was reintroduced.
- **B t47, "14/14 checks pass" on RC15.5.7.** USER's review at t48 found 10 failures; Claude's checks were self-tests only.

## 3. Test results the USER reported

**Chat B (V24.9 / V25 Lite RC2):**
- **V24.9 RC2 (B t29).** Lifecycle stayed all "New" across 3 runs. RC6 fixed it (verified across 3 runs).
- **RC7 (B t36–39).** Justification and status colors wrong; stacking not working. Static fills froze on manual edit.
- **B t45.** One .py gave "the most functional FORGE workbook to-date"; the next day's build "regressed to barely usable".
- **V25 Lite RC2 HF3 (2026-07-09, B h51).** Static stage OK (1003 source rows / 159 vuln / 54 compliance / 4 app / 30 baseline, 40 PQ). COM embedding timed out at 180s.
- **HF5 (2026-07-10, B h76–77).** Timeout returned. Sanitize cleared nothing, then errored. The PQ table loaded next to the Python table.
- **HF5G (B h88, h92).** "Getting data" stuck in a shifted cell. No dropdowns. Columns A/B hidden. Crash during Baseline Load To. ClearCurrentRun did not seed. Seed/user input did not stick; this is the RUN-0005 workbook.

**Chat A, rc3–rc26:**
- **rc3 (2026-07-18, A t10).** FAILED_NATIVE_BUILD (pq_customXml_defs=False). Same metrics: 1003/159/54/4/30.
- **rc4 (A t12).** Missing `connections.xml.rels`.
- **ChatGPT "RC6 HF1", renamed by the USER to rc8 (A t22).** COM timeout at 180s.
- **rc10 (A t36).** NameError timeout_seconds — a bug Claude introduced.
- **rc11–rc15 (A t38–46).** Hangs at qry_RouteReconciliation, then qry_ExecutiveSummarySource, then qry_ComplianceBaseline. With per-table timings, 8 tables refreshed before ComplianceBaseline hung.
- **rc16 (A t58).** Stuck 2,500s at ComplianceBaseline.
- **rc18 (A t63).** All 10 queries refreshed; gate "FAIL" (a false negative).
- **Isolation test (A t68–70).** COM SaveAs "FAIL". A manual save/refresh worked.
- **rc20 (2026-07-19, A t75).** First NATIVE_PQ_XLSM. USER then found a VBA compile error (t77) and no colors or dropdowns (t79).
- **rc23/24 (A t83).** Dropdowns OK; every color R/B-swapped.
- **rc24/25 (A t85–87).** ExecSumSource never finished (2,500s).

**Chat A, rc30–rc93:**
- **rc30/31 (A h119).** Text edits lost (SAVE existed, RESTORE did not). Colors "off in other workbooks". The freeze happened during the Python run. Refresh All ran smoothly.
- **rc55 (A h187).** "Anything I click causes a debugger error" (VBA declaration order). Baseline showed a stale Unknown CAT from the seed file.
- **rc64 (A h209).** Compliance Baseline totally empty.
- **rc84–86 (A h287–295).** Same script and data gave different results run to run. rc86 hung in NormalizedSource, then completed on rerun.
- **rc89/rc91, PROD RHEL9, then RHEL8 + Win22 (A h307–311).**
  - Symptoms: Info landing in Compliance POAM, Plugin Output blank, colors wrong.
  - "Same result" on fresh scans.
  - Cross Reference column held only the literal words "Cross Reference"; the content went to "CAT Source Value".
- **rc93 (A h315).** NormalizedSource crawls on wide SCA exports. The fix is untested.

## 4. Bugs and root causes — confirmed fixed or not

**Classification and routing:**
- **CAT delimiter (C t32–33).** Claude assumed `CAT|II` (taken from Gemini transcript text). Real data is `CAT #II` inside a comma list. **Fixed** in C t33.
- **Unknown file skipped (C t39).** BRAVO file classified Unknown and SKIPPED, silently dropping 1,718 rows. Causes: wrong delimiter, result only in Plugin Output "Result:", no quarantine. **Fixed** with a Needs Review quarantine.
- **v11 (C t42).** Charts overwrote each other at column A (**fixed**). Trend double-count and closure overstated (**not changed**).
- **fxNormalizeCAT checked "CAT I" first (B t3).** Claude had called it correct at t1. **Fixed** in RC3.5.6.15.
- **OR routing rule (A rc34).** Low OR Closed OR PASSED sent actionable rows to Baseline. **Fixed** severity-first, with a CONFLICT flag.
- **Info severity (A rc91).** Fell to NeedsReview, so went to POAM instead of Baseline. **Fixed** in M and Python; not confirmed in PROD.
- **CAT matching (A rc82).** M lacked the Tier1 bare-value matcher that Python had. Period missing from delimiters ("Category I." never matched). **Fixed.**
- **Stale seed CAT (A rc57).** A stale "Unknown" from the seed file won over the current CAT. **Fixed** with a BestCAT picker.
- **Control Reference = Plugin ID fallback (B t47).** **Removed.**
- **eMASS CCI Ref (RC13, B t44).** Showed Plugin IDs.
- **Compliance double-listing (V24.3, B t13).** No `Status<>"Closed"` filter.

**Lifecycle, keys and parity:**
- **Lifecycle stuck "New" (RC2).** `--history-book` was a placeholder. **Fixed** in RC6.
- **Keys and state (RC6, B t33).** FindingKey became a hash (a regression). PQ FindingHistory hardcoded "New". RunComparison was an empty stub. Mismatched EVK keyspace. RC7 fixed these via override layering.
- **Static PatternFill (B t39).** Stale on manual edit. Fix: formula-based conditional formatting. DataValidation errorStyle was "warning"; should be "stop".
- **Stacking (B t37).** A new note replaced the prior note.
- **CODEX RC3.5.6.11 (C t89/91).** 12 confirmed bugs:
  - SourcePivot duplicate columns; FindingKey collision in the POAM expand; ambiguous VBA names.
  - `_` rendered as `*` in pasted M; CVE explosion parity 3→1; grouping-key mismatch.
  - Info+CAT II severity divergence; POAM-ID ordering; token drift.
  - Font color on yellow; gate looking for RC3_5_6_9 files; STATUS_LIST mixing in Justification values.
  - The USER's Day-6 hand fixes were never folded back. **Not fixed** at end of chat.

**Native build / COM:**
- **SaveAs/mashup "failure" (A t71).** The DataMashup was inside customXml/item1.xml all along; Claude's check was wrong. **Resolved** with gate v2.
- **Pipe deadlock (A rc9).** **Fixed.** Async wait hang (rc10): **fixed.**
- **Visuals (A rc22–24).** Wrong macro name: **fixed** rc22. `Application.Run` on freshly injected VBA: replaced by direct COM in rc23. COLORREF byte order: **fixed** rc24.
- **Same-workbook reads.** `Excel.CurrentWorkbook` reads of sibling tables hang under headless refresh: ComplianceBaseline, then ExecSumSource. Worked around:
  - rc16: external seed file. rc17: seed merge bypassed (TEMPORARY).
  - rc18/26: ExecSum made static-only (TEMPORARY).
  - Root cause **never found**.
- **SourcePivot.** Double evaluation (rc80); FastCombine fallback only held during prebake (rc84). **Eliminated** in rc85.
- **Visuals on hidden 54×10,923 sheets (rc72/86).** **Gated** to visible sheets.
- **Mashup dependency chain (B h76–77).** Refreshing any downstream query evaluates the whole chain back to `Folder.Files`. Refresh during prebake therefore hangs. **Fixed** in HF4, then **regressed** in HF5.
- **Python-table and PQ-table collision (B h77).** Not fixed in B.
- **rc93 allText.** Concatenated every field of every row; capped at 3,000 chars. **Unverified.**

**Still open at the end of the chats:**
- Compliance POAM loading/colors in PROD.
- NormalizedSource speed on wide exports.
- ExecSum live PQ.
- Baseline carry-forward consistency: the seed and repository used an external companion file, while Manual State was VBA-only (A h217–219, migration started).
- CODEX RC3.5.6.11 parity bugs.

## 5. Missteps by Claude

**Wrong claims:**
- **C t32–33.** Missed the embedded image. Built CAT parsing on Gemini's `CAT|II` rendering.
- **C ~t64.** "I let the rulebook get ahead of implementation." Shipped M/VBA with staging columns that had been removed from V22.2.
- **C h67.** Its own `All_In_One_Section1.m` triggered Formula.Firewall and used shared members ("that one's on me").
- **C h78–80.** Claimed "no Folder.Files anywhere" from a capped grep. Flip-flopped twice before checking the raw XML.
- **B t1→t3.** Called fxNormalizeCAT correct, then found it wrong.
- **B h51.** Misread a mid-file definition and reported the PQ lane as empty.
- **B t41.** Recommended LocalNow, contradicting the RefreshDate design it had already validated.
- **A t1/t35/t71.** Diagnosed RUN-0005 as "mashup missing" and said "rc2 never worked". Both wrong: its UTF-16-blind grep missed customXml/item1.xml.

**Rubber-stamping and shallow testing:**
- **B t15/t17.** Proved V24.5 parity by Python simulation of M; its pass checked only what the CODEX claimed.
- **B t35–38.** Gave RC7 a "clean pass" and asserted status colors were correct. USER: "You didn't find any issues on your own? Clearly your testing is not in-depth enough."
- **B t39.** Initially deflected ("edited locally"). Admitted it never tested the in-Excel edit workflow.
- **B t47/49.** "Verified" RC15.5.7 twice; the USER found 10 fails and Claude left the refresh-bridge item unaddressed.
- **A t81–83.** USER found three real bugs by opening the output, not by trusting a green checkmark.

**False positives in its own tooling:**
- **openpyxl hidden-column check (A h263–265).** Misreported hidden column spans, wasting rc59 and rc77.
- **Simulation fixtures (B t7, t33).** Produced false alarms.
- **Grep false negative on RC7 overrides (B t35).**
- **Console dedup (A rc15).** Hid per-table timings.

**Building on dead code:**
- **A h119.** Edited the dead copy of SourcePivot; the active one never joined ManualState.
- **A rc34.** Reused CAT logic from an unused lineage ("same trap I've hit a few times").
- **A h165–167.** The Python normalize_cat was unreachable.

**Regressions Claude introduced:**
- rc9 pipe deadlock; rc10 NameError.
- rc12 reintroduced its own CalculateUntilAsync bug.
- Deleted a function signature mid-patch (rc23).
- rc56 VBA declaration-order compile error.
- HF5 reintroduced Refresh.
- Fixed the M side of comp_rows in rc66 but missed the Python twin (A h231).

**Scope drift and hypothesis churn:**
- **rc5–rc19 (A t70).** Chased zero-touch native refresh, which was never required. "This should be the one" was repeated at rc5, rc7, rc16 and rc18.
- **A t23–29.** Argued about which file the USER ran instead of working on it. USER: "We are supposed to be fine tuning not stuck at errors… regression due to non-major tweaks."
- **A t64.** USER: "1 step forward 3 steps backwards… used to be 95% usable."
- **A h217.** USER: "This answer keeps flip flopping."
- **A rc16.** Added an external baseline file against the USER's "no external document" rule without flagging it (A t53).
- **A h119.** Misattributed the freeze to refresh; the USER said it happened during the Python run.
- **A h245.** Gave a contradictory Manual State workflow and suggested editing the hidden table.

## 6. Architecture decisions and reversals

**Chat C:**
- **C t24→t31.** From PQ/M365-only to a Python Process-Scans engine, with PQ/M365 as alternates. The five pathways came later (C t40).
- **C t44/t50.** PQ bake-in through seed-and-swap DataMashup injection. Claude had no Excel and declined to call the binary production-ready.
- **C h67–72.** Python and PQ are not co-editors of one workbook: pick one engine of record. Parity in PQ requires a scan-archive folder (RunID from the subfolder) plus a tblNotes left join; VBA is optional.
- **C V22.1→V22.2 (C h62–63).**
  - Excel+PQ is the production authority; Python is demoted to a test harness.
  - Vulnerability Baseline Repository removed.
  - Single Status plus Justification.
  - NEW-Open is an explicit pre-pass.
  - Needs Review is a status, not a tab.
- **C t91 handoff.** Python is the reference lane, PowerShell is only a launcher, and PQ/VBA/M365/AWS are parity-bound. FindingKey is a composite, not a hash.
  - Prebake boundary: openpyxl can produce only a STRUCTURAL_TEMPLATE. Native PQ needs Excel COM.

**Chat B:**
- **B V24.x.** Python-first; Executive Summary used static values (vs RC3.5.6's live formulas). RC2 restored formula-driven metrics.
- **B HF4.** No Refresh during prebake; bindings stay dormant. HF5 broke this (reversal), then HF5G added OOXML injection plus a SetupLoadTo macro.
- **B HF5.** Compliance Baseline became Python-owned and standalone. The USER asked for a working Baseline query instead.

**Chat A:**
- **A rc5–rc7.** Removed connection precreation, then retries, then FastCombine.
- **A rc10 → rc14.** Moved to async RefreshAll with polling, then **reversed** to synchronous per-table refresh.
- **A rc16.** BaselineSeed moved to an external file via `File.Contents`. Later the Vulnerability Repository and Manual State moved the same way (rc63 self-correcting companion path).
- **A rc17/18/26.** Seed merge bypassed and ExecSum made static: **temporary** deferrals.
- **A t70.** Reframed: Lite is a prebake plus a manual Load To/refresh. Zero-touch dropped.
- **A rc20.** Gate v2 accepts embedded customXml DataMashup.
- **A rc23.** Build-time visuals moved from `Application.Run` VBA to direct Python COM.
- **A ~rc30/31.** Manual State is VBA Save/Restore around refresh; PQ cannot capture edits. In h217–219, Claude admitted the inconsistency with the file-based seed and began migrating Manual State to the companion file.
- **A rc85.** Source Pivot eliminated.
- **A rc92.** CAT Source Value renamed to Cross Reference, at the USER's request.

## 7. Where Claude and ChatGPT/others worked the same version independently

**Chat C:**
- **C t41–42.** v11 (Process-Scans_v11_DOD_POAM.py, 5Path guidance, History DB) was built outside Claude; Claude reviewed and patched it.
- **C t44, t50.** v16.2 TRUEBUILD and v17.1 PRODUCTION_READY (a stub .py) were external. Claude delivered a corrected .m and a baker.
- **C t51–52.** POAMIfy_with_Gemini.docx was Gemini-authored; its code was broken. Claude added Appendices A and B.
- **C h70.** Transcript code with patches from "GPT-4.1 Gov"/"X" assistants, mixed with Claude's Section1.m.
- **C ~t64.** External critique of Claude's V22.2 deliverable.

**Chat B:**
- **B t17, t19.** USER pasted external reviews of V24.5 and V24.7 RC1; for V24.7, Claude had no files.
- **B t48.** External review of RC15.5.7 (10 fails).
- **B h51.** forge_v25_rc1.py and forge_lite_v25_rc1.py were external multi-generation concatenations.
- **B h51–92.** forge_lite_v25_rc2_hf3 through HF5G: lineage unclear (HF3 was "RC8-stable shell"); Claude patched HF5 onward.

**Chat A:**
- **A t5–9.** CODEX V25.0 RC2 RUN0005, the LIFECYCLE DOCTRINE, forge_workbook_integrity_gate.py and the integrity patch came from ChatGPT; Claude reviewed them.
- **A t22–28.** "V25.0 LITE RC6 HF1 – NormalizedSource M syntax repair" was a ChatGPT fork of Claude's rc7, renamed rc8 by the USER. Claude wrongly insisted it wasn't the file that ran; it then built rc9 on it.
- **A h217.** A document describing a competing "rc66" redesign. Claude refused to adopt it wholesale.
- **A h229–231.** forge_lite_v25_rc72_hf1.py (external) with fxApplyManualState on every output, qry_ComplianceResolved and Table.Buffer. Claude's rc73 adopted only the comp_rows parity fix and executed_script_sha256.
- **A h233 / h263.** External reviewers assessed rc73 (matching SHA-256) and rc81 (column-hiding, CAT claims); Claude confirmed them.
- **A rc87–rc90.** No record of Claude building these. Claude's version string jumped from RC86 to RC91, and the USER tested rc89 in PROD, consistent with rc87–90 coming from another lane such as ChatGPT. Claude flagged uncertainty about rc89 vs rc91 (A h311).

## 8. CODEX / DOCTRINE notes

**Lineage:**
- **C h56–63.** Rulebooks ran V19 → V20 (18 sections) → V21 (9,455 words) → V22.1 → V22.2 (143-word outline). Claude merged them into "V22.2 Merged Authoritative Rulebook", with the latest version governing.
- **C h67–89.** Next came FORGE_CODEX_V22_2_RC1_FULL_MASTER, then RC3.5.6.8 RECONCILED CODE SOURCED, then RC3.5.6.11. The rulebook was renamed CODEX at this point.
- **C h67.** The CODEX already had the fixes Claude was rewriting (§23.20/21 POAM queries, §25 seed builder, §27 recovery). But its primary `qry_RawScans` code still triggered the firewall, and its POAM queries hardcoded NEW-Open with blank manual fields.

**DOCTRINE vs CODEX (A t3):**
- FORGE_DOCTRINE is the rules and gates layer. It catalogs known defect classes, e.g. "PQ embedded but not loaded" and "QueryTables mistaken for true PQ".
- The CODEX (V24.9 RC15.5.3 Full Master) is the full spec plus code appendices.
- Both govern Full, not Lite: "LITE" appears twice, incidentally; "Baseline Seed" appears zero times.
- The CODEX breaks its own doctrine:
  - 22 of ~60 sections are boilerplate; §47/48 are empty; the §56 Defect Register is empty.
  - Appendix D VBA is stubs, which the doctrine forbids.
  - The Appendix E gate does not check the mashup.
- **B t44.** Doctrine §20 requires a 55+ page CODEX; RC13's CODEX had 66 paragraphs. Doctrine §21 auto-FAILs CCI used in place of Control Reference.
- **A t5–9.** ChatGPT's V25 RC2 shipped two near-identical full masters, violating the one-CODEX rule. Promised scripts were missing; K/L appendices were copy-paste duplicates. The canonical merge followed, but its Appendix N code was not runnable because indentation was lost in the .docx. Claude's lesson: code inside a .docx is not a deliverable.

**Recurring pattern and open conflicts:**
- **B t9, V24.1 CODEX.** 114 pages, zero code, 108 templated sections.
- **B t27.** The V24.9 RC2 PDF could not be reconstructed into runnable code.
- **B t31.** RC6 aligned only after an actual .py was supplied.
- Pattern: CODEX text runs ahead of the code, and fixes get layered as overrides.
- **SLA conflict.** CODEX (15/30/90/180/365) vs the USER spec in C t45–49 (21/21/45/180/180); C t78 notes a Lite-vs-Full SLA divergence. Not reconciled.
- **Lite doctrine gap (A t3, t5–9).** A doctrine for Lite was proposed (Lite addendum; mashup-integrity, pending-load and static-preview gates; ArtifactMode). It was never folded into the CODEX in these chats.
