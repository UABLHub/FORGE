# FORGE specification documents: digest

Scope: the markdown conversions of the spec, CODEX, guide and test-note documents in `chatgpt/script_improvement_suggestions/files`, `chatgpt/prod_testing_issues/files` (CODEX RC3.5.6 Patch 3), `chatgpt/v24_5_executive_summary_issues/files` (RC12 assessment) and `gemini/forge_cloud_migration_ai_integration.md`. I checked duplicates with `cmp`/`diff`. The V20 copies (`(1)`, `(2)`), Merged Rulebook `(1)`, `POAM testing(1)` and all four `POAM_Tracker…` copies are byte-identical. CODEX RC3.2 `(2)` = prod `(3)`. CODEX RC3.2 ` (1)` is the same document without §4.2 (the indicator flags table).

The Gemini capture is truncated at 49,978 of 515,074 characters. Only the first two Gemini answers and the start of the RC2 stress test were readable. Section 5 is based on that portion.

Each document's own production-authority claim is given in brackets, because it flips between versions.

---

## 1. Document inventory (rough chronological order)

| # | Document | Version | Date stated | Type | Governs | Size (md) |
|---|---|---|---|---|---|---|
| 1 | `POAM_Tracker_M365_PowerQuery_Guide (2)` | pre-v16 (Master_POAM_Tracker) | none | Guide | Early no-script M365/PQ tracker (pre-FORGE) | 14 KB / 398 ln |
| 2 | `ACAS POAM EXCEL ONLY` | v14 template | none | Guide (no-admin PQ setup) | Standalone Excel/PQ (proto-Lite) | 22 KB / 677 ln |
| 3 | `README_Workflow` | "v3" processor | none | README | Python `Process-Scans.py` + 5-pathway guide | 10 KB |
| 4 | `README_TRUEBUILD_v16_2` (+ `PACKAGE_MANIFEST.json`) | v16.2 | manifest 2026-06-05 | README | Python TRUEBUILD + Level-1 PQ | 2 KB |
| 5 | `POAM testing` | v17.1 Standalone | none | Test notes (chat transcript) | Standalone Excel/PQ | 74 KB / 2,749 ln |
| 6 | `ACAS_POAM_v19_Unified_Implementation_Guide` | v19 RC1 | none | Guide | All pathways [Python = primary writer] | 38 KB / 1,305 ln |
| 7 | `ACAS POA&M V20 Solution Technical Rulebook` | V20 | none | Rulebook | Method-agnostic (all pathways) | 15 KB / 1,024 ln |
| 8 | `ACAS_POAM_V21_Engineering_Rulebook` | V21.0 | 2026-06-07 | Rulebook | Full [Python-first primary] | 90 KB / 1,232 ln |
| 9 | `ACAS_POAM_V22_1_Engineering_Rulebook` | V22.1 | 2026-06-08 10:30 | Rulebook | Full ("Solution 1") [Excel+PQ primary; Python = test harness] | 24 KB / 336 ln |
| 10 | `ACAS_POAM_V22_2_Rulebook_Engineering_Implementation_Guide` | V22.2 "Frozen Architecture" | none | Rulebook outline (one page) | Full | 1 KB / 102 ln |
| 11 | `ACAS_POAM_V22_2_MASTER_ENGINEERING_SPECIFICATION_FULL` | V22.2 | 2026-06-08 | Rulebook / spec (the de-facto doctrine) | Full [Excel+PQ primary] | 86 KB / 940 ln |
| 12 | `ACAS_POAM_V22_2_Merged_Authoritative_Rulebook` | V22.2 merged | none | Rulebook + implementation guide | Full [Excel+PQ primary] | 59 KB / 960 ln |
| 13 | `POAM Test2` | V22.2 All_In_One_Section1.m | none | Test notes (chat) | Full V22.2 PQ install | 37 KB / 1,698 ln |
| 14 | `FORGE LIGHT TESTING DAY ONE` (embeds FORGE_lite V22.2 RC1 build guide) | Lite V22.2 RC1 | none | Test notes + Lite guide | Lite | 192 KB / 7,734 ln |
| 15 | `Lite testing Day 3` | Lite / CODEX V22.2 RC2.2 | none | Test notes | Lite | 18 KB / 696 ln |
| 16 | `FORGE_CODEX_V22_2_RC3_2_FULL_MASTER` | V22.2 RC3.2 | 2026-06-13 | CODEX | Titled Full, but Lite scope in practice (current-run baseline, "Lite History") [no Python assumed; Excel+PQ ± macros] | 89 KB / 1,796 ln |
| 17 | Gemini review of `FORGE_CODEX_V22_2_RC2` (+ Lite RC2 guide, Day One notes) | CODEX RC2 | none | External review | Full + Lite | 51 KB captured (truncated) |
| 18 | `FORGE_CODEX_V22_2_RC3_5_6_FULL_MASTER_PATCH3_INTERCHANGEABLE` | RC3.5.6 Patch 3 | none | CODEX (aligned after the fact to the Python Patch 2) | Full [Python primary/reference; PQ/VBA/M365/AWS only after parity] | 33 KB / 728 ln |
| 19 | `FORGE_RC12_Assessment_CorrectedCode` | RC12 (reviews RC10 workbook, RC11 PQ doc, RC12 pasted code) | none | Code assessment that cites the "doctrine" | Full PQ workbook (V24.x line) | 28 KB / 574 ln |

Companion code referenced by the specs: `ACAS_POAM_PowerQuery_CORRECTED.m` (header says **v17.1**), `ACAS_POAM_Persistence.bas` (assumes the **v19** layout) and `bake_powerquery_into_seed.py`. The V22.2 Merged Rulebook ships these as its "complete code". The .m file contains no NEW-Open, no key sanitization, no CVE explosion and no Justification.

---

## 2. Canonical business rules and how they changed

"Latest" means the latest document in this set: RC12 for the PQ line, RC3.5.6 for the Python line. The V22.2 Master Spec is the last complete rules document.

### 2.1 Production authority and pathways
- v19: Python is the primary writer; PQ, VBA and M365 are parallel pathways.
- V20: method-agnostic; every pathway must produce identical output.
- V21: Python-first. Standalone Excel is the fallback; PQ is secondary; VBA optional; M365/DB/AWS future.
- V22.1 and V22.2: **Excel + Power Query is the production system of record.** Python only builds, validates, migrates and regresses. "The rulebook, not Python, is the authoritative source of business logic."
- CODEX RC3.2:
  - Four pathways: Local Excel, M365 Power Automate, M365 Power App, AWS.
  - Local Excel has four operating models: A = PQ only (.xlsx), B1 = PQ + macro assist, B2 = macro-led with PQ staging, C = macro-only.
  - PowerShell is enablement only. Python is "not assumed".
- CODEX RC3.5.6: **reversed again.** The Python runner is the "primary/reference implementation" and canonical logic "lives here first". PQ, VBA, M365 and AWS count as interchangeable only after row-count/hash parity with Python.
- Prod environment, as stated in the task: only Excel/PQ refresh runs; Python and macros are blocked.
- **Contradicts the user's Day 3 notes:** "Macros is working on Prod site" / "Macros works locally". Needs confirmation.

### 2.2 Routing (vuln vs compliance vs other)
- **v14 / Excel Only:** Compliance if Cross Refs contains "CAT #" or "STIG-ID", or Type = compliance. Vulnerability if CVE or Type is active/passive. Otherwise Needs Review.
- **Tracker guide:** split on the Type column or on compliance engine plugin IDs 21156/21157/24760/66758.
- **v19–V22.2:** compliance markers are CAT #, STIG-ID, Rule-ID, Vuln-ID, or Type = compliance. Otherwise vuln if CVE or Type active/passive/agent. Otherwise Needs Review. V21+ adds platform classification with priority Plugin Family > STIGID/RuleID > Plugin Name > Description/Output > filename > hostname. **Database wins over Windows-looking hostnames.**
- **Compliance POAM:** FAILED + MANUAL only. PASSED goes to the Compliance Baseline Repository (V21+). Before that it was excluded, or kept only with `--include-passed`.
- **CODEX RC3.2:**
  - Adds source families ACAS Port Scan (plugins 11219/10335/14272/34220 or "PORT" in text), Application Scanner, ACAS Compliance and ACAS Vulnerability, plus a ViewPreset.
  - **Precedence: Port > App > Compliance > Vuln.**
  - Unknown app schemas get "Needs Mapping".
- **RC3.5.6:** family = Application if "APPLICATION NAME"/"CONTAINER IMAGE"/"PACKAGE NAME". Otherwise Compliance if CAT, STIG, CCI- or COMPLIANCE appears anywhere in the row blob. Otherwise Vulnerability. **The PPSM query is filtered on "PORT" in Plugin Output/Synopsis.**
- **RC12 (current):**
  - PPSM is an **overlay**: Port OR Protocol OR SourceFamily = PPSM. It does not consume primary rows.
  - Compliance POAM = Status ≠ Closed AND Severity ≠ Low.
  - Compliance Baseline = Low OR Closed OR PASSED.
  - This prevents double listing.

### 2.3 Compliance severity → result (Low = Passed, Medium = Manual, High = Failed)
- **Stable from V20 onward:** "Result: FAILED" or Severity High → FAILED. "Result: WARNING" or Medium → MANUAL. "Result: PASSED" or Low → PASSED. Unknown → Needs Review. Plugin-output text takes precedence over severity.
- The rule holds in the Tracker guide ("High = Failed, Medium = Manual Check, Low = Passed"), README_Workflow, V21, V22.x, Lite RC1 and RC12 (the `Severity<>Low` filter).
- **Medium = MANUAL must stay POA&M-eligible and carry notes forward.** This is repeated in every rulebook.
- **Deviation:** RC3.5.6 `fxNormalizeCAT` turns the word HIGH/MEDIUM/LOW into CAT I/II/III. `fxNormalizeSeverity` back-fills severity from CAT. This conflates ACAS severity with STIG CAT.

### 2.4 CAT rules
- Parse CAT from Cross References. Accepted forms: `CAT #II`, `CAT|II`, `CAT:II`, `CAT II` (V22.2 adds colon/all delimiters for all three).
- **Check in the order CAT III → CAT II → CAT I**, because "CAT I" is a substring of the others. Stated in V20, V21, V22.x, the Tracker guide, Lite RC1 and RC12.
- **Missing CAT → "Unknown" and Needs Review. Never default to CAT II** (V20 onward).
- Violations:
  - Excel Only v14 defaulted to CAT II and derived CAT from vuln severity.
  - README_Workflow says older versions parsed `CAT|` instead of the real `CAT #`.
  - **RC3.5.6 PQ and VBA check CAT I first**, so CAT II and CAT III come out as CAT I: the exact bug V20 warned about. RC12 reports `fxNormalizeCAT` III→II→I as correct, so it was fixed again by RC11/12.

### 2.5 Key model

| Era | FindingKey | Instance / row / state keys |
|---|---|---|
| Tracker guide (pre-v16) | `Host ID-Plugin` (instance-level) | — |
| v14 Excel Only | `VUL\|Plugin\|CVE`, `COMP\|Plugin\|STIG ID` | POAM ID by index |
| v17.1 as shipped (per v19) | vuln key without platform; compliance key = PluginName + whole Cross-Ref blob (unstable) | — |
| v19 | `VUL\|Platform\|PluginID\|CVE-or-PluginName`, `COMP\|Platform\|STIG-ID\|Rule-ID\|CAT` | InstanceKey `Platform\|Host\|IP\|PluginID\|CVE` (or STIG/Rule/CAT) |
| V20 → V22.2 | same as v19 | InstanceKey `Platform\|Host\|IP\|FindingKey`; V21 adds RepositoryKey and RunID |
| V22.1/V22.2 additions | sanitize each component (pipe → hyphen, CR/LF/TAB → space, trim, collapse); **mandatory CVE explosion** (one record per CVE) | de-dup InstanceKeys after explosion |
| CODEX RC3.2 | `VUL\|PluginID\|CVE-or-PluginID`, `COMP\|PluginID\|CCI\|RuleID`, `APP\|Scanner\|Package\|FindingID`, `PPSM\|PluginID\|Asset` (**no Platform, no CAT**) | **EvidenceVariantKey** = first 500 chars of uppercased evidence. Manual State joins on FindingKey + EVK |
| RC3.5.6 | `SourceFamily\|PLATFORM\|PluginID\|PrimaryReference` (first CVE-/CCI- token or "NOREF"); compliance adds `\|CAT\|Title[:120]` so umbrella plugins 21156/21157 do not collapse | **No CVE explosion** (first reference only) |
| RC11/RC12 (current PQ) | `fxMakeFindingKey` = `SourceFamily\|PluginID\|ReferenceValue\|CAT\|Title[:180]` (family- and title-aware) | **POAMRowKey** = `FindingKey\|POAM\|` + first 500 chars of normalized Plugin Output. **ManualStateKey** fallback chain ManualStateKey → POAMRowKey → FindingKey\|EVK. RC12's pasted `PluginID_Host(IP)` key was rejected |

Contradictions:
- The **format of the key changed four times.** Each time, carry-forward across versions breaks, and every rulebook says that must never happen.
- Platform is in the key in V19–V22.2, absent in RC3.2, and back in RC3.5.6.
- CVE explosion is mandatory in V22.x. RC3.5.6 takes the first reference only. Gemini flagged explosion as inflating counts by up to 30× per finding.

### 2.6 Host aggregation and plugin-output grouping
- **v19–V21:** one POAM row per FindingKey, with Hosts, IPs and Distinct Host/IP Count joined with ", ". The DueDate anchor is the earliest FirstObserved across the group.
- **V22.1/V22.2:**
  - a single stacked "Host (IP)" column;
  - **distinct host count moves to the Pivot/Dashboard, not the POAM**;
  - Plugin Output is "aggregated by FindingKey";
  - the Spec says to truncate Host (IP) with a Finding History reference if it gets too long.
- **CODEX RC3.2 (evidence-variant grouping):** the Application POAM groups by about 13 columns including Evidence and EVK, with Asset joined by "; ". That means one row per distinct plugin output.
- **RC12 (current):**
  - same finding + same normalized Plugin Output (500 chars) across hosts = one POAM row (POAMRowKey);
  - the column name must be "Host (IP)" (doctrine §6);
  - the RC10 workbook used "Hosts"/"Host" and was ruled non-compliant.
- **Contradiction:** V22.2 groups at FindingKey level, which merges output variants. RC3.2 and RC12 split rows by output variant.

### 2.7 SLA table

| Source | Critical | High | Medium | Low | Info | CAT I | CAT II | CAT III | Unknown |
|---|---|---|---|---|---|---|---|---|---|
| Tracker guide, README, v19 → V22.2 Spec | 21 | 21 | 45 | 180 | 180 | 30 | 90 | 180 | no due date / Needs Review |
| **RC3.5.6 (latest stated)** | **15** | **30** | **90** | 180 | **365** | 30 | 90 | 180 | **365** |

- **DueDate** = MIN(FirstObserved across the group's instances) + SLA days.
- Never use LastObserved, scan date or workbook date. The README's processor measured against the latest scan date, so it differs.
- V22.1+: when Status = Reopened, the anchor is **RecurrenceStartDate**.
- Store DueDate as a real Excel date.
- **SLA status bands:**
  - v19 → V22.2: overdue < 0; Due Soon ≤ 5; Near Due ≤ 15; On Track ≥ 16; blank date = No Due Date.
  - RC3.5.6 and RC12 ("doctrine §11"): **Due Soon < 5**, Near Due 5–15.
  - RC12 adds Closed/Completed/Satisfied → "Closed".
- Never hardcode the reference date. RC12 Bug 1: `#date(2026,6,22)`.
- **Contradictions:**
  - The SLA day values differ (21/45 vs 15/30/90/365) with no changelog entry. The user needs to decide which is canonical.
  - CODEX RC3.2's Application POAM sets Due Date to today + 30 and SLA to "On Track".

### 2.8 Status and Justification model
- **V19/V20:** a single Status with 10 values: Open, In Progress, Pending Validation, Technical Dependency, Accepted Risk, Closed, Reopened, False Positive, Not Applicable, Needs Review.
- **V21:** split into **Status** (Open/Closed), **Workflow** (In Progress / Pending Validation / Reopened / Needs Review / Technical Dependency) and **Disposition** (Remediated / Accepted Risk / False Positive / Not Applicable / Superseded), plus a transition matrix.
- **V22.1/V22.2 (canonical):**
  - **Status** = NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed.
  - **Justification** (required when compliance Status = Closed) = Remediated, Accepted Risk, False Positive, Not Applicable, Superseded, Technical Dependency.
  - Technical Dependency is a Justification, not a Status.
  - Gate: `JustificationMissingOnClosed = 0`.
- **CODEX RC3.2:** Justification also applies to the Application POAM.
- **RC12:** the **Vuln POAM must not have a Justification column.**
- **Contradiction:** the RC3.5.6 VBA Status dropdown merges both lists into one 13-value Status list.

### 2.9 Lifecycle (NEW-Open, Reopened, RecurrenceStartDate, closure)
- **NEW-Open** (V22.1):
  - a key never seen before;
  - auto-promotes to Open on the next run;
  - shown as Open fill with yellow font.
- **Merged V22.2 §9.2** defines the mechanism: a pre-pass promotes carried NEW-Open rows to Open, then assigns NEW-Open to keys absent from history and manual state.
- **Reopened:** a closed or absent finding returns (V21: Workflow = Reopened). Manual reopen takes precedence over auto-closure. Closed → Open or Pending Validation directly is not allowed.
- **Closure:**
  - V20: the key existed before and is now absent → Closed, Actual Completion = run date, closure reason "Not Observed In Current Scan". Accepted Risk, Not Applicable and False Positive are never auto-closed.
  - V21: **scope-aware** — no closure outside the platform, source type and audit family that the run actually scanned. It works at instance level and finding level, and closed rows persist. Run Ledger operations: Dry Run, No Closure, Ignore/Restore Run, Rollback, Rebuild.
  - RC3.5.6 adds: detect a replayed input by file hash and do not append history; block empty runs unless `AllowEmptyRun`; Source Pivot and Compliance Baseline cover the **current run only**.
- **Lite RC1:** no history, so no lifecycle beyond NEW-Open. In Day 3 everything reverted to NEW-Open.

### 2.10 Needs Review
- **V20:** a separate tab. Each row carries SourceFile, Row, Reason, raw fields and a Suggested Fix.
- **V21 onward:** Needs Review is a state, not a tab. **The whole row is orange (ED7D31) except the cells that have their own colours.**
- **Routing is exclusive:** a row in Needs Review is not counted in Finding History or the baseline.
- **Triggers:** missing Host, IP, PluginID, Severity or FirstObserved; a bad date; compliance without CAT, STIGID or RuleID; unknown SourceType; key collision.
- **README_Workflow** adds conservation of rows: Rows In = Vuln + POA&M + Passed + Needs Review, reconciled per file.
- **RC3.2** adds "Needs Mapping" (application rows) and a ⚠ reachability/credential flag.
- **Day 3:** the whole-row orange did not work beyond the prefilled rows.

### 2.11 Colours ("Option A" palette)
- **Stable fills:**
  - Severity: Critical 800000, High FF0000, Medium FFC000, Low 00B050, Info 808080.
  - CAT: I FF0000, II FFC000, III 00B050, Unknown 808080.
  - SLA: OVERDUE FF0000, Due Soon 800000, Near Due FFC000, On Track 00B050, No Due Date 808080.
  - Status: NEW-Open FF0000 with **yellow FFFF00 font**, Open FF0000, In Progress 5B9BD5, Pending Validation FFC000, Reopened C00000, Needs Review ED7D31, Closed 808080.
  - Justification: Accepted Risk 7030A0, False Positive A64D79, Not Applicable BFBFBF, Remediated 808080, Superseded 808080, Technical Dependency FFC000 (V22.2).
- **Technical Dependency** was a Status coloured 4472C4 in V19/V20.
- **Rules:** use solid cell fills plus conditional formatting for later edits. Banding must not override risk cells. **No green-on-green default table style** (Day 3).
- **Contradictions:**
  - **Font on amber and light-grey cells:** black 000000 in V20 → V22.2 (and in the spec the user pasted on Day 3), **white FFFFFF in CODEX RC3.2 and RC3.5.6.**
  - The RC3.2 `FormatField` VBA matches substrings: "OPEN" also hits "REOPENED"/"NEW-OPEN", and Critical is painted C00000 instead of 800000. It disagrees with the CODEX's own matrix.
- **Additions:**
  - RC3.2: flags ⚠ ED7D31 (reachability) and ! FFC000 on the remediation cell (new remediation).
  - RC12: a fallback amber FFF2CC for unrecognized values, a `Workbook_SheetChange` live recolour, and data-validation errorStyle = stop.
- **Dropdowns:** Status, Justification, Severity, CAT, SLAStatus (V20+). Headers and dropdown cells are centred and bold (Day 3, RC3.2).

### 2.12 Required sheets
- **V20:** 17 tabs plus up to 15 per-platform tabs.
- **V21:** 12 visible tabs: Exec Summary, Assurance Dashboard, Vuln POAM, Comp POAM, Current Findings Explorer, Vuln Baseline Repo, Compliance Baseline Repo, Closed Findings, Finding History, ReadMe, Run Ledger (hidden), support tabs.
- **V22.2 (8 visible):** Executive Summary, Vulnerability POAM, Compliance POAM, Current Findings Pivot, Compliance Baseline Repository, Finding History, Assurance Dashboard (absorbs Validation, Manifest, Run Ledger, Import/Trend History, Color Legend), ReadMe.
  - Hidden support tabs: Pivot Source, Exec Summary Source, Trend History Source, Validation Source, Run History Source, Lookup Lists.
  - **The Vuln Baseline Repository is removed.**
- **V22.1 contradicts V22.2:** it lists Run Ledger as visible (9 tabs).
- **Lite RC1:** Raw Source, Source Pivot, Vulnerability POAM, Compliance POAM.
- **CODEX RC3.2:** Raw Source, Source Pivot, Vuln/Comp/Application POAM, Compliance Baseline (current run), PPSM Pivot, Manual State, Lite History, eMASS Export Preview, dashboard sources.
- **RC3.5.6 (18 sheets, enforced by `RunParitySelfCheck`):** Executive Summary, Raw Source, File Manifest, Source Pivot, Vulnerability/Compliance/Application POAM, Compliance Baseline, PPSM Pivot, Manual State, Lite History, Finding History, Run Ledger, Run Comparison, eMASS Export Preview, Assurance Dashboard, Color Guide Matrix, ReadMe.
- **RC12:** the RC10 workbook has 29 sheets and 36 PQ connections.
  - Missing: qry_ErrorLedger, qry_PQValidationLedger, fxSeverityWeight.
  - Rogue visible sheet: "Invoked FunctionfxRefreshDate".
  - RC11 defines six reserved baseline-delta queries (§30–35).
- **Net:** the tab set grew back from 8 to about 18–29, reversing V22.2's "eight visible tabs only".

### 2.13 Required columns
- **v14/v17 22-column POAM** (the schema the user asked for in POAM testing): POAM ID, Plugin ID, CCI, Synopsis, Plugin Output, Severity, CAT, RemediationSteps, AssignedTo, Status, Milestones and Updates, New Milestone/Update, Hosts, Distinct Host Count, TargetCompletion, LastModified, DueDate, SLAStatus, ActualCompletionDate, Admin Comments/Evidence, New Admin Comment/Evidence, FindingKey.
- **V22.2 Vuln POAM:** POAM ID, Plugin ID, Plugin Name, CVE, Severity, Plugin Output, Remediation Steps, Host (IP), Status, Assigned To, Due Date, SLA Status, Target Completion, Actual Completion, Last Modified, Milestones & Updates, Admin Comments & Evidence, FindingKey (hidden).
- **V22.2 Compliance POAM:**
  - POAM ID, Plugin ID, Synopsis, **Control Reference** (STIG ID, Rule ID and CCI stacked), **CAT** (standalone), **Severity (Result)** (e.g. "Medium (MANUAL)"), Plugin Output, Remediation Steps, Host (IP), Status, Justification, Assigned To, Due Date, SLA Status, Target/Actual Completion, Last Modified, Milestones & Updates, Admin Comments & Evidence, FindingKey.
  - The one-page V22.2 outline has 19 fields without POAM ID. The Merged and Spec versions add POAM ID but still call it "19-column". The Spec's test table says "19/20-column".
- **Staging columns (New Milestone/Update, New Admin Comment/Evidence):**
  - V19–V21: kept; a macro or the next run commits and stacks them newest-on-top with a `[YYYY-MM-DD USER]` stamp.
  - **V22.2 Master Spec: removed** ("not part of the V22.2 POAM schema").
  - **Merged V22.2 §13 still keeps them.** The two V22.2 documents contradict each other.
- **Compliance Baseline (V22.2):**
  - Benchmark/Audit Name, Benchmark Version, ACAS Policy Name, Scan Type, Audit File, Audit Date, Platform, Host (IP), Plugin ID, Synopsis, Control Reference, CAT, Severity (Result), Status, Justification, **Completion Group**, FindingKey.
  - Completion Group values: Complete-Passed, Complete-Closed w/ Justification, Open-Failed, Open-Manual, Open-Needs Review.
  - STIG Completion % per Benchmark + Version.
- **RC12 (current):** the Compliance POAM must use Control Reference, not CCI, and must have a **Compliance Title** column. Hosts is renamed Host (IP).
- **Application POAM (RC3.2):** POAM ID, Scanner, Scan Type, Application, Asset, Plugin ID, Finding Title, Finding Identifier, Severity, Status, Source Status, Affected Component, Remediation Steps, Evidence, Due Date, SLA Status, the manual fields, FindingKey, EVK.
  - If remediation is blank, it is derived as "Upgrade X to Y".

### 2.14 eMASS fields
- **First appears:** in the Day 3 notes (G) and in CODEX RC3.2.
- **Preview headers:** Ready for eMASS, eMASS Status, Vulnerability Description, Source Identifying Vulnerability, Resources, Scheduled Completion Date, Completion Date, Milestone Description, Mitigation, Comments, External UID, Source Tab, Source POAM ID.
- **Behaviour:**
  - on demand and macro-assisted;
  - must never block refresh or save;
  - binding to the official template is future work, pending the site's exact headers.
- **RC3.5.6:** eMASS Export Preview is a required sheet.
- **RC12:**
  - `qry_eMASSExportPreview` is the PQ version; a Prep() helper normalizes the schema before combining.
  - "Satisfied" is accepted as a Closed alias.
- **Not specified anywhere:** an authoritative eMASS column list. No document gives the official eMASS template columns.

### 2.15 Executive Summary and Assurance (brief)
- **V20:** a metadata block, 16 KPIs and 8 charts. Overdue-by-Platform has a single series; the trend chart plots only FindingRows and OVERDUE.
- **V22.1/V22.2:** 15 ordered sections:
  1. system/ownership header (System Name, ISSM, ISSO, AO, …)
  2. benchmark/scan info
  3. KPI cards (Open Vulns, Open Compliance, NEW-Open, Overdue, Closed This Run, Needs Review)
  4. run delta
  5. risk posture
  6. SLA health
  7. trends
  8. platform ranking
  9. ownership
  10. aging (0-30/31-60/61-90/91-180/180+)
  11. top findings
  12. STIG completion
  13. compliance decisions
  14. data integrity
  15. run governance (at the bottom)
- **Validation gates** must be computed, never self-attested.

---

## 3. CODEX and DOCTRINE: what each document says

### What the documents say
- **Rulebook lineage (V20 → V22.2 Spec).** None of these uses the word "CODEX" or "doctrine". They say "the rulebook is authoritative; all implementations must produce identical outputs" (V22.1, V22.2 outline, Merged).
  - The **Master Spec** calls itself "the merged engineering baseline. Implementations, workbook templates, Power Query packages, VBA modules, Python test harnesses … shall be validated against this document. Any future change must update the requirements traceability matrix and acceptance test plan before implementation."
  - In function, this is the doctrine.
- **CODEX RC2 / RC2.2 / RC3.2.**
  - RC3.2 describes itself as a "self-contained implementation master … restores step-by-step procedures, inline M query and VBA code, color matrix, operating models, pathways, roadmap".
  - Packaging rule: "all core M query and macro code must appear inline under the relevant procedure and also in the all-in-one code TXT."
  - It calls the colour matrix a "Permanent CODEX standard".
  - Its §8 "Dropped Components Backport" admits that newer CODEX versions had lost the colour matrix, the pathways and the step-by-step detail.
  - So the CODEX is the build/implementation manual: procedures + code + standards.
- **User's own statement (Day 3).** "Major details are missing from Forge lite v22_2_rc2_2 Manual Build Guide and Forge Codex v22_2_rc2_2. I had to track down the ACAS_POAM_V22_2 Master Engineering Specification Full **which all parts are supposed to be incorporated in the codex**."
  - The user intended the CODEX to be a superset: the full spec plus code.
- **CODEX RC3.5.6 Patch 3.** "The previous RC3.5.6 CODEX artifact was not fully aligned with the Patch 2 executable corrections. This Patch 3 CODEX alignment closes that documentation gap … it does not change the tested Patch 2 Python executable."
  - Here the CODEX is documentation written after the code. Rules were "codified in CODEX" from the Python fixes, which reverses V22.2's "rules before implementation".
- **RC12 assessment (V24.x line).** This is the only document that uses **"doctrine"**.
  - It cites it as a section-numbered rules standard: §6 schema/column naming ("Host (IP)"), §11 SLA bands, §15 Run Ledger tab, §21 release gate ("Error ledger: No row-level errors"; release blockers such as "RawSource triggers Formula.Firewall" and "stacked updates overwrite prior updates").
  - It treats the "RC11 PQ doc" (code cards §1–35) as "the authoritative source for the complete production query set".
  - The doctrine document itself **is not in this set**.
- **Gemini.** It reviewed "FORGE_CODEX_V22_2_RC2". At that time the CODEX contained Python (`read_prior_state`) plus PQ, so RC2 still carried the Python engine; RC3.2 dropped it.

### How they relate in practice
- **Doctrine** is the rules (what and why: keys, SLA, routing, colours, schema, gates). It descends from the Rulebook/Master Spec.
- **CODEX** is the implementation master (how: procedures, inline M/VBA/Python, operating models).
- **Neither was generated from the other, and they drifted.** Examples:
  - CODEX RC3.2 keys omit Platform and CAT, against the spec.
  - CODEX RC3.2 font colours are white, against the spec.
  - RC3.5.6 SLA days, CAT order and Status list differ from the spec.
  - The CODEX lost spec sections the user had to recover by hand.
- **By RC12 the split is explicit:** doctrine = rules and gates; RC11 code doc = code cards. The word CODEX no longer appears there.

### Recommendation: two layers, one generated from the other, not one document
1. **Keep a single Doctrine** as the only place where business rules live. It should be short, versioned, and have numbered rule IDs.
   - Put its tables in data form (YAML/CSV): SLA, palette, dropdowns, key formulas, routing, required sheets and columns, release gates.
   - Reason: every regression in this history happened because rules were retyped into a new CODEX or guide and quietly changed. Examples: CAT order, SLA days, font colours, key format, dropped staging columns, the colour matrix lost.
2. **Make the CODEX a build output, not hand-written.** Render it from the Doctrine data files plus the actual code files, embedded verbatim from the repo.
   - Include a traceability table: rule ID → code location → test gate.
   - Reason: the CODEX's job (step-by-step install with full inline code) is real and the user needs it for no-admin prod builds. But hand-maintained CODEXes repeatedly shipped stubs, truncations ("remaining code is in …txt") and summaries.
3. **Do not merge them into one document.** They change at different rates, and the user and auditors read them for different purposes. A merged 90 KB document is what produced the padded, self-contradicting V21/V22.2 Spec/Merged trio.
4. **Add an automated parity check** that fails the build if a CODEX table or code constant (palette, SLA, dropdown lists, key builder) differs from the Doctrine data. This enforces "they must be the same" without having one document.
5. **Profiles.** Keep **Full and Lite as profiles of the same Doctrine.** Lite is a declared subset (rule IDs marked Full-only or Lite), not a separate rulebook. Lite RC1 and CODEX RC3.2 silently redefined keys and scope.

---

## 4. Quality problems in the documents

### Boilerplate and padding
- **V21 Appendix I:** 25 rows that each read "Pass/Fail | Evidence required in Assurance Dashboard or test report".
- **V22.2 Spec §26 traceability matrix:** every row reads "Pass required for build acceptance".
- **V22.2 Spec §25 acceptance table:** pre-filled "PASS" in every row. That is self-attestation, which its own §16/§19 forbids.
- **V21 and the Spec:** a placeholder table of contents ("Use Microsoft Word: References > Table of Contents…").
- **CODEX RC3.2 and RC3.5.6:** empty HTML `<table>` shells with 1% columns used as callout boxes.
- **README_TRUEBUILD and the manifest:** claim "validated" (8 charts, 0 formula errors), but the v17.1 standalone could not even reach Level 1 in POAM testing.

### Repeated content and appendices
- **CODEX RC3.2:** Appendix A (lines 966–1674 of 1674, about 45%) repeats every inline code block from §6. The repeated code includes the same stubs.
- **V21:** each topic appears twice in the appendices: Python (A and J/K), Standalone (B and N), PQ (C and L), VBA (E and M), M365/AWS (F and O/P), tests (G, I and U).
- **V22.2:** the Master Spec and the Merged Rulebook are two ~60–86 KB documents covering the same ground with small differences, plus a third one-page outline.
- **Lite RC1:** each of the 4 queries re-embeds the full helper set (Clean, FirstPresent, DateValue, ContainsAny, TokenAfter, CAT, Result…), about 250 lines × 4 ("no helper functions" was a deliberate firewall workaround).
- **Duplicate files:** six exact duplicate .md files and three copies of the bake script.

### Stub or incomplete code
- **CODEX RC3.2:**
  - `FORGE_CaptureManualState` and `FORGE_ReapplyManualState` are comments only ("Implementation pattern: …") in both the procedure and the appendix. This is why status edits reverted to NEW-Open on Day 3.
  - `FORGE_MacroOnly_BuildAll` is a single MsgBox.
  - `"[truncated in procedure view]"` markers.
  - There are no Vulnerability or Compliance POAM queries at all, only Application POAM, Compliance Baseline and PPSM.
  - The Application POAM hard-codes Due Date = today + 30 and SLA = "On Track".
  - `FORGE_UpdateDashboards` calls four subs that are never defined.
- **CODEX RC3.5.6:**
  - `CaptureManualState` and `ReapplyManualState` just `Debug.Print`.
  - `FORGE_ExpandSupportedFiles` and `FORGE_GroupToPOAM` are called but not defined.
  - "remaining code is included in FORGE_ALL_IN_ONE…txt" (not in the document).
- **RC12 pasted code** (per the RC12 assessment):
  - `qry_RawSource` returns `Folder.Files` metadata, not rows;
  - `fxEnsureColumns` assumes columns already have canonical names;
  - the reference date is hard-coded.
- **Lite RC1 / RC2** (per Gemini):
  - `Output = Table.SelectColumns(Combined, …)` throws away the whole normalization result;
  - an untyped `#table({"SourceFile"},{})` empty fallback;
  - `TokenAfter` misses the `STIG:` and `Rule:` forms.
- **Excel Only v14:**
  - "Replace A4 with a dynamic reference…" left in a formula;
  - DueDate and SLAStatus emitted as empty text;
  - a Status formula uses non-canonical values ("Closed - Mitigated", "Risk Accepted").
- **V22.2 Test2 bundle:** helper bodies shipped without function signatures, so `fnConfig` gave "'setting' wasn't recognized" and `fnFirstPresent` was pasted as a query, not a function.

### Rules ahead of code
- **V22.1/V22.2 mandate** NEW-Open, CVE explosion, sanitization, scope-aware closure, Run Ledger ignore/rollback/rebuild, STIG Completion, Completion Group, the Assurance Dashboard and computed gates.
- **The only shipped M is v17.1**, which has none of them. The Merged Rulebook nonetheless says it "ships complete code".
- **V21's Python flags** (`-IgnoreRun`, `-RebuildHistory`, `-ClosureScope`) are specified with no code shown.
- **The RC12 doctrine gates** require `qry_ErrorLedger` and `qry_PQValidationLedger`, which were absent from the RC10 workbook.

### Contradictions (see §2 for detail)
- Production authority: Python → Excel/PQ → no Python → Python.
- The Vuln Baseline Repository: mandatory in V21, removed in V22.
- The Status model: single → 3-field → single + Justification → merged 13-value dropdown.
- New Milestone staging columns: the Spec removes them, the Merged Rulebook keeps them.
- Run Ledger: visible tab (V22.1) vs absorbed into the Assurance Dashboard (V22.2) vs its own tab again (RC12 "doctrine §15").
- SLA days and the Due Soon boundary.
- CAT check order (RC3.5.6).
- Amber font black vs white.
- Key format (four versions).
- CVE explosion vs first reference only.
- "19-column" schema that has 20 columns.
- "Assigned To" listed twice in Merged §13.
- Engine name: "Full" (RC3.2) vs "Federated" (RC3.5.6) Operational Remediation Governance Engine.
- Firewall advice: global "Always ignore Privacy Levels" (Excel Only, Lite) vs a literal path or true parameter (Spec, RC12). Gemini flags the global setting as a security risk.

---

## 5. Gemini's main critiques and recommendations (review of CODEX RC2, truncated capture)

- **Positioning.** FORGE's niche is a single zero-install, no-admin, air-gap-friendly artifact. It combines converter, persistent tracker and executive/assurance reporting across vulnerability and compliance. Comparable tools split those roles: Vulnerator is a converter; STIG Manager + C-PAT and OpenRMF track; eMASS is the system of record. The trade-off is that persistence and write-back must be engineered, not inherited from a database.
- **Python `read_prior_state` overwrite bug.** Manual state is keyed by `str(FindingKey)` while the Compliance Baseline is unique by (FindingKey, Audit File, Host (IP)), so hosts overwrite each other's justifications. Fix: a composite key or a separate `manual_baseline` dictionary.
- **Untyped empty-table fallbacks.** `#table({}, {})` and `#table({"SourceFile"},{})` break downstream column references on empty or first runs. Fix: an explicit typed schema template.
- **Excel's 1,048,576-row limit.** Accumulating Finding History and the Compliance Baseline overflows quickly (2,500 hosts × 300 rules = 750 K rows per scan; 3,000 × 400 = 1.2 M). There is no pruning, rolling archive or split-file threshold.
- **No concurrency control.** There is no multi-analyst locking or conflict resolution. Divergent copies get blindly overwritten, so manual evidence is lost silently.
- **Lite schema collision.** The normalization record re-adds columns that already exist (SourceFile and others), which causes "column already exists". This matches the Day One failures.
- **Lite normalization discarded.** The final `Output` points back at `Combined`, so all parsing is thrown away.
- **Token mismatch.** `TokenAfter` misses `STIG:` and `Rule:`, so every compliance row becomes "missing STIGID/RuleID" and the POAM is empty.
- **CVE explosion inflates counts.** One finding with 30 CVEs becomes 30 rows and skews executive metrics.
- **Process gaps on Day One.** Downstream queries were built on top of a broken normalization layer. The global "Ignore Privacy Levels" fix weakens data boundaries. Users kept hitting the "connection-only" trap.
- **Roadmap:**
  - S2 asset/software baseline: plugins 20811, 12634, 45432; `tblAssetInventory` keyed `Platform|Host|IP` with deltas.
  - S3 cloud posture: Security Hub, Inspector and CloudTrail JSON; an AssetID/ARN-capable InstanceKey.
  - S4: a headless central parsing service, with Excel as a web-query front end.
- **AI:**
  - Now, offline: a local LLM (Ollama with Llama-3 or Mistral) for structured extraction from Plugin Output, plus help regenerating regex/M when DISA formats change.
  - Future, in an enclave: AWS Bedrock (Claude/Nova) to draft POA&M milestones and justifications, and Amazon Q / RAG over the baseline and the STIG library to detect drift.
- **Intermediate M365 stage:**
  - Keep the workbook in a SharePoint library and do **not** split it into SharePoint Lists (5,000-item view threshold).
  - Use Power BI (Web/SharePoint connector) on `tbl_ExecutiveSummarySource`, the trend source and the POAM tables: KPI cards, a trend line, a Platform × Severity matrix, scheduled refresh.
- **PPSM / port scans.**
  - Isolate plugins 11219, 10335, 14272 and 34220 into `stg_RawPortScans`.
  - Split Plugin Output on newlines into Host × Protocol × Port.
  - Maintain a manual `tbl_AuthorizedPPSM`.
  - A **left anti-join** gives unauthorized ports, routed to the Assurance Dashboard.
- **Cloud target and features to add locally.**
  - Cloud target: S3 landing bucket → Lambda Python parser → RDS/Aurora PostgreSQL (Assets, Vuln Findings, Compliance Baseline, Action Ledger) → API Gateway → a model-driven Power App on Dataverse plus Power BI.
  - Features to add locally now: `.ckl` STIG checklist parsing (ElementTree), a static CCI → NIST 800-53 mapping table, and later CVE → CPE ↔ STIG linkage so one systemic issue is not counted twice.

---

## 6. Testing-day notes: what the user saw

### POAM testing (v17.1 Standalone Excel / Level 1)
- The user asked for click-by-click "baby steps". The assistant restarted at step 1 even though the config table already existed.
- `Formula.Firewall` in `qry_RawScans` (step PromoteHeaders), caused by reading ScanFolder from a config table. Every query errored after step 2.3.
- Queries **created new tabs instead of filling the template tabs.** To load to an existing worksheet the user had to tick "Add this data to the Data Model". There was no guidance, and Excel warned about disconnecting objects from the query.
- The output was grouped data only, not the expected 22-column POAM. Copying "All Vul" produced a duplicate table.
- The user said the package **didn't even reach Level 1**. They asked why output and guidance had degraded compared with early models that gave "deep dive" output. The assistant agreed it had degraded.
- A Hybrid workbook opened with an Excel repair prompt: "Removed Records: Conditional formatting" from several sheets.
- The user asked for a gap analysis against a sample "Upgraded POAM v17" workbook, and for rebuild guidance when code or conditional formatting breaks.

### POAM Test2 (V22.2 `All_In_One_Section1.m` install)
- `fnConfig`: "The name 'setting' wasn't recognized". The helper was shipped without its function signature, and the assistant re-sent identical code.
- `Formula.Firewall` again: `fnConfig` reads a table, then `Folder.Files`.
- `Token Eof expected` syntax errors.
- Only `qry_Config` and `qry_RawScans` populated. "Load To" on each tab did nothing.
- The assistant's advice on the `shared` keyword contradicted the shipped guidance. The user challenged it twice ("Does the attached guidance tell me to do the exact opposite?").
- Confusion over whether `fnFirstPresent` and `fnConfig` should be functions or queries. The user restated the actual need: "raw files need to be sorted and converted into tables."

### FORGE Light testing Day One (Lite V22.2 RC1)
- **Lite RC1 scope:**
  - Excel + PQ only; one folder (C:\ACAS\Run01);
  - 4 standalone queries (RawSource, SourcePivot, VulnerabilityPOAM, CompliancePOAM);
  - no history, baseline or run ledger;
  - **manual persistence not guaranteed** ("copy/export analyst edits before full refresh");
  - a literal folder path to avoid the firewall.
- `qry_Lite_RawSource` loaded. `qry_Lite_SourcePivot` failed again and again on `Table.ExpandRecordColumn`: "field 'Synopsis' already exists", then the same for `SourceFile`. Turning the folder into a variable and then deleting it did not help.
- The user asked for a "grand sweep" fix across all fields. Further errors followed:
  - `Expression.SyntaxError: Invalid identifier` (missing commas; `--` comments in M);
  - `List.Intersect` comparer error (needs a list of lists);
  - a `Table.SelectColumns` error;
  - "field 'CVE' already exists" when renaming CVEList, which came up twice.
- The user demanded "current code + correction + full copy-paste code" on every iteration.
- SourcePivot finally worked. Then `qry_Lite_VulnerabilityPOAM` failed with the same expand error, and the same pattern was reapplied to Vuln and Compliance.
- End state: **all queries pulled data.** Queries created in a row without an immediate "Close & Load To" became connection-only, and loading them afterwards did nothing.
- Gemini later found that the normalization output was discarded and that STIG/Rule tokens were missed, so "pulling data" did not mean correct POAMs.

### Lite testing Day 3 (Lite / CODEX V22.2 RC2.2 with macros)
- The assistant first gave colour/CF macros using ColorIndex. The user then stated that the RC2.2 Lite Manual Build Guide and CODEX were missing major details, that they had to recover the V22.2 Master Spec §17–18, and that "Macros is working on Prod site". The assistant regenerated a hex-exact macro.
- The user's written notes:
  - **A** – conditional formatting on the POAM: PASSED with macros.
  - **B/C** – planned tests: export scans with far more detail; clear old files and rerun. Does only new data remain? Do notes carry over? Does anything stay NEW-Open? Do macros and M conflict?
  - **D** – planned: add a port-scanner file.
  - **E** – needs a credential/reachability flag at the top of the POAM ("Permission Denied", "Password expired", "Failed Credentials", "Access denied", "Not reachable"). It must come from Result/Plugin Output only, and must tell an actual failure apart from conditional wording such as "If credentials failed…". It may be Info-level. This became the RC3.2 ⚠ flag.
  - **F** – wants an Info workbook: an executive synthesis of Info findings, an Info trend matrix, and alerts when Info changes or is promoted to another severity.
  - **G** – may need an eMASS POAM tab for import/export.
  - **H** – wants a risk-calculator / Enterprise Risk Registry. The vuln equivalent of the Compliance Baseline might be the Risk Registry.
  - **I** – severity and justification colours missing from the dropdowns.
  - **J** – macros work locally; the guidance lacked that pathway.
  - **K** – Status fields should be centred.
  - **L** – the default POAM table colour was still "hideous green on green".
  - **M** – all POAM headers should be centred.
  - **O** – an error on save; had to save as .xlsm to keep features.
  - **P** – the whole row does not turn orange on Needs Review beyond the prefilled rows.
  - **Q** – the second scan-folder import ran cleanly but kept no historic context (possibly by design for Lite v1).
  - **R** – new export detail created new columns in Raw Data. **Status changes did not stick; everything reverted to NEW-Open.**
  - **S** – inputs needed for Target Completion, Actual Completion, Last Modified, Milestones & Updates, Admin Comments & Evidence.
  - **T** – stray "Work in Progress" text in column S of the Vuln POAM (first three rows), apparently the Admin-notes entry landing in the wrong column.
