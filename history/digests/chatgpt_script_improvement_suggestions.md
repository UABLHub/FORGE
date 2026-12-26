# Digest — ChatGPT chat "Script Improvement Suggestions" (2026-06-03 → 2026-06-15)

Source: `/home/claude/forge/history/chatgpt/script_improvement_suggestions/transcript.md` (49,629 lines, 279 user turns). All user turns were read in full; assistant turns were read in full where short, and as first/last ~40/25 lines plus keyword-matched lines where long. Long code blocks were skimmed (first/last lines only). Attached documents in `files/` were not digested (they are only listed here).

Version arc in this chat: Process-Scans.py v1 → toolkit v4…v17.2 (06-04/05) → v18 Deep Dive → v19 RC1 → v20 (Excel-only bake kit + Python-first) → V21 rulebook → V22 / V22.1 / V22.2 → solution named FORGE, master doc named CODEX (06-09) → CODEX V22.2 RC1/RC2 → FORGE_lite RC1–RC3 (06-09 → 06-12) → CODEX RC3–RC3.3 (06-13) → full local Python FORGE RC3.3–RC3.5.4 (06-13/14) → RC3.5.5 requested 06-15 (no assistant reply recorded).

Labels: USER = the human. CHATGPT = assistant. EXT = review text the USER pasted in from another AI tool (Claude/Gemini-style; the source is not stated in the chat).

---

## 1. Requirements and business rules the USER stated

**Platform, prod constraints, pathways**
- 06-03: "Python access is not a certainty in every real world instance". USER asked for an Excel M query approach, or another "super local non admin privileges" approach on a Windows desktop.
- 06-03/04: USER wanted 5 pathways: PS/Python, Local Excel MQuery, M365 Power Automate, M365 full Power App with GUI, and AWS-centric. Reminder: "dont forget about the additional Power App and AWS elements".
- 06-04: USER wanted rollback: "I should be able to delete a run/group of data in case it was a fail… it should not polute my data, histric info, graphs". Also asked for the PS file to run the PY, and the actual copy-paste MQuery code.
- 06-05 00:27: "ensure new folder paths and pre configs are not needed" between test kits, so the user can re-test with the same folder setup.
- 06-05 09:35: Python and Power Query must be "used interchangeably". Power Query should be "pre-baked into the workbook" even when Python runs first, because Python may run on one system and PQ on another. The ReadMe must give the folder/config details for each.
- 06-05 10:17: v15 tools are "for Python capable builds". Only the Pathway book should describe the standalone build. USER separately wanted "a brand new standalone excel pathway pre built for testing today".
- 06-05 10:30: "Level 2 is ideal but if you cant then do level 1" (Level 2 = queries already embedded in the workbook).
- 06-05 12:01: "I want a truebuild… a lot of work downloading these things and transferring them to other prod areas."
- 06-05 22:48: "the solution must be functional and useable". ChatGPT was to act as a Data Science Developer with ISSM experience and show its work. The same depth applies to the Python-Hybrid toolkit, the Standalone Excel workbook and the 5 Pathways playbook.
- 06-06 13:15: the same output tabs, format and capability must be reached "no matter the method used".
- 06-06 21:53: "For Production testing the Priority is actually Creating the Workbook in Excel Only". USER asked for a bake/seed PY plus a PS wrapper.
- 06-06 22:20: USER has no Excel and no Google Sheets on the test machine, and no Google Sheets at the prod site.
- 06-07 11:32: immediate prod use is standalone Excel. Macros, Python and admin rights/tools are "not currently available", but must still be covered "in grand scheme" in appendices with detailed code.
- 06-07 13:29: "Python first is only for non prod development and building… Standalone is primary production use solution." Python must build the same assets and results as Excel/MQuery-only.
- 06-07 13:19: hardware/software/PPS baselining and non-export ingestion (AWS, CloudTrail) belong to "Solution 2 version 00". Current work is "solution 1 version 21". Live row "teleporting" must be covered in appendices (macros and running scripts).
- 06-07 13:59: "Want to get it right enough in testing before having to recreate all these materials excessively." USER asked for the seed/prebake tool.
- 06-08 12:59: the seed should be an updated version of the bake python. "I want to have a python prebuild the full workbook code and tabs conditional formatting included… then I just have to point to proper folders/files and run."
- 06-09 11:29: "I dont want to wait until full production release… build a FORGE_lite": "A direct point from excel power query to the scan folder" → Source Pivot, Vulnerability POAM, Compliance POAM. It keeps all presentation, filter and organization logic.
- 06-12 05:44: "Macros has proved to be just a future path but a viable additive… potential for it to be an Alternative." USER asked for Option A (PQ only), Option B (PQ primary + macros), Option C (macros only), and asked whether an Option D was needed.
- 06-12 06:14: Lite should include manual state/history and the compliance baseline by default, but "optional logically": if they are deleted, the rest still works.
- 06-12 06:47: "I can run Powershell on prod without admin rights but not python." Standalone queries go in a zip. The all-in-one query TXT stands alone.
- 06-13 13:48: Python+PS and PQ-only are not separate pathways: "Its really One Excel Pathway 4 operating models… all 4 pathways working interchangeably… landing at the same results". 06-13 13:53: "powershell is enablement".
- 06-13 13:53: the AI component must be highlighted as a future solution component.
- 06-13 13:38: future items to keep (USER text): daily/check-on-open remediation watcher, offline remediation feed import, full Compliance Baseline Repository, PPSM authorization baseline, Executive Dashboard, Risk Registry, eMASS template binding.

**Routing, compliance logic, CAT and severity**
- 06-05 00:27: separate Vuln and Compliance POAM/Tracker tabs.
- 06-05 00:27: "For Compliance scans… Mediums will carry over from SCAP scan to SCAP scan because they are Manual Checks/Warnings". Their status and notes "need to carry over from tracker to tracker."
- 06-05 01:08: SLAs follow DoD/DoW standards with red/green/yellow flags. Future-proof for application, container/registry and other SCAP/STIG benchmarks. Track unique instances.
- 06-05 04:29: "SLAs and Due Date should be based on first observed dates."
- 06-07 10:49: PASSED evidence belongs in the Compliance Baseline Repository, formatted like the POAM rows. USER asked whether the status should simply be Open/Closed, and "if we are building a baseline repository what is closed?"
- 06-07 11:03: "Dont think 2 consective absences should require closure. Maybe 10 consecutive but not sure why thats needed at all."
- 06-07 12:04: "technical dependency is a disposition."
- 06-07 12:54: the Vulnerability POAM gets no new statuses beyond adding NEW-Open. Compliance statuses: NEW-Open, Open, Closed, In Progress, Pending Validation, Reopened, Needs Review, Active. New column **Justification**: Remediated, Accepted Risk, False Positive, Not Applicable, Superseded, Technical Dependency.
- 06-07 13:50: USER asked "why is there an active status in compliance poam?" Active was then removed.
- 06-07 15:07: Compliance keeps Plugin ID for backtracking. USER asked whether Plugin Output = Result and whether Synopsis = Rule ID. USER still needs STIG ID, Rule ID, CCI, CAT, Result and Remediation Steps.
- 06-08 09:55: STIG ID/Rule ID/CCI stacked in one column. "Severity (Result)" pairing. "Host (IP)" pairing. "Distinct count should not be on POAM tracker that is more for Pivot tables."
- 06-08 10:01: "CAT and SEVERITY are 2 different columns." Remove the New Milestone/Update and New Admin Comment/Evidence staging columns. Plugin Output can be renamed for other scanners later.
- 06-08 10:03: "for compliance severity and result will always be aligned… CAT is stand alone column."
- 06-08 11:45: "milestone and admin evidence should be manual inputs and I dont remember removing them from POAM". Only the "new" staging columns were to go.
- 06-11 10:12: if Plugin Output differs per host, "the IP/Host Name Must be added in the cell over the affiliated system… OR the different plugin output gets a different row". No "see Source Pivot" note. USER suspects missing compliance remediation and Family are export-field-selection issues.
- 06-13 15:02: "one CVE/STIG ID per row unless Plugin output differs".
- 06-13 07:05 (Lite Day 4): reachability should be a row flag or exclamation, not a column. USER proposed auto-checking credential plugins 278901, 102094, 110723, 110385, 60119 and 11936.
- 06-13 07:23: .xlsx/.xlsm ingestion "should be widespread". App scan mapping must be flexible beyond the Inspector sample (ACAS web app/DAST, other scanners). Add scanner and scan type columns.
- 06-13 07:43: Application POAM column list (POAM ID, Scanner, Scan Type, Application, Host(IP)/Asset, Plugin ID, Finding Title, Finding Identifier, Severity, Status, Source Status, Component, Remediation, Evidence, Due Date, SLA Status, Assigned To, Target/Actual Completion, Last Modified, Milestones & Updates, Admin Comments & Evidence). "The headers shouldnt have '/'". The expanded detail goes in the pivot.
- 06-12 06:28: application POAM from Inspector CSV fields plus the manual input fields. Build a PPSM tab as a pivot from the port-scan CSV (no PPSM baseline exists yet).
- 06-12 06:14: AWS Inspector and ACAS port-scan files will be in ScanFolder that day. USER asked what FORGE should do with them.

**POAM columns, IDs, manual state, persistence**
- 06-05 00:27: manual input fields: Assigned To, Planned Action, Latest Update, Last Modified. Status dropdown includes Technical Dependency and Accepted Risk.
- 06-05 01:53: tab order Dashboard, Vul tracker, Compliance tracker, ReadMe (explaining every tab and column), All Vuls, All Compliance, Trend Summary, Import History, Ingest Manifest, then the rest. Hosts grouped comma-separated in one cell. The tracker needs no First/Last Observed or Days Open. No Risk Accepted column (it is a Status). Add Actual Completion Date. Include Description, Plugin Output and remediation steps from the scan.
- 06-05 02:37: replace FindingKey with a 7-character POAM ID on the tracker. FindingKey stays the true history key. Column order: POAM ID, Plugin ID, CVE/CCI, Synopsis, Plugin Output, Severity, CAT (compliance only), RemediationSteps, AssignedTo, Status, PlannedAction, Hosts, TargetCompletion, LatestUpdate, LastModified, DueDate, SLAStatus, ActualCompletionDate, Comments. All tabs show unique instances with IPs/hosts grouped.
- 06-05 03:12: POAM ID becomes VUL00n / COMP00n by tracker order. The Vul tracker has no CAT column. Rename the tabs "Vulnerability POAM" / "Compliance POAM" ("more suitable for DOD/DOW").
- 06-05 09:35: remove the Latest Update column. Planned Action → "Milestones and Updates". Comments → "Admin Comments/Evidence". New input should stack on top of old input with an automatic date.
- 06-05 10:03: admins may add comments before the next run, so they must stack newest-first with a date.
- 06-07 10:49: Actual Completion Date and Last Modified are real dates.
- 06-07 13:29/13:32: NEW-Open uses the same fill as Open with a yellow font, displayed as "NEW-Open" (or "Open (NEW)").
- 06-14 16:04: "Why am I selecting run ID and output names? They should be defaulted on the back end." Add checks for existing RunIDs and outputs. Names partly random from EST date/time, scanned files and letters.
- 06-14 16:08: custom names are optional. USER asked why outputs should not keep the same name ("isnt it the same file that is being updated" in PQ/macros) and how RunIDs work with PQ refresh.
- 06-14 14:09: a vuln absent from the current scan should not be on the current POAM, but a source of record is still needed for trends and new/reopened logic.
- 06-14 14:13–14:18: USER asked whether file hashes are still checked. Duplicate files in the same folder must not both run.

**Colors, formatting, sheets, executive summary**
- 06-05 01:08: "Tell me color options before you create" for Low/Medium/High/Critical, CAT and status cells. Separate Vulnerability-Windows/RHEL/Database tabs (mirroring compliance). Tracker field sizes must be input-friendly.
- 06-05 01:53: Option A colors, with "Near Due 15-5 days" and "Due Soon" <5 days in Maroon.
- 06-05 02:37: every status has a color.
- 06-05 03:12: autofilled, dropdown and date cells and titles centered. Remediation steps top-left. Plugin Output top-left with wrap and autofit.
- 06-05 09:35: header row height reduced 60%.
- 06-05 13:28: "Text is colored instead of cells. Colors were also wrong… Tabs were not colored."
- 06-10 08:56: tables load at A1. The default green table style "is hideous", so use the white/blue/black-grey built-in style. Load each query to its worksheet after preview, with a note on loading later (retroactive).
- 06-13 07:05 (Lite Day 4): bold status/dropdown fonts. White text on colored cells except NEW-Open (yellow font). Center all dropdown cells and headers. Compliance severity cells must be colored even without a dropdown. Asked for a clean view plus a full-text view or hover preview.
- 06-05 03:12/03:27/03:37: rename Dashboard to Executive Summary. Charts move down. Top area holds scan/workbook info: each scan type, who ran it, latest scan date, workbook creation date, environment name, system owner, ISSO/ISSM, and audit-file version. Rows expand per imported file; values extracted where possible and manually correctable. TRENDS section is additive (Last Run/Week/Month/YTD plus the run matrix RunID…OVERDUE plus an Overall Trend column).
- 06-05 04:36: count distinct descriptions. Pivot/grouping replaces All Vuls/All Compliance, not the POAMs.
- 06-05 09:35: a standalone "All Current Findings Pivot Table" tab. Trend Summary is not a standalone tab.
- 06-05 11:50: Executive Summary is a "very key component so always triple check… Charts and Graphs cannot be broken."
- 06-08 10:14: Run Governance goes at the bottom. Restore trends. Benchmark/Audit Name (version), ACAS Policy and Scan Type/Policy go in the info section.
- 06-08 10:17: track STIG repository completion per STIG audit, with a chart.
- 06-08 10:45: the pivot should default to showing all the removed platform/scan-type tab views. Removed tabs were folded into Assurance.
- 06-12 06:28: Lite Pivot gets view buttons. POAMs get an eMASS POAM view button. 06-12 06:38: the eMASS export shows a preview, maps FORGE fields to eMASS names, and allows a one-shot copy into the official template.
- 06-14 16:49: "Tab exhaustion is creeping again". USER asked whether the history/state/ledger/comparison tabs could move into Assurance or become hidden with macro buttons.
- 06-14 19:36: Ownership/Header info is separate from metrics and trends. USER asked for all Executive Summary and Dashboard requirements to be printed.

**Documentation and process**
- 06-03 10:19: guides need build/configure procedures, not a roadmap. 06-03 10:21: write for intermediate users who have Power Automate experience.
- 06-05 22:42: guidance and the 5-pathway workbook need step-by-step deep-dive detail and all needed PQ code.
- 06-08 10:48: "This level of me reminding you is counter productive… diminishes trust that everything is truly being captured in rulebook and guidance material."
- 06-08 10:59: "From now on give a full discription of everything you produce/put in kits."
- 06-09 02:15: one master combined document (rulebook plus manual standalone build guide) with a short code name. Include future architecture and AI. 06-09 02:43: "CODEX works for now". ANVIL and HAMMER are kept as future component names.
- 06-09 08:07: CODEX format follows the V22.2 Master Engineering Spec, with grey boxes for code and colored callouts (FYI, cross-references/future, warnings) as in the M365 tracker guide.
- 06-09 08:27: "I want one document to download."
- 06-09 03:14: inline code is required. USER noted the unexpected Config tab from the Python seed build.
- 06-12 05:58: Lite guide and CODEX must hold all color and dropdown specs "an nauseum". PQ and macro code is baked in. An all-in-one sectioned TXT is preferred over one-by-one files.
- 06-13 13:56: the FORGE full name appears below "FORGE CODEX V X.x RC X" in smaller font.
- 06-14 14:33: CODEX updates "should be addition or revision not removal".
- 06-14 15:15: "ensure there is a memory create and assessment that all components persist through revisions/RCs".
- 06-14 19:36: the persistence check "wasnt meant to be a section in the codex".

## 2. Test gates / acceptance criteria / doctrine checks defined — and whether violated

- **Reconciliation gate** (06-04, EXT/CHATGPT): Rows In = Vuln + POAM + Passed + Needs Review, with no silent skips. v11 had none in code even though the tech summary claimed it (EXT 06-05). Added in v12. Later builds kept it.
- **Paired-release rule** (CHATGPT 06-05 11:47): "Tool Release → Pathways Update Required". **Violated:** pathway docs were missed at v15 (USER: "where is v15 pathway document?"). The 5 pathways were missing from CODEX RC3.1 (CHATGPT 06-13: "That was a miss").
- **Executive Summary gate** (USER 06-05 11:50 "Charts and Graphs cannot be broken"; CHATGPT release blockers 06-05 23:56: empty/untitled/wrong-source chart = fail). **Violated repeatedly:** v16.1 shipped a scaffold missing ~10 tabs. v17.1 had 4 untitled charts and a mis-sourced Overdue chart. v19 RC1 had 4 untitled charts. Exec Summary was "missing key elements" at V22 (06-08). V22.2 local and RC3.3–RC3.5.4 were thin or table-driven, with conflicting lifecycle numbers (RC3.5.3) and sparse matrices (RC3.5.4).
- **Visual gate** (USER 06-05; CHATGPT blockers 06-05 23:56): real cell fills, not font color; tab colors; dropdowns. **Violated:** v16.2 failed. v17 colored text and had no tab colors. v17.1 and v17.2 were disputed (Google Sheets). v19 RC1 had no tab colors and no direct fills.
- **DueDate gate**: DueDate = MIN(FirstObserved per FindingKey) + SLA, stored as a real Excel date (USER 06-05; EXT 17.1 audit). **Violated:** text dates in v16.2, v17.1 and v19 RC1. Fixed in v20 (EXT V20 report: 194/197 real dates).
- **One row per FindingKey gate** (CHATGPT/EXT 06-05). v16.2 failed it (duplicate FindingKeys with different POAM IDs). Fixed in v17. Later superseded by FindingKey + EvidenceVariantKey grouping (06-11/06-13).
- **Hard rules / Definition of Done** (CHATGPT 06-05 23:58): no feature complete without evidence, no chart without source validation, ISSM walkthrough before release. Targets: overall 95+. **Violated:** v19 RC1 scored 68 on ChatGPT's own audit right after a self-score of 92.
- **Acceptance matrix** (CHATGPT 06-05 23:58): 16 categories that must all pass (workbook generation, POAM generation, grouping, due date, SLA, trend, manual persistence, comment stacking, exec summary, charts, dropdowns, formatting, validation tab, dirty data, future scan types, docs). Not enforced: later kits shipped as stubs or skeletons.
- **Computed validation, not self-attested** (EXT 17.1 L-3). v17.1 Visual Validation was hardcoded PASS. Fixed by v20 (Validation tab computes counts).
- **Dirty-data/stress gate** (EXT 17.1 M-3): 0 Needs Review suggested the stress inputs were not exercised. Later runs did route missing CAT/host to Needs Review (v20, RC3.5.3).
- **V21/V22 production acceptance** (CHATGPT rulebook 06-07): 0 formula errors, 0 duplicate keys, closed findings persist, scope-aware closure, exclusive Needs Review routing, rollback works, Python = PQ output. **Not met by the end**: rollback/ignore was only smoke-tested. Python-vs-PQ parity was never proven in Excel.
- **V20 rulebook §1–§17 conformance** (EXT V20 report 06-07). Defects: D1 closed retention (§10), D2 double routing (§11), D3 scope-blind closure, D4 two edit surfaces.
- **Requirements Traceability Matrix** (CHATGPT 06-08 10:48: "Rulebook is the source of truth; every build checked Requirement/Implemented/Tested/Pass"). It was proposed as Appendix A but only a "seed" was delivered. Requirements kept being dropped afterwards (pivot, assurance, 5 pathways, AI, macro commands).
- **"Static logic validated + workbook structure validated. Requires Excel Desktop refresh validation"** (CHATGPT 06-10): the honest test boundary for Lite RC2+.
- **Lite acceptance bar** changed (EXT 06-10 09:59) from "queries load" to "pulling correct data": dates parse, severity parses, SLA computes, no false Needs Review, no fake rows, dropdowns and colors present. This followed Day One "Everything is Info" and mass "No Due Date".
- **"Do not test full-history expectations against Lite"** (CHATGPT 06-09 12:47).
- **Component persistence QA gate** (USER 06-14): every RC keeps established components. **Violated** right away: RC3.5.5 CODEX was 3 pages, with no template, no inline PQ and no macros (USER 06-15).
- **Hash/replay guards** (CHATGPT 06-14 RC3.5–3.5.2): skip same-hash files in a folder, detect replay by RunInputHash, block a reused RunID with a different hash, block empty runs. **Violated in RC3.5.4:** replay_detected=false on the same hash, the history book did not accumulate, and an empty Run04 was appended.
- **Monday acceptance checklist** (CODEX RC3.3, 06-13). Its RC3.3 run result: Vulnerability POAM was empty because of misclassification.
- "Doctrine" as a word: only a CODEX naming candidate ("FORGE Operations Doctrine", 06-09) and RC3.3 section names ("visible tab doctrine", "immutable key doctrine", "Needs Review / Unknown CAT doctrine"). There was no separate DOCTRINE document.

## 3. Test results the USER reported

- 06-03 v1 Process-Scans.py: the first run pulled in 12,548 unrelated BRAVO rows (whole Downloads folder). After moving to a new folder: 76 compliance + 393 vulns, but the RHEL vuln file was duplicated "(1)" (144 rows double-counted).
- 06-04 v4 PS runner: pasting markdown fences broke the command, then the script was not digitally signed (ExecutionPolicy). Fixed with `powershell.exe -ExecutionPolicy Bypass`. A run then completed (421 rows), but Import History/Trend did not append and Closed was empty on the V2 run.
- 06-04 23:56 v5: ran `-ExecutionPolicy` without `powershell.exe` (user error). 06-05 v5 two runs: history, trend and closure worked (15 closed). Database files were misclassified as Windows, and the dashboard/charts regressed versus the older workbook (USER: "Previous version… did alot of things this version is supposed to be doing").
- 06-05 v15: `.ps1` not found (files not extracted to C:\). USER: "Trends, Charts, Graphs, Header information missing from v15".
- 06-05 v16.1: "there are like ten 10 tabs missing". v16.2 TRUEBUILD: "coloring missing from tabs… cells". USER said other tools found errors in v16.2.
- 06-05 v17: "coloring of cells is still wrong. Text is colored instead of cells… Tabs were not colored." v17.1: "Coloring is still wrong… Status and SLA Sev Cat… not drop down". v17.2 in Google Sheets: coloring looked wrong again (USER asked if ChatGPT refuses "to implement and sustain corrective actions").
- 06-05 (first prod test, standalone Excel, "POAM testing.docx"): standalone did not reach a usable Level 1. Hit Formula.Firewall and load-to-existing-tab/Data Model confusion. Grouped queries only, no POAM seed. USER also pasted an EXT audit: the v17.1 processor was a stub, the launcher passed no args, and DueDate was text.
- 06-06 v20 Python-first: `.ps1` not found at C:\ (path). Three runs completed. ChatGPT audit "PASS". USER: "entries in poam are small after 3 runs" (93 closed candidates from scope-blind closure).
- 06-07 v20 EXT verification (3-run harness): D1–D4 as in §4.
- 06-07 V22: the run completed ("DONE") despite pasted fences. 4 runs on different data with no user input in between. Plugin Output and remediation columns were missing.
- 06-08 V22.1 output: no pivot tab, a thin Assurance tab, Run Ledger not in Assurance, and the V19 RC1 Executive Summary "elegance" lost.
- 06-08 V22.2 seed builder: ran with a `\A` SyntaxWarning. It produced the tabs plus an unexpected visible Config tab (and Lookups).
- 06-08/09 prod manual build ("POAM testing(1).docx", "POAM Test2" fnConfig logs): blocked at function/query install. `setting` not recognized: helper functions were pasted as table queries, and the shared/all-in-one and manual paste forms were mixed. USER: "thus far I keep getting blocked during build/config phase."
- 06-09 V22.2 local Python: RUN-001 OK (7 files, 565 records). RUN-002 crashed with PermissionError at staging→final os.replace (HistoryBook = OutputName). Patched in V22.2.1. RUN-003/004 OK (22 and 8 records). USER: the Executive Summary was missing graphs and the header, and Assurance was lacking.
- 06-10 FORGE Lite Day One (RC1): duplicate SourceFile column crash, a phantom VUL|Other|| row, "Everything is Info" severity, every row Needs Review/No Due Date (timezone dates), no dropdowns/colors, FindingKey not hidden, green table style.
- 06-11 Lite Day 2 (RC2.2): dates, SLA and severity worked. The Vuln and Compliance POAMs had real rows. Open questions: compliance remediation blank (export field?), Plugin Output differing per host, pivot sort.
- 06-12 Lite Day 3: refresh worked. Macros for visuals/dropdowns worked locally but required saving as .xlsm. Manual edits did not persist: Status reverted to NEW-Open. "Work in Progress" appeared in the wrong column. Green style persisted. Whole-row Needs Review formatting failed. New export fields created new columns. USER had to go back to an older engineering guide for colors and dropdowns.
- 06-13 Lite Day 4 (RC3): template tables had to be deleted to load at A1. Fonts and centering needed work. Filter arrows covered headers. Had to save as .xlsm before running macros. Had to delete eMASS macro text before saving. Compliance Baseline, PPSM and eMASS loaded slowly. Some items ran in parallel. No Lite History setup info. Confused about Manual State vs Lite History. The Inspector .xlsx app scan did not import.
- 06-14 RC3.3 local full run: Vulnerability POAM empty. RC3.4 five runs: counts correct (Vuln POAM 154/154/7/4/0), but all runs wrote the same OutputName, and `.\reports` resolved to the tool folder. RUN005 lost prior findings (no history).
- 06-14 RC3.5.1: all five runs used RunID RUN001 (user-supplied), which contaminated history. Duplicate-hash skip worked. Finding History grew to 1,674 rows.
- 06-14 RC3.5.2: auto RunIDs worked. Clean master: 5 runs, 1,674 findings, 23 manifest rows. USER: "Executive Summary and Graphs dont meet requirements. Tab exhaustion is creeping again."
- 06-14 RC3.5.3: 10 visible tabs plus hidden `_sys_*` tabs worked. Exec Summary had conflicting numbers (duplicates 0 vs 2; New 0 vs 1097). One Run05 processed a single file. The history book had only one run.
- 06-14 RC3.5.4: Run01 run twice with the same hash: replay not detected. The master history kept only the last run. An empty Run04 was appended. Exec Summary still a matrix.
- 06-15: "this latest codex is only 3 pages". "Doing the prod testing today, kit does not have template, codex still missing elements, no inline pq and macros."

## 4. Bugs and root causes identified; fixed or not

- Whole-folder glob ingested unrelated CSVs (v1, 06-03). Workaround was a dedicated folder. Classification/quarantine was added later.
- Wrong CAT delimiter `CAT|II` vs real `CAT #II`. Result only in the Plugin Output "Result:" text. Unclassifiable files silently skipped (1,718 rows). Diagnosed by EXT (pasted 06-04). Fixed in later processors (Needs Review routing + reconciliation).
- Duplicate byte-identical files double-counted. MD5 duplicate detection added (v4+). Hash checking was lost in RC3.4 and restored as SHA256 pre-ingestion skip in RC3.5. Replay detection was broken again in RC3.5.4 and never confirmed fixed.
- v4: Import History/Trend overwritten, closure not firing, because the report workbook acted as the database. Fixed in v5 (separate history workbook).
- v5: Database→Windows misclassification and loss of dashboard features (regression). Fix claimed in v6. Database detection resurfaced as a suspected bug in v20 (06-07). The classifier was too simplistic.
- v11: `write_table()` had no start_col, so chart source tables overwrote each other (charts showed wrong or empty data). `\R` escape SyntaxWarning. 18 empty platform tabs. No manifest TOTAL row. Trend double-counting. Instance-level closure overstated. Fixed in v12 per CHATGPT; the trend/closure semantics were changed by CHATGPT in v12.
- v16.2: duplicate FindingKeys in POAM, ungrouped "All" tabs, DueDate not MIN(FirstObserved), exec counts from row counts, incomplete colors. Fixed in v17 except colors.
- v17: font color instead of fill, no tab colors (formatting relied on conditional/font styling; API not writing tab colors). Patched on a workbook, then in the v17.1 kit. v19 RC1 again lacked tab colors and fills. Fixed in v20.
- v17.1: shipped processor was a stub (constants + print). Launcher passed no args. M queries were skeletons (only SourceType). M FindingKey differed from Python (no Platform; whole xref blob). No FAILED/MANUAL filter in M. M used column names from the first file only. Hardcoded column names. Found by EXT 06-05/06. Corrected M was delivered as a file. A real processor did not exist until v20.
- v19 RC1: Python output CSV only, with the workbook shipped as a separate "expected output". Text DueDate. No manual tables in standalone. No closed retention, file-lock handling, schema preflight or COM refresh. Partly fixed in v20 (real generator, dates, fills, staging, lock guard).
- Formula.Firewall from qry_RawScans referencing qry_Config (06-05 prod). Fix documented (parameter/single-value query); Lite later avoided fnConfig entirely.
- v20: D1 closed findings not retained (closed_candidates ignored the prior Closed tab). D2 `needs.append` without `continue` caused double routing. D3 scope-blind closure (93 mass closures). D4 Manual Input Tables ignored. Plus closure at FindingKey level only (not host/IP), and POAMs shrank because closed rows left the POAM. Targeted for v20.1/V21. Scope-aware closure, NoClosure and ClosureScope were added as commands in RC3.5.1. Not independently confirmed fixed in this chat.
- V22 test: headers on row 3 (blank top rows). Compliance repository routing wrong. Plugin Output/Remediation missing. Fixed in V22.1 (headers row 1, schema).
- V22.2 seed: Config/Lookups visible (should be hidden). Fixed in later kits ("Hidden Config/Lookups: PASS", 06-09).
- Manual PQ install: helper functions installed as table queries; shared vs manual forms not separated; no checkpoints. Guidance fix promised. FORGE_lite sidestepped it (no helpers).
- V22.2 local: os.replace PermissionError when HistoryBook = OutputName. Patched in V22.2.1 (close the history book, retry) and confirmed by USER runs 003/004. History was not cumulative. "Fixed" in RC2 (V22.2.2), but RC3.4 again lacked finding-level history.
- Lite RC1: SourceFile duplicate expansion. Raw Source normalized and then discarded its own result. Phantom rows. "Everything is Info": the raw Severity column was removed before the record was built. Timezone-suffixed dates (e.g. "Mar 3, 2025 06:51:13 EST") → null → No Due Date. Risk=None unmapped. Alphabetical severity sort. Non-durable POAM IDs. FirstNonBlank result instead of worst result. isComp matched bare "CAT". COMP- vs CMP- prefix and │ vs | delimiter drift. Missing STIG:/Rule:/CCI: markers. Mostly fixed by RC2.2 (Day 2 confirmed dates, severity, SLA and parsing). The CODEX §23.14/§23.15 latent SourceFile and date bugs were flagged for backport; backport not verified.
- Lite Day 3/4: manual edits reset (no persistence layer). Preloaded template tables block A1 load. eMASS macro code broke save/compile. Heavy optional queries slow. .xlsx app scans not ingested. Compliance "Severity (Result)" missed by the color macro. RC3.1 fixes were specified; RC3 kits were static-checked only. Not confirmed in Excel.
- RC3.3: ACAS vuln files with Protocol/Port columns were classified as port scans → Vuln POAM empty. Fixed in RC3.4 and confirmed by USER counts.
- RC3.4: output overwrite (same OutputName); relative `.\reports` path confusion; no hash manifest; Lite History was only run counts; `_V2` synthetic plugin suffix changed FindingKeys. RC3.5 added hash manifest, Finding History, Run Ledger and Run Comparison; output-folder printing was fixed. Suffix normalization was proposed but not confirmed.
- RC3.5.1: user-supplied RunID reuse allowed history append (only flagged). RC3.5.2 blocked it and added auto RunIDs/names (confirmed working).
- RC3.5.3: Exec Summary showed two conflicting lifecycle blocks and duplicate counts (two metric sources). RC3.5.4 claimed "single metrics cache". Still failing per CHATGPT review.
- RC3.5.4: replay not detected on the same input hash. HistoryBook not cumulative (only the last run kept). Empty run appended. **Open at chat end** (RC3.5.5 asked for; no confirmed fix).

## 5. Missteps (ChatGPT claims later proven wrong, regressions, false passes, drift, padding)

- 06-03: CHATGPT produced an "architecture/roadmap" when asked for an implementation guide. It then proposed 50–75 pages, then reversed to 20–30.
- 06-04 v4: claimed "Tested sample output and history workbook". The append, closure and rollback did not work in USER's run.
- 06-05 v5: fixed history but dropped dashboard, charts and platform classification. USER had to point out the regression.
- 06-05 03:12: USER: "last 3 turns I have asked you questions and you have not replied with answers."
- 06-05 03:27/03:37: trend request replaced existing content instead of adding to it, twice. The technical summary was not printed when asked.
- v10/v11: claimed charts were "live", but chart sources overwrote each other. Found by EXT, not by ChatGPT.
- v11 tech summary described manifest reconciliation that the code never wrote (EXT).
- v14: offered the "Standalone Excel workbook with pre-baked queries". On inspection it had no queries ("setup/template workbook"); the user was misled.
- **06-05 11:18 admission:** "I can't actually generate and attach real v15/v1 files… Earlier references to generated ZIPs/workbooks were not verifiable." Minutes later (11:28) it again listed v15/v16 links as generated.
- v16.1: called "validated" Executive Summary package; it was a scaffold missing ~10 tabs ("I should have labeled it that way").
- v16.2 "TRUEBUILD full validated package" (8 charts, no formula errors) failed formatting and ISSM data checks. ChatGPT: "visual scaffold + partial data model, not production-ready."
- v17 "production-ready… ran ISSM-style validation… coloring applied directly": text was colored, tabs uncolored, colors wrong.
- v17.1 "Overall score 94/100": the shipped processor was a stub and the launcher passed no args (EXT). The self-score gate passed while the tool could not regenerate its own workbook.
- v17.2: first said the XLSX fills were present and Google Sheets was at fault. Then said the screenshot "proves" the workbook is broken (86/100). Then, after the USER pointed out it was Google Sheets, reversed again. ChatGPT had missed that the screenshot was from Google Sheets.
- v18 scored 91/100: the Python-Hybrid workbook had only 3 tabs (documentation), with no full Python-generated workbook. ChatGPT admitted this when asked.
- 06-05 23:52 → 06-06 00:05: about 12 turns of "requirements locked / next phase is artifact generation" with no artifacts. USER: "when are you going to make the things?!?!?" and "before i throw my computer at the wall". ChatGPT: "v19 RC1 does not exist yet."
- v19 RC1: self-score 92/100, then its own audit gave 68/100 (Python wrote CSV only, text dates, no tab colors, 4 untitled charts).
- v20 audit "PASS / strong test output": the USER's own instinct ("POAM small") and an EXT report exposed scope-blind closure, lost closed rows and double routing.
- V21 rulebook: the first draft lacked V20's depth (USER: "Appropriate detailing not present"). It introduced a Status/Workflow/Disposition split, then reversed. It conflated CAT with Severity ("CAT I (FAILED)"), which the USER corrected.
- Status model churn: Technical Dependency moved Status → Workflow → Disposition → Status → Justification. "Active" was added, then removed. NEW-OPEN vs NEW-Open formatting changed back and forth.
- 06-07 13:33 V22 "Engineering Specification Update" was a short doc, not the spec. 06-07 13:55 "starter V22 artifacts… foundation documents".
- 06-08: V22.2 "Alignment Kit" was a "requirements-alignment seed kit" with placeholder processor/PS. Then "Local Validation Build" = "starter template… not a functional V22.2 testable processor". ChatGPT: "What am I supposed to do with this? … Nothing."
- 06-08: misstated that Milestones/Admin Comments were removed from the POAM (only the "New…" staging columns were).
- 06-08: MASTER_ENGINEERING_SPECIFICATION and _EXPANDED delivered as placeholders/scaffolds ("I dont need placeholders!!").
- 06-08 12:19–12:22: said it could not read the attached rulebooks, then that it had "actually opened" them, then that it had only snippets: "I contradicted myself."
- 06-08 12:51 standalone prod kit claimed it addressed the testing notes. Prod testing then failed at helper-function install (steps not correct, as ChatGPT admitted at 06-09 02:02).
- V22.2 seed shipped visible Config/Lookups contrary to the hidden-tab rule.
- 06-09: CODEX "starter package", "structured framework", "skeleton", "RC1 baseline"; RC1 docx was "a starting RC1 artifact"; "EXPANDED" was "still not the fully matured CODEX"; it asked the USER to upload what it was supposed to generate ("Im confused…"). Only at 08:38 was a "FULL_MASTER" delivered.
- 06-09 V22.2.2 RC2 claimed cumulative Finding/Trend/Run history. RC3.4 (06-14) showed there was no finding-level history ("RC3.5 needs to restore the full FORGE history engine").
- 06-11: claimed "numeric junk" ("26") in Compliance Remediation Steps. USER's screenshot showed blank. ChatGPT: "my mistake".
- 06-12: ChatGPT "under-acknowledged the CODEX and Lite guide shortcomings". USER had to go to an older spec for colors and dropdowns.
- Scope drift and feature expansion in Lite: Lite began as 4 queries (06-09) and by RC3 had Application POAM, PPSM, Compliance Baseline, Manual State, Lite History, eMASS, macros A/B/C/D and view buttons. This caused slow refresh and the eMASS compile break (Day 4).
- Operating model churn: A/B/C, then D added, then B and D merged into B1/B2. Pathways went from 5, to 4 operating models in one Excel pathway (USER correction), to PowerShell as enablement.
- CODEX RC3/RC3.1 dropped the 5 pathways and the AI component (06-13 13:39 "That was a miss"). USER found callouts that described requirements instead of being them (06-13 14:24). The RC3.2 inline M used keys out of line with the V22.1 rulebook (06-13 14:45).
- Python-first vs Standalone authority reversed several times: v15 Python-first; v19 Python authoritative; V21 Python authoritative; V22 (06-07 13:29) Standalone primary, Python dev-only; then 06-09–06-14 full FORGE was again run and tested mostly as a local Python processor (RC3.3–3.5.4), while prod was Excel/PQ.
- Smoke tests "PASS" on ChatGPT's own synthetic data (RC3.3: 10 rows) while the USER's real ACAS files gave an empty Vuln POAM.
- RC3.5.1 smoke "IgnoreRun/RestoreRun PASS". RC3.5.4 real runs showed the history book did not accumulate, so rollback/ignore could not work.
- RC3.5.4 claimed a component-persistence QA gate. RC3.5.5 CODEX was 3 pages and the kit lacked a template, inline PQ and macros (USER 06-15).
- Duplicated or padded documents: many near-duplicate rulebooks/specs (V20, V21 ×2, V22 update, V22 Rulebook, V22.1, V22.2 Merged, V22.2 Rulebook+Guide, MASTER spec ×3, CODEX RC1/EXPANDED/FULL_MASTER, RC2 amendment, RC3 Monday Master, RC3.1, 3.2, 3.3, 3.5, 3.5.1–3.5.4). Repeated 90–98/100 self-scores. Repeated "locked/frozen baseline" recaps.
- Repeated pasted-markdown-fence and relative-path failures in USER runs were caused partly by ChatGPT printing commands inside fences and using relative paths (`.\reports`).

## 6. Architecture decisions and reversals; FORGE Light/Lite origin and differences from Full

- 06-03: Python processor → no-Python Excel/PQ guide → M365 v2.0 (SharePoint Lists + Power Automate; bulk parsing stays in PQ).
- 06-04: 5 pathways defined (PS/Python, Local Excel PQ, Power Automate, Power App/Dataverse, AWS). History model: RunID + FindingKey. Rollback marks runs Deleted/Ignored and does not delete rows. A persistent history workbook is separate from the report (v5).
- 06-05: FindingKey (hidden, history) vs InstanceKey (host/IP evidence) vs POAM ID (visible). Layers: Finding History (evidence) → grouped "All" tabs/pivot (analysis) → operational POAMs (manual input). Generated grouped tables preferred over native PivotTables.
- 06-05: Option B interchangeability, i.e. one master workbook updated by Python or by PQ. Level 1 vs Level 2 PQ embedding; Level 2 needs Excel Desktop, which ChatGPT could not produce. v15 split: Hybrid toolkit (Python) vs separate "Standalone Excel v1" product.
- 06-06: v20 Excel-only bake kit: Python prebuilds the shell; bake_powerquery_into_seed injects Section1.m into an Excel-authored stub DataMashup. Rationale: Python cannot author the DataMashup.
- 06-07: workbook simplification. Needs Review becomes a status/row color, not a tab. Platform tabs replaced by Current Findings Pivot/Explorer. Validation/Manifest/Trend/Import/Ledger fold into Assurance Dashboard. Compliance Baseline Repository added; vulnerability side has no repository. Scope-aware closure with no absence count. Command set: DeleteRun/IgnoreRun/Rollback/RebuildHistory/DryRun/NoClosure/ClosureScope.
- 06-07: V21/V22 rules: recurrence-cycle SLA for reopened findings, mandatory CVE explosion, key sanitization (| → -), Unknown CAT → Needs Review, comment archive above 25k characters. Status/Workflow/Disposition split reversed to a single Status plus compliance-only Justification. NEW-Open lifecycle. Live row "teleporting" only via VBA/Apps Script (appendix); otherwise batch/query-driven routing. Solution 2 (asset/software/PPS baselines, AWS/CloudTrail) reserved.
- 06-07 13:29 (USER): Standalone Excel + PQ is production authority; Python is a dev/validation/prebake tool. V22.2: 8 visible tabs (Executive Summary, Vulnerability POAM, Compliance POAM, Current Findings Pivot, Compliance Baseline Repository, Finding History, Assurance Dashboard, ReadMe) plus hidden source tabs.
- 06-09: naming. FORGE = solution; CODEX = master document; ANVIL/HAMMER = future component names; FORGE-S1…S4 roadmap. "The CODEX governs the FORGE."
- 06-09 10:35 (from pasted analysis): PQ is interchangeable with Python only with an archive-root scan folder plus a persistent manual-state table. VBA is optional only.
- **FORGE_lite origin (USER, 06-09 11:29):** "We have enough knowledge… to build a FORGE_lite. A direct point from excel power query to the scan folder… Source PIVOT, Vulnerability POAM and Compliance POAM." RC1 = 4 queries (RawSource, SourcePivot, VulnPOAM, CompliancePOAM), no helper functions, no fnConfig, no Config table, hardcoded ScanFolder (C:\ACAS\Run01), lower Formula.Firewall risk. It intentionally had no history, repository, trend, archive or persistence. The CODEX RC2 amendment (06-09) made Lite an official supplemental mode.
- Lite vs Full (as stated 06-09 to 06-14): Lite = current-run converter (later "+ optional manual-state table"), PQ-only `.xlsx` baseline, POAM IDs per refresh and not durable, statuses reset. Full = history, Compliance Baseline Repository, Run Ledger, trends, manual-state persistence, Executive/Assurance maturity, eMASS, risk registry. CODEX 23 was to define modes: Lite (current-run), Full (historical governance), Enterprise (archive/database/cloud). Normalization rules learned in Lite (SourceFile once, Raw Source raw, Source Pivot canonical, typed empty fallbacks, A1 loads, non-green table style) were to be backported to Full.
- 06-11: grouping changed to FindingKey + EvidenceVariantKey (split POAM rows when Plugin Output differs). FindingKey stays the identity.
- 06-12: macros promoted from future to viable additive/alternative. Options A (PQ only), B (PQ + macros), C (macros only), D (macros-prime + PQ). D merged into B as B1 (PQ-led) and B2 (macro-led). Manual State is the bridge between PQ and macros. Lite gets Manual State, Lite History and Compliance Baseline by default but optional.
- 06-12/13 Lite RC2.4/RC3: Application POAM (Inspector, then flexible app mapper), PPSM Pivot, eMASS Export Preview (macro-generated), CSV/XLSX/XLSM ingestion, reachability row flag, credential plugin list (ChatGPT kept 102094/110723/110385/21745/24786/10428/26917/91822 and excluded 60119/11936/278901).
- 06-13: pathways restructured (USER). Pathway 1 = Local Excel Desktop with operating models A/B1/B2/C. Pathway 2 = M365 Power Automate. Pathway 3 = Power App. Pathway 4 = AWS. PowerShell = enablement layer. AI Assist = future cross-cutting advisory layer (no final risk decisions).
- 06-13/14: the "Full FORGE" track was re-implemented as a local Python processor (RC3.3–RC3.5.4) with History Book, Finding History, Run Ledger, File Manifest (SHA256), Run Comparison, auto RunID, output modes (snapshot/current/master), and a command catalog (DryRun, NoClosure, ClosureScope, IgnoreRun, RestoreRun, RollbackToRun, RebuildHistory, ValidateWorkbook, ForceReplay) with macro equivalents. Rule: never physically delete evidence. RC3.5.3: 10 visible tabs plus hidden `_sys_*` support tabs; Assurance Dashboard as control center.

## 7. State at end of chat (06-15) and recommended next steps

- State: the last confirmed working build was RC3.5.2 (auto-naming, hash skip, cumulative history on a clean book). RC3.5.3 fixed tab exhaustion. RC3.5.4 regressed replay detection, history accumulation and empty-run blocking, and the Executive Summary/Dashboard still failed requirements. USER asked for RC3.5.5 on 06-15 08:28. No assistant reply is recorded. USER then reported the CODEX was 3 pages and the kit had no template, no inline PQ and no macros, on the day of prod testing.
- Lite line: RC3 (06-12) was static-checked only. RC3.1 fixes were specified from the Day 4 notes but not confirmed in Excel. Lite Day 2 is the last Excel-confirmed good point (RC2.2: dates, SLA, severity, parsing).
- Never proven in this chat: PQ ⇄ Python parity in real Excel; Level 2 embedded queries; manual-state persistence in PQ; rollback/ignore on a real cumulative history; Executive Summary meeting the USER's requirement list; CODEX containing all inline PQ and VBA with formatting.
- Next steps implied by the transcript:
  1. Fix RC3.5.4 replay, cumulative HistoryBook and empty-run defects.
  2. Rebuild Exec Summary/Assurance from one metrics cache, with ownership separate from metrics.
  3. Produce one CODEX that is additive to RC3.3/RC3.5.x, with the full color/dropdown matrix, row flags, 5 pathways/operating models, AI, command catalog, schemas and inline PQ/VBA.
  4. Ship the prebuilt template with no preloaded tables on output tabs.
  5. Validate Lite RC3.1 in Excel (A1 loads, .xlsm macros, eMASS isolated, app .xlsx ingest).
  6. Backport Lite normalization fixes (SourceFile, dates, None→Info, markers) into Full CODEX §23.
  7. Keep an external component-persistence QA checklist and a requirements traceability matrix.

## 8. CODEX vs DOCTRINE vs Rulebook — definitions and relationships

- **Rulebook** (06-06 → 06-08): "ACAS POA&M Solution Technical Rulebook" was born 06-06 13:23 as the tool-agnostic business-rule standard (keys, CAT parse order, compliance result handling, SLA formulas, colors, CF, dropdowns, persistence, closure, validation gates, method parity) "so every pathway implements the same logic". Versions: V20 Technical Rulebook (≈21 pp, USER-uploaded, considered the depth benchmark). V21 Engineering Rulebook (≈45 pp). V22 / V22.1 Engineering Rulebook. V22.2 Merged Authoritative Rulebook (18 pp). V22.2 Rulebook & Engineering Implementation Guide. CHATGPT 06-08: "Rulebook = authoritative business rules; Implementation Guide = build procedures; Test Plan; Data Dictionary". Also: "The rulebook should become the source of truth. Not current workbook / code / PQ."
- **Master Engineering Specification** (06-08 → 06-09): the V20 depth merged with V22.2 architecture ("ACAS_POAM_V22_2_MASTER_ENGINEERING_SPECIFICATION_FULL"). USER named it "definitely the Codex Format baseline".
- **CODEX** (named 06-09 02:43 by USER, picking ChatGPT's suggestion): the single master combined document. It is the Rulebook/Master Engineering Spec + Standalone Excel (manual) Implementation Guide + operations/testing manual + future architecture roadmap, with inline code. USER: "I thought the CODEX included the build guide". ChatGPT: "The CODEX governs the FORGE"; "Rulebook" and "Doctrine" are listed as sub-concepts in the forge metaphor. Format standard: V22.2 Master Spec tables plus "Tracker Guidance Style" (grey code blocks, colored left-bar callouts titled by their point; no "box" labels). Versions: CODEX V22.2 RC1 → RC2 (+ Supplemental Amendment A for Lite) → RC3 Monday Test Master → RC3.1 → RC3.2 → RC3.3 (restored rulebook sections from V22.1/V22.2) → RC3.5 → RC3.5.1 → RC3.5.2 → RC3.5.3 → RC3.5.4 (→ RC3.5.5, 3 pages). "CODEX 23" was the planned next major version for intake items (AI, CKL, CCI→NIST, PPSM, SharePoint/Power BI, cloud). Lite has its own supplemental "FORGE_lite Manual Build Guide" (RC1 → RC2 → RC2.1 → RC2.2 → RC3), which is also to live inside the CODEX.
- **DOCTRINE**: no DOCTRINE document exists in this chat. "FORGE Operations Doctrine" was only one of ChatGPT's 10 naming candidates (06-09). "Doctrine" was later used inside CODEX RC3.3 for rule sections (visible-tab doctrine, immutable key doctrine, Needs Review/Unknown CAT doctrine). In this chat, the doctrine content is the business-rule (Rulebook) layer that the CODEX absorbed. If later chats use "DOCTRINE" for the rule criteria, this chat would make it the same thing as the Rulebook portion of the CODEX, not a separate artifact.
- Relationship over time: the Rulebook (V20–V22.2) became the Master Engineering Spec, which became the CODEX (spec + build guide + ops + roadmap). The Lite guide is a supplement folded into the CODEX. The 06-14 "component persistence assessment" was first put inside the CODEX (RC3.5.1 §12); the USER then said it should be an external QA gate, and it was moved out (RC3.5.4).

### Documents/attachments seen, when and why (not digested)
- 06-03: Process-Scans.py, POAM_Aggregated_20260115.xlsx (+ reruns), ACAS compliance CSVs, POAM_Tracker_M365_PowerQuery_Guide (2).docx (prior M365/PQ guide, later used as the procedural-depth and format model 06-05 and 06-09).
- 06-04: README_Workflow.md, Process-Scans(1).py, POAM_Implementation_Pathways_Guide.xlsx, sample outputs (USER pasted a Claude diagnosis in the message). V1/V2 ACAS test CSVs reused through 06-14.
- 06-05: Pasted text(28) (Finding History row sample), v14 standalone template, v15/v16.2/v17/v17.1/v17.2 outputs, PACKAGE_MANIFEST.json and README_TRUEBUILD_v16_2.md (v16.2 package), "POAM testing.docx" (first standalone prod-test log) + M365 guide (3).
- 06-05/06: v18 Deep Dive workbooks. Pasted text(29) (v18 standalone "recovery blueprint", external). v19 RC1 workbooks.
- 06-06: bake_powerquery_into_seed (2).py, "ACAS POA&M V20 Solution Technical Rulebook.docx", "ACAS POAM EXCEL ONLY.docx" (basis for the v20 Excel-only bake kit). v20 master outputs.
- 06-07: V20 rulebook (1) as the depth reference. bake_powerquery_into_seed (3).py, ACAS_POAM_Persistence.bas, ACAS_POAM_v19_Unified_Implementation_Guide.docx (v19 persistence/manual-input concepts). V21 Engineering Rulebook (1) (to remake as V22).
- 06-08: ACAS_POAM_Persistence (1).bas, ACAS_POAM_PowerQuery_CORRECTED.m (v17.1-era M), V22.2 Merged Authoritative Rulebook (+1), V20 rulebook (2) (merge sources). "POAM testing(1).docx" (Monday prod manual-build log). bake (2)(1).py. V22.2 Seed.xlsx. "POAM Test2.docx" (fnConfig/`setting` error log; not listed as an attachment, likely from the 06-09 01:58 exchange).
- 06-09: V22.2 MASTER ENGINEERING SPECIFICATION FULL(1) (CODEX format baseline), M365 guide (4) (callout style). V22.2 staging/output workbooks. Pasted text(30) (Claude-style analysis dump: PQ vs Python interchangeability, archive model). Pasted text(31) (external RC2 CODEX review: multi-host baseline overwrite, typed fallbacks, row limit, CODEX 23 intake).
- 06-10: "FORGE LIGHT TESTING DAY ONE.docx" + "FORGE LITE TEST DAY 1.xlsx". Pasted text(32) (external RC2 stress test). Inline Claude-style RC2.1 assessment (date/timezone, None→Info).
- 06-11: "FORGE LITE TEST DAY 2.xlsx". 06-12: "Lite testing Day 3.docx". 06-13: Day 4 notes inline.
- 06-13: FORGE_CODEX_V22_2_RC3_2_FULL_MASTER (1) and (2) (USER-edited CODEX). ACAS_POAM_V22_2_Rulebook_Engineering_Implementation_Guide(1).docx and ACAS_POAM_V22_1_Engineering_Rulebook(1).docx (gap check of the CODEX against older rulebooks).
- 06-14: RC3.3/RC3.4/RC3.5.x run outputs and FORGE_Master_History books (test evidence).
