# FORGE history digest — ChatGPT V24.5→V24.9 Full FORGE and the Lite / V25 split

Sources, read end to end: `chatgpt/v24_5_executive_summary_issues/transcript.md` (chat A, 2026-06-20 to 06-24) with its `files/` (Pasted text 35–40, FORGE_RC12_Assessment_CorrectedCode.md), and `chatgpt/forge_v24_9_rc15_5_upgrade/transcript.md` (chat B, 2026-06-24 to 07-18). I checked the B `files/` scripts only for identity and loader behaviour.
How items are written: `date · version · WHO: content`. USER = the operator. CHATGPT = the assistant. "Pasted review" means text the user pasted from another reviewer: Claude-style tool logs, and a Gemini-style "architectural audit". These count as USER-supplied.
Code-heavy turns were read for their content, not copied here. Code fences hold about 40% of chat A.

---

## 1. Requirements and business rules the USER stated

### Executive Summary (ES)
- 06-20 · V24.5 · USER: the header and the metrics are split in a way that is "clunky and borderline unusable" on a laptop. The ES must be **one continuous page/scroll**.
- 06-20 · V24.5 · USER (pasted review): the ES needs a title banner in A1–A2, and the Readiness Flags chart must chart RowFlag categories (OK/INFO/WARNING/BLOCKER/UNKNOWN), not KPI rows.
- 06-20 · V24.9 RC1 · USER (pasted review, with the V22.2 RC3.5.6 Prod Template ES attached as the reference):
  - Restore **SLA Health** (OVERDUE / Due Soon / Near Due / On Track / No Due Date) and **Lifecycle Movement** (New / Continuing / Reopened / Absent This Run / Closed Candidate) as visible ConMon blocks.
  - Make the KPIs **formula-driven**. The template used VLOOKUP/SUMIFS over `_sys_MetricsCache`/`_sys_ChartData`. They should not be static Python values.
  - Restore the 10-field ownership header. V24.9 had dropped **Classification, Mission Owner, Information Owner and AO**.
  - Add more charts: severity, SLA, lifecycle, RowFlag, POAM-vs-Baseline routing.
  - Remove the release-note footer (move it to Assurance or the CODEX).
  - Separate workload KPIs from posture and overlay numbers. Compliance Baseline (189) and PPSM (491) must not sit beside the backlog counts, and Overdue (834) is cross-family.
- 06-20 · V24.9 RC2 · USER: wants the old trend element back ("trend chart or analysis or arrow or formula").
- 06-20 · V24.9 RC5 · USER: SLA must be based on **grouped POAMs**, while some metrics stay Source-Pivot-based. Some ES charts did not render. Assurance "used to have charts as well".
- 06-23 · RC15.3 · USER: "latest doctrine codex was **4 graphs/charts** for exec summary". The Assurance Dashboard is still "nowhere near".
- 06-23 · RC15.3 · USER: "It's not just '4 charts'"; ES and Assurance must be a **live pull of information per refresh**.
- 06-23 · RC15.4 · USER: "Dashboard was closer to spec on way older iterations generated via python."
- 06-26 · Lite RC4 · USER:
  - The ES must pull live data and keep its header.
  - Convert the metrics to a **single run** and add an operational tracker.
  - Count by **Distinct Plugin IDs**.
  - Show the open Vulnerability severity distribution, the Compliance CAT distribution and a **Compliance Completion %**.
- 06-26 · Lite RC8 · USER: the ES header is wrong, the numbers don't pull, there are no graphs, and there are preferred colour and alignment rules for tables.
- 07-09 · Lite V25 RC2 HF4 · USER: the initial ES sheet is "useless after first run". The ES PQ should generate "a new and proper and robust executive summary".

### POAM schema, grouping and routing
- 06-20 · V24.9 RC3 · USER: Vulnerability findings **merge by Host (IP) unless Plugin Output differs**. The same rule applies to Compliance POAM and Compliance Baseline. USER noted this "was specified and implemented and documented prior".
- 06-20 · RC4 · USER: RowFlag must be a **cell-level notification on the problem cell**, not a visible RowFlag column (CHATGPT's restatement, which the USER accepted).
- 06-20 · RC5 · USER: are key columns meant to be visible? Answer: they stay hidden.
- 06-22 · RC9 · USER: Status options were meant to be **Open (New), Open, Closed** ("you can even add In Progress"). Open (New) "had a whole formula associated with it".
- 06-22 · RC9 · USER: Justification has too much redundancy. **Technical Dependency** goes back into Justification.
- 06-23 · RC10 · USER:
  - The Compliance POAM was showing CVEs. Compliance must carry **STIG ID / Rule ID**, and compliance plugin names need a custom scrape.
  - PPSM and Application must not take rows from the primary **Vulnerability and Compliance POAMs**.
- 06-23 · RC10 · USER:
  - The host column is named **"Host (IP)"**.
  - The compliance reference column (Rule ID, STIG ID, CCI, Control ID, Control Number, Vuln ID, Requirement ID, Check ID, Plugin ID fallback) had "a prior perfect name… Control something?" CHATGPT supplied "Control Reference".
  - The Vulnerability POAM does not need Installed Version or Fixed Version.
- 06-23 · RC10 · USER: **no Justification on the Vulnerability POAM**. "Check Text / Requirement" is not needed, because pass/fail is already handled by the severity check.
- 06-23 · RC15.4.4 · USER: a **Database POAM** was part of the spec and had been left behind (DB scans were going to the Vulnerability POAM). Add it back without breaking anything.
- 06-24 · RC15.4.5 · USER (screenshots and notes):
  - The visible column is **"Plugin Output"**, not "Plugin Output / Evidence".
  - Compliance Plugin IDs must never equal Control Reference, because ACAS has plugins for compliance findings.
  - Application and DB vulnerabilities must **not** appear on the greater Vulnerability POAM. Application and DB compliance must not appear on the greater Compliance POAM.
  - DB compliance goes to the Compliance Baseline with the same logic as general compliance.
  - An application severity ID can be read as a CVE internally, but the POAM keeps its native column name.
- 06-24 · RC15.4.5 · USER, lifecycle doctrine:
  - **The Vulnerability POAM covers the current run only.** A vulnerability that is absent from the current scan counts as mitigated.
  - Rows carry over with comments and status while the status is Open or Open (New) and the finding reappears.
  - Absent findings go to a historic component as **Closed Candidate**, or as **Closed** if the operator closed them manually.
  - Compliance: a finding that fails and then passes is **auto-added to the Compliance Baseline and removed from the POAM**. The **Compliance Baseline persists forever** unless changed manually.
- 06-24 · RC15.5.4 · USER: DB compliance and DB vulnerability POAMs **must not be merged**. They became separate sheets.
- 07-08 · Lite RC8 · USER: a Chromium finding from an ACAS Windows vulnerability scan is a **Vulnerability**. An application-themed plugin inside a vulnerability scan policy is not an "APPLICATION SCAN" (XAST, DAST, SAST, dynamic, container/inspector).
- 07-09 · V25 RC1 · USER: what is the **catchall** for a real finding from an unknown source? Why were non-compliance, non-vulnerability items in the Compliance POAM?
- 07-09 · V25 RC1 · USER: remediation steps must populate. The Chromium finding had "steps to remediate". Plugin Output, Cross Reference or other fields can hold resolution/fixed/expected wording that should be mined.

### Dropdowns, colours and editing
- 06-21 · RC7 · USER (specified fixes):
  - Make stacking actually stack. `_stack_manual_text` takes an explicit previous stack plus the new entry and prepends `{stamp} | Operator | {text}`. USER called the current behaviour "active, silent data loss".
  - Validation `errorStyle` goes from warning to **stop** on Status, Justification, CAT, Severity and SLAStatus.
  - Unrecognised values get an amber/gray fallback.
  - Justification is normalised.
  - Colour must be live: Excel conditional formatting or Worksheet_Change. USER proved that editing Open→Closed kept the fill C00000 instead of 70AD47.
- 06-22 · RC9 · USER: conditional-formatting colours and dropdowns "should be the easiest thing for Macros".
- 06-23 · RC15.4.5 · USER: conditional formatting does not reach the PQ-loaded tabs. Python tables at A1 block PQ "Load To", which is why queries load to new tabs.
- 06-24 · RC15.5.4 · USER: could PQ load at C1 so that conditional formatting applies?

### Prebake, lanes, operating model and deliverables
- 06-20 · V24.8 RC1 · USER:
  - Triple-check every requirement.
  - Check during generation, before delivery and after delivery.
  - Build a checklist matrix of every element.
  - Provide the command to rerun Python without baking.
- 06-20 · V24.8 RC3 · USER: VBE import / `.xlsm` creation "was done as part of the process previously and successfully". It must be automatic, not manual.
- 06-20 · RC2 · USER: **hands-free** means no dialog to click and Excel not visible until the run is complete. The workbook opens when it's done.
- 06-20 · RC5 · USER: when are the external history and archive workbooks created? Is that Python-only? Which workbook does the operator work in? What happened to **dated, stacked comments and milestones**?
- 06-22 · RC9 · USER: production test; "PQ capabilities are Priority".
- 06-22 · RC10 · USER: deliver one copy/paste block per query, "as has been the standard". "All this manual editing defeats the purpose of the prebake."
- 06-23 · RC10 · USER:
  - Macros are blocked in prod, so the "PRIME focus now" is working queries.
  - Macros must still work as components of the greater FORGE solution.
  - The workbook must actually contain macro code, not titles or labels.
- 06-23 · RC13 · USER: the final result should still be an **`.xlsm`** even though PQ is the priority.
- 06-23 · RC13 · USER: no external files. "Just want… codex and runner and then I run get the proper workbook output with no regression."
- 06-23 · RC14.2 · USER: this is a **test environment configured for weeks**, not a locked-down prod workstation. The goal is to prebake a workbook with all working code for prod, and to test whether Python is usable long-term.
- 06-23 · RC14.2 · USER: focus only on the all-inclusive CODEX DOCX and a working runner.
- 06-23 · RC15.3 · USER: it is fine if queries are connection-only and not bound to the current tabs.
- 06-23 · RC15.4 · USER: "PQ is priority 1. Keep checking and rechecking that code is not broken or wont result in collision, crash, error, blocks, firewall, or outputs/functionality not to spec."
- 06-24 · RC15.4.5 · USER: add a **Clear-for-Prod macro button**. It clears tables, hidden tabs and POAMs, keeps PQ and VBA baked in, and adds no conditional formatting to new query tabs.
- 06-24 · RC15.5 · USER: every correction discussed goes into the next upgrade, with no regression. "Operational version from yesterday is **one python, one codex, one command**." No PowerShell wrapper and no multiple Python files.
- 06-24 · RC15.5.4 · USER: wants the files as individual downloads, not only a zip.
- 06-25 · RC15.5.7 · USER: "fix only these specific issues with keeping everything else in tact."

### Full FORGE features
These are history, run ledger, eMASS preview, PPSM and DB POAM.
- 06-20 · RC5 · USER: asked about the HistoryBook/archive model. CHATGPT then specified a system-managed `FORGE_Master_History.xlsx` holding Run Ledger, Finding History, Manual State, Run Comparison, File Manifest, Ignored Runs and an Archive Index, plus `Archive\` snapshots. The operator edits the current RUN workbook.
- 06-20 · V24.5 · USER/CHATGPT: Full FORGE includes the Macro Action Tiles (Show Finding History, Run Ledger, File Manifest, Input Inventory, Manual State, Run Comparison, Hide Support Tabs, Validate Workbook, Ignore Bad Run, Restore/Rollback Run, Rebuild Current, Prepare AO Snapshot, Export Current/All Runs, Purge Stale Runs, Color Fix, Refresh Pivot, Refresh All, Copy eMASS Preview). Visible tabs: Executive Summary, Vuln/Compliance/Application POAM, Compliance Baseline, Source Pivot, **PPSM Pivot (overlay, never summed)**, **eMASS Export Preview**, Assurance Dashboard.
- 06-20 · V24.7 · USER/CHATGPT: reserved baseline architecture covering hardware/IP, software/SBOM, PPSM, STIG, network flow, cloud resources and a CCB delta register.
- 06-23 · RC15.4.4 · USER: Database POAM (see above).
- 06-24 · RC15.4.6 · USER: Clear Workbook For Prod.

### FORGE Lite (06-25 onward)
- 06-25 · from RC15.5.8 · USER:
  - "Keep 5_11 for now. The last seemingly working version was the attached [rc15_5_8]. I need the newest iteration of Forge Lite derived from this version."
  - "Power Query is the sole focus for one time runs."
  - The only historic component is the **Compliance Baseline**.
  - "No Need for Ledgers or Assurance. None of the other Baselining and Delta."
  - Outputs are only the Compliance POAM, Vulnerability POAM, Application POAM and Executive Summary.
  - "Each Time it Can Wipe Fresh", but the interactivity between Compliance POAM and Baseline is kept, "on PQ query logic… first and foremost". Macros are a standby alternative.
- 06-25 · Lite RC1 · USER: write the full FORGE CODEX reconciling all errors and lessons, in the same formatting. Include the FORGE Lite concept and **update the Doctrine**.
- 06-25 · Lite RC3 · USER: all code from the working versions "was a build up of lessons learned, customization and normalization". Lite must not drop it.
- 07-09 · V25 · USER: "Generate forge Lite v25 without regression… dont strip away all the valuable and functional components."
- 07-09 · Lite V25 RC2 HF4 · USER:
  - Remove redundant prebake macros.
  - **Sanitize** must delete the test Compliance POAM and Baseline before a prod run.
  - On the first run, Python should **PQ "Load To" the proper sheets**, like Lite RC8, not independent tables, so that Clear works.
  - Maybe the Compliance Baseline should be a standalone table, not PQ.
- 07-18 · Lite V25 RC2 · USER (pasted review):
  - Add a **mashup-integrity gate**: if `connections.xml` contains Microsoft.Mashup.OleDb.1, then `xl/_rels/connections.xml.rels` must resolve a dataMashup relationship.
  - Gate the static fallback: never name it `.xlsm`, or stamp it "static preview — PQ not live".
  - Fill CODEX §47/§48.
  - Populate the Defect Register.
  - Wire up or disable the stub VBA.
  - Write a **FORGE LITE DOCTRINE**: either a real Lite addendum (sheet list, helper names, the Baseline Seed carry-forward model in place of ManualStateKey) or fold Lite into the main doctrine.
  - Produce an updated CODEX that follows the CODEX rules and includes Lite.

---

## 2. Test gates / acceptance criteria defined, and whether they were later violated or missed

| # | Gate (when · who) | Later outcome |
|---|---|---|
| G1 | 06-20 V24.5 · USER review: the ES title check must count toward `passed` (the selftest reported passed:true with a null A1) | Restored in V24.7. The ES header was lost again in RC13, RC15.3 and Lite RC4/RC8 |
| G2 | 06-20 V24.5 · CHATGPT: the chart gate must check title, source range and expected categories, not count objects | **Violated**. RC5's SLA chart was all zeros (#REF! behind IFERROR) while 6 charts "passed" |
| G3 | 06-20 V24.7 · CHATGPT: PQ is "STRUCTURE-PASS / NATIVE-PQ-RUNTIME-PENDING" unless the queries are visible in Queries & Connections and Refresh All passes | **Violated repeatedly**. "QueryTables structural PreBake PASS: 35" was reported from RC1 to RC8 while the user workbooks had 0 queryTables (RC1, RC2) or no DataMashup (RC8) |
| G4 | 06-20 V24.7 · CHATGPT: the gate must check the CLI, query bodies (no placeholders), dependency order, query cards in the CODEX, colour matrix, chart bindings, Manual State and history | Partly adopted in RC2 (placeholder check). The semantic gaps kept recurring |
| G5 | 06-20 V24.8 · USER: check during generation, before delivery and after delivery, plus an element checklist matrix | Claimed from V24.8 onward. Defects still reached the user every round |
| G6 | 06-20 V24.8 RC4 · CHATGPT doctrine: never rename a macro-free package to `.xlsm`; true `.xlsm` only after a COM/VBE save (FileFormat=52) | Held for Full FORGE. **Violated in spirit** by RC15.5.3 OP-HF1, which auto-fell back to `.xlsx` and stripped PQ and VBA. The 07-18 USER review extends the rule to the static fallback |
| G7 | 06-20 RC4 · CHATGPT: 14 gate families (file/package, python, routing, manual state, history, dashboard, visual, PQ, macro, eMASS, baseline, interop parity, local-only, documentation) | Never fully implemented |
| G8 | 06-20 RC1 · USER review → RC2: the gate must fail on placeholder Actual Code | Passed in RC2. Superseded by the inert-logic problem (G12) |
| G9 | 06-20 RC2 · CHATGPT: two-run lifecycle gate (RUN-001 New, RUN-002 Continuing, RUN-003 Absent/Closed Candidate, RUN-004 Reopened, no HistoryBook → New with a warning, FindingKey stable) | RC3 reported only New, Continuing and Closed Candidate; **RUN-004 Reopened was never reported**. Lifecycle was lost entirely in RC13 and V25 |
| G10 | 06-20 RC2 · CHATGPT: fail on duplicate top-level `def` names | Passed RC3–RC8. **Violated in V25 RC1**: 27 shadowed copies in the Full file and 34 in the Lite file |
| G11 | 06-20 RC3 · CHATGPT: host-aggregation gate (3 hosts with the same output → 1 row; different output → split; Source Pivot keeps host grain; ES counts use grouped rows) | Passed RC4–RC7. **Lost in RC15.5.x** and restored in RC15.5.3 |
| G12 | 06-20 RC6 · CHATGPT: semantic gate for real-looking but inert M (unconditional `"New"`, empty `Previous` table, fake "Up" trend) | Claimed in RC7. **Violated** by the 06-22 emergency query pack (FindingHistory "New/Current", RunComparison all "No Prior Data") |
| G13 | 06-20 RC5 · CHATGPT: fail if a formula contains #REF!, #DIV/0!, #VALUE!, #NAME? or #N/A | Passed RC6+. **Violated** by Lite RC6 (ES formulas rewritten to #REF! when COM recreated the tables) |
| G14 | 06-20 RC5 · CHATGPT: Assurance must have at least one chart | Met in RC6 (2 charts) and RC15.4.5 (4). Assurance was dropped by design in Lite |
| G15 | 06-20 RC5 · USER: hands-free means no dialogs and no visible Excel until done | Met by RC5. Later **broken**: RC14 froze PowerShell; RC15.5.5 Clear white-screened |
| G16 | 06-21 RC8 · USER/CHATGPT: `errorStyle="stop"` written explicitly in the XML | RC8 claimed it but it was absent. RC9/RC13 claimed it. **Missing in RC15.3.** CHATGPT said RC15.4 resolved it on 06-23 11:28. **Still not serialized in RC15.4.5** (06-23 12:36) |
| G17 | 06-21 RC8: a live amber/gray fallback for unrecognised values | RC13 formula was inert (COUNTIF counted itself). RC15.3 had a typo ("," instead of blank). Correct from RC15.4/RC15.4.5 on |
| G18 | 06-21 RC8: a stacking gate (first entry stamped, newer above older, carried across reruns, no duplicates, follows POAMRowKey, carries to Baseline on closure) | RC8 "PASS" in selftest, but **failed in the real workbook**: no EvidenceVariantKey, so `_manual_state_from_row` returned None. Absent from RC13 Python |
| G19 | 06-22 RC9: workbook-level gate inspecting saved XML for named ranges, stop style, live conditional formatting and manual-state keys | Partly applied in RC9/RC10 |
| G20 | 06-22 RC10 · CHATGPT: `Folder.Files` must not depend on `qry_Parameters`, and nothing may be added that collides with source canonical columns | **Violated in RC10**. CHATGPT admitted both were already-learned guardrails. Named-cell paths came back in the RC12 audits and were rejected |
| G21 | 06-22 RC10 · CHATGPT: `qry_NormalizedSource` must guarantee every downstream canonical column | RemediationSteps was missing in RC10. Fixed with `fxEnsureColumns` and the alias pack |
| G22 | 06-22 RC10 · CHATGPT: fail if an output query is connection-only when it should load; hidden support outputs must load too | RC10 prod workbook output queries were Connection Only. RC15.2 had no queryTables. RC15.5.8 had none. Later superseded by the `pq_*` landing model and Lite direct-load |
| G23 | 06-23 RC10 · CHATGPT: hard gates (Compliance has no CVE/CCI column and has Control Reference and Compliance Title; Vuln has no Installed/Fixed/Justification; Host (IP); PPSM/App don't steal; macros aren't placeholders; outputs aren't connection-only) | All 11 RC13 gates passed (USER verification). **Regressed later**: Plugin Output / Evidence, Control Reference = Plugin ID, DB/App leaks, App header CVE |
| G24 | 06-23 RC13 · CHATGPT: RC14 fail gates (`.xlsx` when `.xlsm` requested; no vbaProject.bin/connections/queries; static POAM tables; VBA cards not embedded; no history-book argument; empty history after multiple runs; ES/Assurance without charts; compliance SLA by severity; inert amber; eMASS Plugin ID fallback) | RC14 hard-failed correctly, but on its own COM timeout. **History-book support was dropped again in V25** |
| G25 | 06-23 RC14.2 · CHATGPT: self-tests must not claim the COM/`.xlsm` path. Status must say "static PASS / native PENDING" | Mostly honoured afterwards ("not claiming native passed"). CHATGPT still claimed RC15.4 fixed errorStyle based on a static smoke test only |
| G26 | 06-23 RC15.2 · CHATGPT: PQ verification needs vba + connections + DataMashup; the customXml-readable-M check was relaxed | RC15.3+ |
| G27 | 06-23 RC15.3 · CHATGPT: hard gates for 4 ES charts, the Assurance sections, explicit stop style, the fallback amber formula, and hidden query tabs | RC15.4.5 had 8 charts, but its dashboards were generated values, not live |
| G28 | 06-23 RC15.4.5 · CHATGPT: fail if PQ output destinations lack the conditional-formatting contract | Never solved. The A1 collision → C6 → A3 duplicate tables → `pq_*` landing → Lite direct-load path stripped CF/DV (Lite RC6) |
| G29 | 06-24 RC15.4.5 · CHATGPT: File Manifest / source-path gate. DB rows with no DB source in the current folder is "stale output contamination" | Unresolved in RC15.4.5. The RC15.5.2/RC15.5.3 prod-only second-run test passed, but only in the sandbox |
| G30 | 06-24 RC15.4.5 · CHATGPT: active POAMs come from current-run evidence only. Absent rows go to Historic / Closed Candidate; reappearing rows are Reopened | RC15.5 claimed it. RC15.5.4 Run Ledger, Finding History and Historic Findings were empty. Lite has no history by design |
| G31 | 06-24 RC15.5.3 · CHATGPT: anti-regression gate script plus RUN001 mixed / RUN002 prod-only tests | Reported PASS. The user's RC15.5.4 prod workbook then showed DB rows leaking (27/17), Control Reference = Plugin ID on 345/347 rows, and 15 visible `qry_*` tabs |
| G32 | 06-25 RC15.5.8 · CHATGPT: no duplicate POAMRowKeys across visible POAM surfaces | Passed in the Python output. **Failed after PQ load** (40 duplicates): PQ parity with Python was broken |
| G33 | 07-08 Lite RC8 · CHATGPT: route reconciliation. Every active Source Pivot finding maps to exactly one expected output, otherwise ORPHAN/FAIL | Implemented in V25 RC1 / Lite V25 (route_exceptions 0 in sandbox and site metrics). Never proven on a refreshed site workbook |
| G34 | 07-09 Lite V25 RC2 · CHATGPT: pre-build VBA static integrity gate (no single-line If…ElseIf, Variant loop variables), then VBA read-back verification | First version **only checked string presence**, so invalid VBA passed. HF1 added read-back |
| G35 | 07-09 Lite V25 HF1/HF3/HF5 · CHATGPT: refuse to save when a required output is still a placeholder; pre-COM M integrity checks (balanced delimiters, sibling-binding commas) | Added after the user hit a missing-comma M syntax error. The HF5 refresh-gate model was rejected by the USER |
| G36 | 07-18 · USER: mashup-integrity gate plus static-fallback naming/stamp gate | Requested. Unanswered when the transcript ends |
| G37 | Standing CODEX gate (06-20 onward): no page-count regression (55+ page floor) | **Violated repeatedly**: V24.5 had 34 pp; RC5 187 → RC6 127 → RC7 59 pp; RC15.5.2 had 55 pp after 89–90 pp, which the USER called out. Recovered to 177 pp in RC15.5.3. 113 pp in RC15.5.5; 100 pp in Lite RC2 |

---

## 3. Test results reported

User-run results are marked. "Sandbox" means CHATGPT's own environment.

| Date · version | Result |
|---|---|
| 06-20 · V24.5 RUN-20260619 (USER) | 1,007 Source Pivot rows. A1–A3 blank. Readiness chart miswired. No connections.xml. Zero data validations. File Manifest, Finding History, Run Comparison and Manual State empty |
| 06-20 · V24.8 RC2 (USER) | The `.xlsm` would not open: no vbaProject.bin and an `.xlsx` content type (fake `.xlsm`). The user had also typed commands at the Python `>>>` prompt |
| 06-20 · V24.8 RC4 (USER) | Real `.xlsm`: vbaProject.bin and connections.xml present, queryTables MISSING |
| 06-20 · V24.9 RC1 (USER) | 9 visible tabs, data validation present, PPSM no longer consuming rows. 0 queryTables. 21 of 35 query cards were placeholders |
| 06-20 · RC2 (USER) | "Validate Workbook invoked. Complete workflow must run in local trusted workbook" MsgBox blocked PowerShell. 20 ES formulas and 29 ExecutiveSummarySource formulas. Still 0 queryTables. VBA strings said RC1 |
| 06-20 · RC2 (USER pasted verification) | `--history-book` fed Manual State only. RUN-002 was still all "New" with stable keys. Duplicate defs: build_executive_summary, write_workbook, run_forge |
| 06-20 · RC3–RC5 sandbox | Lifecycle New/Continuing/Closed Candidate PASS. Host aggregation PASS. CODEX 157 → 176 → 187 pp |
| 06-20 · RC4 RUN-001 (USER screenshot) | Status ACTIVE caused a native DV error on Application POAM M12 (also present in Source Pivot, eMASS and Finding History). RowFlag visible in T/V/X/R/AE |
| 06-20 · RC5 RUN-001 (USER) | 35 queryTables. 9 visible. Status 0 invalid. Counts: Source Pivot 855, Vuln 76, Comp 55, App 11, Baseline 32, PPSM 491. SLA cells were `IFERROR(COUNTIF(#REF!…),0)` = 0; the true values were 834/7/3/11/0 (Source Pivot) and 131/0/3/8/0 (grouped). No Assurance chart |
| 06-20 · RC5 CODEX (USER) | PDF table spillover and no DOCX. Format-repaired version: 119 pp |
| 06-20 · RC6 (USER pasted assessment) | PQ FindingHistory all New. RunComparison used an empty Previous table. FindingKey hashed. EVK keyspace mismatch |
| 06-20 · RC7 RUN-001 (USER) | 6 ES and 2 Assurance charts. SLA 131/0/3/8/0. Keys hidden. eMASS 174. Manual State: 174 rows, 0 EVK populated. 4 compliance FindingKeys and 2 baseline FindingKeys split across POAMRowKeys. Run Comparison blank |
| 06-21 · RC7 (USER test) | Status edit Open→Closed kept the red fill (static fill) |
| 06-21 · RC8 RUN-001 (USER) | No PQ M (DataMashup) embedded. Colours wrong. Status list held Justification values. Stacking did not append. CHATGPT: "RC8 should be rejected" |
| 06-22 · RC10 prod test (USER) | Formula.Firewall on qry_RawSource; the Ignore Privacy bypass did not help. Then "field 'Plugin ID' already exists". Then RemediationSteps missing. Then 36 queries all Connection Only. The user's own working query pack loaded all PQ |
| 06-23 · RC10 live (USER) | POAM queries showed "x rows errors" with no error detail. Compliance rows blank or holding CVEs. Macros were labels only |
| 06-23 · RC13 runner (USER) | "unrecognized arguments: --history-book --environment-name --system-owner --isso-issm --yes" |
| 06-23 · RC13 RUN-001.xlsx (USER verification) | 11 gates PASS, 633 PPSM overlay rows. Bugs: compliance SLA used severity; amber formula inert; eMASS used Plugin ID for 7 of 18 vuln rows. No history, an 18-row key-value ES, a 408-line runner |
| 06-23 · RC14 / RC14.1 / RC14.2 (USER) | PowerShell froze. PermissionError (locked `.xlsx`). Locked files could not be deleted. COM/VBE timed out after 120 s. Counts: source 1,003, vuln 164, comp 55, baseline 32, PPSM 633 |
| 06-23 · RC15 / RC15.1 (USER) | VBA embedded but no connections.xml. Then `pq_customXml_defs=False` hard fail |
| 06-23 · RC15.2 RUN-003 (USER) | First build with vba, connections and DataMashup. 13 queries, mostly fx helpers, no POAM queries. No queryTables |
| 06-23 · RC15.3 RUN-004 (USER) | 39 query connections, 30 sheets, 20 tables, 2 charts. After the user manually loaded queries: 11 queryTables, schema PASS, eMASS PASS, history PASS. Explicit stop missing; amber typo |
| 06-23 · RC15.4 (USER, twice) | "Open method of Workbooks class failed". Cause: the Assurance builder deleted rows after merged headers |
| 06-23 · RC15.4.3 (USER) | qry_eMASSExportPreview: "SourceSheet already exists" |
| 06-23 · RC15.4.5 RUN-008 (USER) | 44 PQ connections, 25 queryTables, 46 tables, 8 charts, DB POAM loaded. The 4th Refresh All froze on the largest folder; ESC opened the VBA debugger. Error Ledger empty. Stop style not serialized |
| 06-24 · RC15.4.5 (USER screenshots) | Query tabs had orange banding and no FORGE conditional formatting. DB Control Reference = 21156 while the evidence had noCCE:SQL6-D0-004500. RemediationSteps blank. DB rows present with no DB scans in the prod folder |
| 06-24 · RC15.5.3 (USER) | `native_prebake` Workbooks.Open failed. OP-HF1 then fell back: source 1,007, vuln 6, comp 35, db 28, app 67, baseline 39, queries 42, macros 0 |
| 06-24 · RC15.5.4 RUN-001 (USER) | 44 PQ. 17 visible sheets incl. 15 `qry_*`. 8 operator sheets missing. DB POAM held 27 vuln + 17 compliance. Greater Vuln 164 incl. 27 DB rows; Comp 55 incl. 17 DB. Control Reference = Plugin ID on 345/347 rows. `21156_V2`. App header CVE. Assurance said Visible=10 (actual 17). Ledgers empty |
| 06-24 · RC15.5.5 RUN-001 (USER) | 47 PQ connections. Data at C6 (not tables); conditional formatting tied to shifted ranges. Then "Next without For" in FORGE_ColorFix, and Clear white-screened Excel |
| 06-25 · RC15.5.8 RUN-001 (USER) | 45 connections. A1 tables. Vuln 129, Comp 37, DB Vuln 22, DB Comp 16, App 2, Baseline 30, Source Pivot 1,003, PPSM 633, eMASS 236. 0 duplicate keys. Control Reference = Plugin 0. No queryTables. Gates stale (PENDING-LOCAL) |
| 06-25 · RC15.5.8 RUN-loaded (USER) | 26 queryTables. PQ tables landed at A3/E3 under the empty Python tables. 40 duplicate POAMRowKeys. Control Reference = Plugin ID on 54/55, 17/17 and 31/32 rows. `_V2` suffixes. App header CVE. 29 visible sheets |
| 06-25 · RC15.5.9 / RC15.5.10 (USER) | Routing PASS. POAMRowKey and EvidenceVariantKeyList visible. Then `pq_*` stuck at "ExternalData_1: Getting Data…" / "Download did not complete". Record.FieldOrDefault failed in the user's Excel. RC15.5.10: keys hidden PASS; 15 landing tables. RC15.5.11 fixed a malformed fxFirstControlToken string |
| 06-25 · Lite RC1 (USER) | Crash at `lo.QueryTable.Refresh(False)` during PreBake |
| 06-25 · Lite RC2 RUN-001 (USER) | 24 connections, 5 bound tables. Vuln 72, Comp 40, App 11, Baseline 200, Raw 1,003, Seed 99. No conditional formatting or DV. ES thin. **On site: Raw Source did not run**; it read `tblRawSource` instead of the folder |
| 06-26 · Lite RC6 RUN-001 (USER) | 41 connections, 7 queryTables. Operator tabs hidden. ES #REF!. Conditional formatting and DV stripped. Colour macro failed. Clear left Source Pivot data |
| 06-26 · Lite RC8 RUN-001 (USER) | ES header wrong. ES numbers and graphs missing. App POAM: CVEs leaked into Synopsis. Sidebar counts survived Clear. Refresh itself succeeded |
| 07-08 · Lite RC8 RUN-002 PROD TEST extract (USER) | Compliance POAM held DCE/SSH/HTTP/SSL/HSTS info plugins though no compliance scans were in the folder. The Control Reference value was "2". App POAM held RHEL OS package findings. The Chromium plugin 325025 (CVE-2026-57991) was in App POAM, not Vuln. The Windows Defender "missing High" was later judged user error (frozen-pane scroll) |
| 07-09 · V25 RC1 sandbox (CHATGPT) | 5 visible sheets, 4 charts, no formula errors, 1,003-row RC8 raw regression, 39 PQ (Lite 40) |
| 07-09 · V25 RC1 files (USER pasted assessment) | 100 defs / 27 shadowed (Full); 113 / 34 (Lite). `vba_thisworkbook` returned "". FORGE_ColorControlledCell undefined. History CLI gone. Vuln PQ lost Vulnerability Id. Full and Lite identical |
| 07-09 · Lite V25 RC2 (USER) | VBA compile error (single-line If…ElseIf). Downstream tables were one-column A1:A2 placeholders; only Raw Source loaded |
| 07-09 · Lite V25 RC2 HF1 / HF2 (USER, x3) | source 1,003, vuln 159, comp 54, app 4, baseline 30, needs classification 0, route exceptions 0, 40 PQ, VBA integrity PASS. **Hard fail: qry_NormalizedSource direct-load refresh failed** (0x800A03EC). HF2 cause: a missing comma in M |
| 07-09 · Lite V25 RC2 HF4 (USER) | "no Macro issue but rows still dont load" (first HF4). The later HF4 was "mostly functional". HF5 "regressed AGAIN" |
| 07-18 · Lite V25 RC2 RUN-0005 / RETRY (USER) | Clear worked on the current-run tabs, but seed/user input did not stick for adding to the baseline. "Load for Prod" macro stuck at "Gathering data". No OLE DB connections created; PQ not bound to the sheets. Sanitize was then run. No mashup relationship (per the pasted review) |

---

## 4. Bugs and root causes; confirmed fixed or not

"Fixed" means the user later confirmed it, or a later inspection of a user-supplied workbook showed it fixed. "Claimed" means sandbox only.

- **Missing ES title banner** · V24.5 · cause: build started at A4. Fixed in V24.7; claimed after that.
- **Readiness Flags chart miswired** · V24.5 · cause: chart spec `(9,11)` pointed at the KPI rows. Fixed in RC2 per the RC7 inspection.
- **Fake `.xlsm`** · V24.8 RC2 · cause: renamed a macro-free package. Fixed in RC4 and confirmed by the user's RC4 file.
- **RC3 overcorrection** · RC3 output `.xlsx` + `.bas` only (manual import). Fixed in RC4 with the COM/VBE import.
- **Python ignored the CLI** · V24.7 · cause: hardcoded `/mnt/data`. Fixed in V24.8 with argparse.
- **queryTables claimed but absent** · V24.9 RC1/RC2 · cause: the inventory sheet and the gate were written from intent. Present in the user's RC5 file (35). In RC8 they were "structural only"; there was no DataMashup.
- **21 placeholder query cards** · RC1 · cause: the gate counted cards only. Fixed in RC2 (confirmed in the RC2 workbook).
- **Placeholder MsgBox macros blocked the hands-free run** · RC2 · fixed in RC3; the RC5 inspection showed the placeholder text gone.
- **Lifecycle always "New"** · RC2 · cause: the history-book was never read for Finding History; duplicate shadowing defs. Fixed in RC3 (sandbox) / RC6. Regressed in RC13, and in V25 (CLI dropped).
- **Host aggregation lost** · V24.x · causes: Source Pivot grain confused with POAM grain; EvidenceVariantKey drifted to include the host; append-corrections code pattern. Fixed in RC4 and confirmed in the RC5/RC7 workbooks. Lost again in RC15.5.x and restored in RC15.5.3.
- **PPSM consumed rows** · V24.8 RC4 · cause: Port/Protocol was classified as PPSM first. Fixed in V24.9 RC1 (confirmed). The PQ repair pack of 06-22 reintroduced a PPSM-consuming `onlyPpsm` branch.
- **Status ACTIVE in controlled cells** · RC4 · cause: no status normalisation. Fixed in RC5 and confirmed (0 invalid).
- **RowFlag visible / Status DV on support sheets** · RC4 · cause: rules applied by column name. Fixed in RC5 and confirmed.
- **SLA #REF! masked by IFERROR** · RC5 · cause: a bad `tblSourcePivot[SLAStatus]` reference. Fixed in RC6/RC7 (grouped POAM formulas, confirmed in RC7).
- **Assurance chart regression** · RC5 · fixed in RC6 (2 charts, confirmed in RC7).
- **External HistoryBook never created or appended** · RC5 · fixed in RC6 (sandbox smoke test only). Absent from RC13. Dropped from the V25 CLI.
- **Stacked comments not implemented** · RC5 · `_unique_join` only. "Restored" in RC6. Proven **not working** in RC8: `_manual_state_from_row` needed an EVK that the POAM sheets don't carry. RC9 keyed by POAMRowKey/ManualStateKey; no user test of this is recorded.
- **PQ FindingHistory all New; RunComparison empty Previous** · RC6 · fixed in RC7 cards (confirmed in the RC7 cards). Reverted by the 06-22 emergency pack.
- **FindingKey hashed; EVK keyspace mismatch** · RC6 · readable keys plus POAMRowKey and EvidenceVariantKeyList in RC7 (confirmed hidden in RC7).
- **Manual State EVK blank** · RC7 · fixed in RC8 (POAMRowKey, ManualStateKey).
- **Static fills (colour doesn't follow edits)** · RC7 · cause: `apply_cell_level_styles` ran once at generation (USER root cause). RC8 added conditional formatting but kept the static fills (RC8 rejected). RC9 used CF only. RC10 added a SheetChange macro. The RC10 workbook had column cellIs rules (RC12 assessment).
- **Status list blended with Justification values** · V24.8/V24.9 consolidation. Fixed in RC9: Status = Open (New)/Open/In Progress/Closed, Technical Dependency moved to Justification. Confirmed as intended in the RC13 verification.
- **Formula.Firewall** · RC10 · cause: `qry_RawSource` used `qry_Parameters` to reach `Folder.Files`. Fixed with a literal path injected into the query (the user's working pack, RC11+).
- **Duplicate column "Plugin ID already exists"** · RC10 · fixed by the `_Final`/remove/rename pattern.
- **Missing canonical columns (RemediationSteps)** · RC10 · fixed by normalisation guarantees plus `fxEnsureColumns` (RC13).
- **eMASS Table.Combine type pollution on empty sub-ledgers** · RC10 · fixed by typing the branches before the combine (from the user's pack).
- **Output queries Connection Only** · RC10 prebake · cause: Load To was not applied. Not fixed in Full FORGE; the `pq_*` landing model in RC15.5.9 was never proven on site. Lite used direct load.
- **fxNormalizeCAT defaulted Unknown to CAT II; SeverityWeight unknown = 1** · user pack / RC12 audits · fixed in the RC12/RC13 merge.
- **RC12 RawSource returned `Folder.Files` metadata only; hardcoded SLA date `#date(2026,6,22)`; FindingKey = Plugin + Host** · RC12 · rejected; RC11 base kept (RC13).
- **Rogue sheet "Query - Invoked FunctionfxRefreshDate"** · RC10 workbook · RC13 gate: none visible.
- **Compliance SLA used severity bands instead of CAT (I=30, II=90, III=180)** · RC13 · fixed in RC14 (claimed). No later confirmation is recorded.
- **Inert amber CF formula** · RC13 · then a typo in RC15.3 · correct in RC15.4.5 (confirmed in RC15.4.5 RUN-008).
- **eMASS Plugin ID used as CCI fallback** · RC13 · cause: Control Reference defaulted to the plugin and `''` is falsy. Fixed in RC15.2 (confirmed).
- **Explicit errorStyle stop missing** · RC8, RC15.3, RC15.4.5 · claimed fixed three times; not confirmed in a site workbook in these chats.
- **RC13 runner arguments mismatch the provided command** · RC13 · CHATGPT gave a prompt for "the intended fuller parser". Fixed with the compat runner and in RC14.
- **COM/PQ/VBA freeze and file locks** · RC14 · cause: refreshing and loading PQ inside hidden COM. RC14.1/RC14.2 hotfixes; RC15 limited COM to packaging only (no refresh).
- **Workbook.Queries without Workbook.Connections** · RC15 · fixed in RC15.1. **customXml-readable-M gate too strict** · RC15.1 · relaxed in RC15.2.
- **Thin PQ inventory (13 queries)** · RC15.2 · RC15.3 had 39 and RC15.4 had 43 (confirmed 39 in RC15.3).
- **Workbooks.Open failed** · RC15.4 · cause: Assurance build deleted rows after merged headers. Fixed in RC15.4.3. Workbooks.Open failed again in RC15.5.3; the cause was not identified, and OP-HF1 wrongly fell back to `.xlsx`.
- **eMASS "SourceSheet already exists"** · RC15.4.3 · fixed in RC15.4.4.
- **Refresh All freeze on large folders** · RC15.4.5 · cause: 44 connections with background=1 and 25 loaded queryTables fanning out. **Not fixed** in Full FORGE.
- **DB POAM stale/contaminated** · RC15.4.5 · cause: `_DatabaseOverlay` set by scanning all row text for DB words; greater POAM filters did not exclude overlays. Fixed in the Python output in RC15.5.8 (confirmed). **PQ parity failed** in RC15.5.8 RUN-loaded. RC15.5.9 claimed the PQ was fixed. The RC15.5.10 raw output showed routing PASS before any refresh.
- **Control Reference = Plugin ID** · RC15.4.5–RC15.5.4 · cause: `if fam == "Compliance" and not control: control = plugin`; Cross References not parsed. Fixed in Python in RC15.5.8 and in PQ in RC15.5.9 (claimed).
- **Plugin `21156_V2` / `245511.0`** · fixed by `normalize_plugin_id` (RC15.5.7(1)/RC15.5.8).
- **Plugin Output / Evidence label; App header CVE; visible keys** · repeatedly "fixed" (RC15.5.2, RC15.5.4) but still present. Confirmed fixed in RC15.5.8–RC15.5.10.
- **qry_* tabs exposed, operator sheets missing** · RC15.5.4 · cause: OUTPUT_LOADS was not used. RC15.5.5 used C6 landing zones (rejected) and RC15.5.8 went back to A1 tables.
- **"Next without For" in one-line VBA; Clear hang on million-row ranges** · RC15.5.5 · fixed in RC15.5.6/RC15.5.8 (HideSupportTabs also restructured).
- **RC15.5.7(1) crashes** · `data["Database POAM"]` KeyError and old sheet names · fixed in RC15.5.8, plus the Clear array index bug that let Compliance Baseline overwrite Application POAM.
- **PQ and Python parity broken** · RC15.5.8 · cause: the PQ M layer did not carry the Python fixes. RC15.5.9 claimed fixed; not confirmed after a refresh.
- **Record.FieldOrDefault fails in the user's Excel runtime** · RC15.5.10 · replaced by `fxRecordFieldOrDefault` (try/otherwise). Note: RC10 had already claimed to remove "Record.FieldOrDefault patterns", but the 06-22 repair pack used them throughout.
- **Malformed delimiter in fxFirstControlToken** · RC15.5.10 · fixed in RC15.5.11. Not tested afterwards.
- **Lite RC1 PreBake QueryTable.Refresh crash** · cause: an already-known freeze lesson repeated. RC2 quoted M fields `#"..."`.
- **Lite RC2 Raw Source read from a workbook table** · cause: over-compressed Lite. Fixed in Lite RC3 (`Folder.Files`), then the whole Lite RC1–RC3 branch was abandoned as stripped (989 lines / 19 PQ, against ~2,016 / 39).
- **Lite RC6 hid operator tabs, ES #REF!, CF/DV wiped** · cause: COM deleted and recreated the tables. Fixed in Lite RC7/RC8 (sandbox only).
- **Compliance contamination from bare numeric aliases ("2") and full-row keywords** · inherited `find_family` (Compliance checked first) plus a permissive Control Reference parser plus severity→CAT amplification. Fixed by the V25 pattern-validated references and provenance; the 1,003-row sandbox regression passed. Site confirmation is pending because PQ never loaded.
- **ApplicationOverlay from the word "Application" in paths** (Chromium/Edge) · fixed in V25 with provenance-first routing (sandbox).
- **Vulnerability Id duplicating CVE** · fixed in V25.
- **RemediationSteps blank** · cause: no "Steps to Remediate" alias, and the V25 fallback was not persisted. Fixed in V25 RC1 regen; the inference hierarchy came with `fxInferRemediation` (sandbox).
- **Header-presence provenance in the unioned Raw Source** · found by CHATGPT during the Lite V25 build; fixed with value-aware `fxDetectProvenance`.
- **V25 RC1 shadowed defs; empty `vba_thisworkbook`; undefined FORGE_ColorControlledCell; history CLI dropped; Vulnerability Id lost; Full equal to Lite** · the Lite V25 RC2 consolidation fixed Lite (0 shadowed). **Full V25 was never rebuilt.**
- **Lite V25 RC2 VBA ElseIf / loop-variable compile errors** · the "fix" did not land in the generator. Fixed in the 13:34 reissue and HF1.
- **PreBake swallowed refresh failures; called a nonexistent macro; dependency order inverted (Route Reconciliation / ES Source before their inputs)** · fixed in HF1.
- **qry_NormalizedSource direct-load failure** · HF1 cause was not identified. HF2 cause: a missing comma between `Make` and `Out`. Fixed in HF3; not confirmed on site (the next user report concerned HF4).
- **Two different files both named HF4** · the first deleted ListObjects, ran `ws.Cells.Clear()` and then skipped the refresh, so rows were empty. The later `hf4(1)` preserves Python rows and adds a dormant QueryTable binding with no refresh in PreBake ("python_populated_binding_dormant"). CHATGPT confused the two and built HF5, which forced the refresh and regressed. Disposition: the later HF4 is the "frozen base".
- **RUN-0005 (07-18)** · stuck at "Gathering data", PQ not bound, no mashup relationship, and baseline seed / user input not persisted. Root cause per the pasted review: connections without a dataMashup relationship. **Open when the transcript ends.**

---

## 5. Missteps

These cover claims later proved wrong, regressions, gates that passed while the thing was broken, and scope drift.

- 06-20 V24.5 · CHATGPT gate reported PASS-DESIGN while the title was null and a chart was miswired.
- 06-20 V24.6 → V24.7 RC1 · CHATGPT claimed a "rebuild from full master" with dual lane, query cards and full runbooks. Its own review ten minutes later found it "STRUCTURAL REBUILD ONLY".
- 06-20 V24.8 RC2 · shipped a fake `.xlsm`, which Excel refused to open. RC3 then overcorrected and removed the previously working automatic VBE import.
- 06-20 V24.9 RC1–RC8 · repeated "QueryTables structural PreBake PASS: 35", while user files had 0 queryTables (RC1, RC2) or no M payload (RC8). The OpenXML Parts Inventory sheet asserted parts that did not exist.
- 06-20 RC2 · "Lifecycle Movement restored" was visual only; every run was still "New".
- 06-20 RC2 · stale VBA identity: RC1 strings inside RC2.
- 06-20 RC3 · host aggregation and other doctrine were found to have been silently removed. CHATGPT named the pattern "component-persistence failure during rebuilds: gates check presence not behavior."
- 06-20 RC5 · the formula error was masked by IFERROR, so SLA = 0 while the gate passed.
- 06-20 RC5/RC6/RC7 · CODEX page count fell from 187 to 127 to 59 pp; RC5 shipped without a DOCX and with PDF table overflow.
- 06-20 RC6 · CHATGPT reported "stacking restored". RC8 proved stacking never ran in the real workflow.
- 06-21 RC8 · claimed stop-style validation, live colours and stacking; all failed in the user's workbook ("RC8 should be rejected").
- 06-22 RC9/RC10 · Status/Justification churn introduced during the V24.8/V24.9 consolidation was admitted.
- 06-22 RC10 · regressed two already-learned PQ guardrails (firewall, column collision). CHATGPT admitted both.
- 06-22 RC10 · the prod day was turned into manual query patching. USER: "manual editing defeats the purpose of the prebake".
- 06-22 · the 14-query repair pack (a) reverted PQ lifecycle and RunComparison to non-logic, (b) brought back a PPSM-consuming branch and content-keyword family routing (the later contamination vector), and (c) used Record.FieldOrDefault despite the RC10 claim. It was delivered in an unreadable format, against the per-query block standard.
- 06-22 · CHATGPT diverged from the user's working query set instead of adopting it as the baseline; admitted afterwards.
- 06-23 RC13 · CHATGPT's runner prompt used arguments the runner didn't accept ("That error is on me").
- 06-23 RC13 · a 408-line stabilisation runner silently dropped history, lifecycle, stacking, ES charts and the `.xlsm`. This was scope drift presented as progress.
- 06-23 RC14–RC14.2 · CHATGPT blamed a "fragile locked-down workstation" when the cause was its own COM-refresh architecture. CHATGPT: "I framed the failure wrong"; "should not have claimed self-test success".
- 06-23 RC15.4 · claimed both the errorStyle and amber fixes from a static smoke test. Stop style was still not serialized in RC15.4.5. RC15.4 also failed to open in Excel.
- 06-23 RC15.4 · CHATGPT offered to roll back to RC15.3 instead of fixing RC15.4. USER: "I already have RC15_3. I want a working 15_4."
- 06-23 · doctrine drift on the ES chart count: 6 charts in RC2–RC7, then 4 charts accepted as doctrine on 06-23 from the user's recollection.
- 06-24 RC15.4.5 · CHATGPT first framed stale DB rows as possibly valid history, then reversed after the USER stated the current-run doctrine ("my prior framing was too broad"). The DB POAM was first designed as an overlay that kept rows in the greater POAMs; reversed the same day.
- 06-24 RC15.4.6 · the "full upgrade" delivered only the Clear macro. CHATGPT: "Mostly just the Clear". RC15.5 then claimed everything; the USER found gaps the same hour (app headers, plugin capture, control reference).
- 06-24 RC15.5 · treated "RC15.4.7 full master" as the base, but RC15.4.7 is never shown as delivered in either transcript.
- 06-24 RC15.5.2 · CODEX shrank to 55 pp. USER: "you continuously cant keep up with the codex". Host aggregation was lost again and restored in RC15.5.3.
- 06-24 RC15.5.3 · reintroduced the PowerShell wrapper, multiple Python files and a static template. USER: "you are already regressing". OP-HF1 then silently fell back to `.xlsx` with no PQ or VBA ("Did you forget the core components…").
- 06-24 RC15.5.4 · CHATGPT claimed DB/App were excluded, Control Reference fixed, keys hidden and Vulnerability Id in place. The user's workbook showed all of these still broken, plus 15 visible `qry_*` tabs.
- 06-24 RC15.5.5 · the C6 landing-zone design distorted the operator surface; one-line VBA compile error; Clear hang.
- 06-25 RC15.5.7 · two different files circulated under the same name (one without the DB split, one with it). The Runbook text still pointed at `rc15_4_5.py`, and Assurance hardcoded `required_queries = 39` against 44 actual.
- 06-25 RC15.5.8–RC15.5.11 · the Python output passed while the PQ lane did not match it. The Full FORGE `pq_*` landing model was never proven on site before the Lite pivot.
- 06-25 Lite RC1–RC3 · "Lite was treated like a shortcut". About 989 lines and 19 PQ against about 2,016 and 39; Raw Source read a workbook table; PreBake QueryTable.Refresh came back (a known freeze lesson).
- 06-25 · CHATGPT shipped a CODEX "V24.9 RC15.5.11 + Lite RC2 Reconciled Full Master" built on top of the Lite RC2 that broke on site the same day.
- 06-26 Lite RC6 · COM table recreation hid the tabs, broke the ES (#REF!) and stripped CF/DV.
- 07-08 · CHATGPT overreached on a three-sheet extract (header-loss and colour findings, later withdrawn) and conflated the Defender and Chromium findings. Its filter-remanence theory was also withdrawn.
- 07-09 V25 RC1 · presented as a "major-version rebuild of the mature lineage". It was a stack of appended patch layers with shadowed definitions, an empty ThisWorkbook, history removed and Full equal to Lite. CHATGPT: "I should not have represented those files as clean V25 builds."
- 07-09 Lite V25 RC2 · claimed the VBA fix but the generator still emitted the bug ("That was my error"). The integrity gate checked strings only. The same filename was reissued with different contents. CHATGPT: "I violated the anti-regression rule", changing the VBA module, the PreBake refresh and the load order without need.
- 07-09 HF1/HF2 · the HF2 diagnosis named helper failure; the real cause was a missing comma. CHATGPT: "my previous HF2 diagnosis… was wrong".
- 07-09 HF5 · built on a misread of the wrong HF4 file and reintroduced the failing refresh boundary. USER: "your hf5 regressed AGAIN". CHATGPT then admitted conflating the two HF4 files.
- Cross-cutting · CHATGPT repeatedly answered "done" with only sandbox static checks, while every native `.xlsm`/PQ/VBA result came from the user's runs.

---

## 6. Architecture decisions and reversals; the Lite split

### Decisions and reversals
- **Python is the reference lane; PowerShell is a launcher only** (06-20 V24.8). The wrapper was optional from 06-20. On 06-24 the USER made **one Python, one CODEX, one command** the standard and rejected the wrapper.
- **`.xlsm` creation** (06-20 RC3/RC4): the RC3 `.bas` sidecar was reversed to automated COM/VBE import (pywin32, Trust access to the VBA project). RC14 tried injecting PQ and VBA plus a live refresh in COM, and froze. RC15 (06-23) limited COM to **packaging only, no PQ refresh during generation**. RC15.4.5 code comment: "do NOT call QueryTable.Refresh… during generation". Lite RC1 and Lite V25 HF5 broke this rule and failed; the later HF4 went back to it (a dormant binding).
- **Native PQ embedding**: OpenXML structural parts (V24.7–RC8) → COM `Workbook.Queries.Add` (RC9) → Queries plus Connections (RC15.1). Load models in sequence:
  - all queries connection-only and Python-populated tables (RC15.3, user-approved);
  - manual Load To on new `qry_*` tabs (RC15.4.5; A1 collision with the Python tables);
  - C6 landing zones (RC15.5.5, rejected);
  - A1 tables with no bound queryTables (RC15.5.8);
  - hidden `pq_*` landing tables plus the macro `FORGE_RebuildOperatorsFromPQLanding` (RC15.5.9–RC15.5.11, Full);
  - **direct PQ load onto operator tables** (Lite RC6 onward; USER: "different approach… I think its welcomed");
  - a dormant binding over Python-populated rows (Lite V25 HF4 later version);
  - on 07-09 the USER asked for the first-run PQ Load To onto the proper sheets, like Lite RC8.
- **Lane priority**: until 06-22, Python first and all lanes equal (parity). From 06-22/06-23 (prod blocks macros) it became **PQ-first, POAM-primary, MacroAssist-secondary**. Macros stay in Full FORGE.
- **Dashboard values**: static Python values (V24.9 RC1) → formula-driven ExecutiveSummarySource (RC2) → static again (RC13/RC15.x) → live via the hidden `Executive Summary Source` PQ table (Lite RC9 / V25).
- **Routing doctrine changes**:
  - PPSM consuming rows → PPSM overlay only (V24.9 RC1).
  - Precedence Compliance > Vulnerability > App (secondary) > PPSM > Unknown (06-23).
  - DB/App as overlays that keep rows in the greater POAMs (RC15.4.5, 06-23) → **reversed** on 06-24 to "domain first, then finding type": scoped Database and Application POAMs, greater POAMs General only.
  - DB POAM single (RC15.4.5) → split into DB Vulnerability and DB Compliance (RC15.5.5, USER).
  - V25 (07-09) → **provenance-first**: "classify the scan source, not the subject of the finding". Application only on AppSec provenance. DB becomes a Technical Domain with no separate DB POAM in the V25/Lite profile. Catchall: Needs Classification / Informational Only. Route Reconciliation added.
- **Keys**: readable composite FindingKey (pre-V24) → hashed (RC6) → readable again (RC7). POAMRowKey = FindingKey + normalised Plugin Output (RC4). ManualStateKey = POAMRowKey (RC8/RC9). Lite replaces the manual-state carry-forward with a **Baseline Seed** (07-18 USER review).
- **History**: read-only `--history-book` (RC5) → HistoryBook create/append plus Archive (RC6) → dropped in RC13 → restored in RC14 → current-run-only active POAMs plus Historic Findings (RC15.5) → **Lite/V25: Compliance Baseline is the only retained history** (`--baseline-book`; the history CLI was removed).
- **Status list**: 7 values (V24.8/V24.9) → Open (New)/Open/In Progress/Closed (RC9). Technical Dependency → Justification. Justification removed from the Vuln POAM (06-23).
- **CODEX formatting**: inline PQ/VBA/Python in cards (V24.8 RC2), Installation Order merged into Query Cards (V24.9 RC1), a standalone PQ+Macro code-card document (RC11), "focus only on CODEX DOCX + runner" (RC15).

### Exactly when and why FORGE Lite split from Full FORGE
- **When**: 2026-06-25 11:53 (USER), in chat B, right after the user tested Full FORGE RC15.5.10/RC15.5.11. Those tests showed hidden `pq_*` landing tables stuck at "Getting Data…", Record.FieldOrDefault incompatibility, a malformed M token, and stale gates.
- **Base**: the USER named **`forge_v249_rc15_5_8.py`** as "the last seemingly working version" and asked to keep RC15.5.11 for now. Lite RC1 was derived from RC15.5.8 (12:00).
- **Why (USER's stated rationale)**:
  - Prod is **one-time runs** where only PQ runs.
  - Macros are a standby option.
  - Only the Compliance Baseline needs to persist.
  - Everything else (ledgers, Assurance, other baselines and deltas) adds no value for prod.
  - Each run can wipe fresh while keeping Compliance POAM ↔ Baseline interactivity in PQ logic.
- **Implicit why (the transcript record)**: the full Full-FORGE stack (44–48 queries, landing/rebuild macros, history, Assurance) kept failing to refresh reliably on site, while the operator needed a working prod workbook.
- **What Lite RC1 dropped** (CHATGPT 06-25 12:00):
  - Assurance Dashboard, Run Ledger, Finding History, Run Comparison, Error Ledger, PQ Validation Ledger.
  - eMASS Export Preview, PPSM Pivot.
  - The hardware/software/PPSM/cloud/STIG/CCB delta baselines.
  - The **DB split POAMs**.
  - It kept ES, Vuln, Compliance and Application POAMs, Compliance Baseline, and hidden Raw Source, Baseline Seed and Lite Config.
- **Unintended drops (fixed later)**: Lite RC1–RC3 also stripped the normalisation engine (19 PQ against 39). Missing helpers: fxEnsureColumns, fxFirstAny, fxFirstField, fxFirstText, fxSafeColumn, fxHostIPJoin, fxNormOutput, fxMakeFindingKey, fxMakeEvidenceVariantKey, fxParseDate, fxSLADays, fxSLAStatus, fxSeverityWeight. Raw Source folder ingestion was replaced by a workbook table.
- **Lite doctrine (CHATGPT 06-25 22:54 / 06-26 12:11)**: "a **doctrine-specific distribution profile of full FORGE, not a separate simplified engine**". "Lite should only simplify the workbook footprint", never the columns, grouping or normalisation. This was rebuilt as the Lite RC4 full-derived carve-down, then Lite V25 RC1 (40 PQ, 0 lost).
- **Later Lite V25 additions**: hidden Executive Summary Source, Source Pivot, Normalized Source, Needs Classification, Route Reconciliation, Color Matrix, Dropdown Selections (10 hidden sheets). There is no Full V25 equivalent, because the "Full" V25 RC1 file was itself Lite-shaped and was rejected.
- **V25 naming**: "FORGE V25.0 RC1" (07-09 00:29) was a single-run, five-visible-sheet model, the same as Lite. The 07-09 USER audit showed Full and Lite were functionally identical. CHATGPT's plan was for Full V25 to restore the RC15.5.8 Greater-FORGE surfaces (DB split, Source Pivot, PPSM, eMASS, Assurance, ledgers, history/manual CLI) with V25 routing on top. **That rebuild never happened** in these chats.

---

## 7. State at the end and recommended next steps

### State when chat B ends (2026-07-18, no assistant reply)
- **Full FORGE**: the last Full build is V24.9 RC15.5.11 (06-25). It has never been confirmed refreshing on site. RC15.5.8 is the user-named "last seemingly working" Full lineage: its Python output was correct, its PQ lane did not match. The Full V25 rebuild was planned on 07-09 and never delivered.
- **FORGE Lite**: the frozen base is **Lite V25.0 RC2 HF4, the later variant** (`files/forge_lite_v25_rc2_hf4(1).py`, BUILD_NAME "…Python data preserved in cells; dormant QueryTable binding…"). It is "mostly functional" per the USER. The other file with the same name (`forge_lite_v25_rc2_hf4.py`, "…Removed synchronous QueryTable.Refresh…") is the destructive variant, because it runs `ws.Cells.Clear()`.
  - The 07-18 RUN-0005 still failed in three ways:
    - PQ was not bound and sat at "Gathering data", with no mashup relationship.
    - Baseline seed / user input was not persisted.
    - Load for Prod did not work.
  - Lite V25 HF4 still has 9 references to the DB-split sheets (residue in the Python data model).
- **Open USER asks from 07-09 and 07-18**:
  - remove redundant prebake macros;
  - Sanitize clears the test Compliance POAM and Baseline;
  - first-run PQ Load To onto the proper sheets (RC8 style);
  - possibly a standalone Compliance Baseline table instead of PQ;
  - an ES PQ that generates a proper ES;
  - the mashup-integrity gate;
  - a static-fallback naming/stamp gate;
  - CODEX §47/§48 content and a populated Defect Register;
  - wire up or disable the stub VBA;
  - a **FORGE LITE DOCTRINE** addendum;
  - an updated CODEX that includes Lite.
- **CODEX**: the last full documents are RC15.5.5 (113 pp) and "RC15.5.11 + Lite RC2" (100 pp, 06-25). There is no CODEX for V25 or Lite V25.

### Recommended next steps (from the record)
1. Freeze `forge_lite_v25_rc2_hf4(1).py` as the Lite base. Give it a unique build ID, a SHA, and never reuse a filename. Change only the defect boundaries the USER named.
2. Add the mashup-integrity gate and an "is the PQ actually bound and populated" gate that checks a user-refreshed workbook, not the sandbox.
3. Settle the Lite load model once: either the RC8-style first-run Load To onto the operator sheets, or Python rows plus a dormant binding. Then make Clear/Sanitize and Baseline Seed persistence match that model. Test Baseline Seed persistence with user input across two runs.
4. Rebuild the ES as a PQ-generated, live surface: Distinct-Plugin metrics, 4 charts, header that persists after refresh.
5. Write the Lite Doctrine addendum: sheet list, the 40-query and helper inventory, Baseline Seed in place of ManualStateKey, provenance routing, catchall, reconciliation. Then regenerate the CODEX, with no page regression and every claim matching the code.
6. Decide the future of Full FORGE separately: either a Full V25 built from the RC15.5.8 surfaces plus the V25 engine, or a deliberately frozen V24.9 RC15.5.8/RC15.5.11. Full FORGE needs PQ↔Python parity tests on a refreshed workbook before any new feature.
7. Make process controls hard rules:
   - one definition per function or query (enforce the shadow-def gate);
   - behaviour gates rather than presence gates;
   - never claim a native result from the sandbox;
   - use the user's last working artifact as the base;
   - change the engine without reinventing the shell.

---

## 8. CODEX / DOCTRINE notes

- **What the CODEX is** (CHATGPT doctrine dump, 06-23 01:17): FORGE = *Federated Operational Remediation Governance Engine*. It began as the "ACAS POAM Hybrid / Standalone Toolkit" (guides, runbooks, playbooks, tracker guidance), and that "guide" became the **FORGE CODEX**, "the authoritative technical implementation guide, not a compressed release note".
- **CODEX rules stated across both chats**:
  - Title format "FORGE CODEX V X.x RC X" with the expanded name underneath.
  - Full runbooks, playbooks and specs integrated.
  - PQ inline, one query per section.
  - Real VBA modules inline.
  - Python inline or as a synced appendix.
  - Query Cards carrying Order, Query, Type, Paste/Build Location, Load, DependsOn, UsedBy, Purpose, Validation Checkpoint, Expected Output and Actual Code (Installation Order merged into the cards, V24.9 RC1).
  - A rendered, colour-filled Group|Value|Fill|Font Color Matrix with no sample column.
  - Dropdown and validation rules.
  - A component-persistence assessment.
  - **No page-count regression** (55+ floor; RC5 had 187 pp).
  - "Tracker Guidance" visual style: light gray code blocks, no outline, landscape for wide tables.
  - "The CODEX should not say a thing exists if the workbook only contains labels/placeholders."
  - Future Pathways (M365, Power App, AWS/GovCloud, app/container/cloud, DB inventory, AI Assist) live in the CODEX, not in workbook tabs.
- **"Doctrine"** in these chats is the consolidated rule set in CODEX §-numbered sections. Section numbers are cited: §6, §11, §15, §19, §21; the user's review cites §47/§48 and the Defect Register. The doctrine dump lists: lanes, the lessons-learned table, sheet purposes and columns, the PQ load contract, routing, grouping, Status/Justification/Severity/CAT/SLAStatus lists, colour intents, cell-level flags, the manual update workflow, history and trends, compliance baseline logic, the baseline expansion, Assurance components, charts, CODEX traits, and the release-gate fail list.
- **CODEX vs DOCTRINE**: they function as one artifact. The doctrine is the normative rules section of the CODEX, and the CODEX is meant to be doctrine plus implementation (code cards, runbooks). The USER asks for them separately ("Generate the Full Forge Codex… Also update the Doctrine", 06-25; "Create FORGE LITE DOCTRINE… either write a real LITE addendum to the CODEX… or fold LITE's real behavior back into the main doctrine", 07-18). That treats the doctrine as a section or addendum *within* the CODEX, not a separate document. The recurring failure was the CODEX drifting from the code: stale `.xlsm` guidance in V24.8 RC2, "jibberish" POAM query cards (06-23 USER), the Validation Checklist naming removed sheets, the Runbook pointing at the wrong runner, and Lite left undocumented ("an undocumented fork").
- **Doctrine rules added in this period**:
  - Never rename a file to `.xlsm` without real VBA; extended to PQ by the USER on 07-18.
  - PQ-first / POAM-primary / MacroAssist-secondary.
  - Literal folder path in `qry_RawSource`; `_Final` canonical columns.
  - Load To contract; hidden does not mean connection-only.
  - Vulnerability POAM covers the current run only; Compliance Baseline persists forever.
  - Domain first, then finding type (06-24) → provenance first (07-09).
  - "Classify the scan source, not the subject of the finding."
  - Catchall = Needs Classification.
  - Remediation inference never proves a finding's family.
  - Lite = a distribution profile of Full FORGE that simplifies the footprint, not the engine.
  - Python guarantees a populated workbook; PQ is embedded and bound for refresh after open; macros are standby.
  - Inherit the proven runtime shell and change the engine underneath it.
- **CODEX versions produced in these chats, with page counts**:

  | Version | Pages | Version | Pages |
  |---|---|---|---|
  | V24.5 | 34 | V24.9 RC6 | 127 |
  | V24.7 RC1 | 71 | RC7 | 59 |
  | V24.8 RC1 | 59 | RC8–RC11 | not stated |
  | V24.8 RC2 | 72 | RC11 standalone PQ+Macro code cards | not stated |
  | V24.9 RC1 | 134 | RC13, RC14, RC15, RC15.3, RC15.4, RC15.4.3 | not stated |
  | RC2 | 149 | RC15.4.5 full code cards | not stated |
  | RC3 | 157 | RC15.4.6 | not stated |
  | RC4 | 176 | RC15.5 | 89 |
  | RC5 | 187 (format repair: 119) | RC15.5.1 | 90 |
  | | | RC15.5.2 | 55 |
  | | | RC15.5.3 / RC15.5.4 | 177 |
  | | | RC15.5.5 | 113 |
  | | | RC15.5.11 + Lite RC2 | 100 |

  There is no CODEX for V25 or Lite V25.
