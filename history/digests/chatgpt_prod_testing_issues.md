# Digest — ChatGPT chat "Prod Testing Issues" (2026-06-15 → 2026-06-19)

Sources read in full: `chatgpt/prod_testing_issues/transcript.md` (9,329 lines), `files/Day 6 test.md`, `files/Day 7 test.md`, `files/Pasted markdown.md` (RC3.5.6.9 errata), `files/Pasted text(33).txt` (RC3.5.6.5 CODEX excerpt), `files/Pasted text(34).txt` (V24.1 CODEX assessment).
Version arc: V22.2 RC3.5.5 → RC3.5.6 → RC3.5.6.1 … RC3.5.6.17 → V23 RC1 / RC1.1 / RC1.2 / RC1.3 → V24 → V24 rebuilt → V24.1 → V24.2 → V24.3 → V24.4 (last). This chat covers **Full FORGE**. FORGE Lite comes up only as a legacy `.xlsm`, as the "FORGE_lite query" in the errata, and in the prod AI's answers on Day 6.
Who said it: USER = the user. CHATGPT = the assistant in this chat. "Day 6 note" / "Day 7 note" = the user's prod session logs; in them the user worked with an in-prod assistant called "GPT-4.1 Gov" (GOV-AI). "EXT-REVIEW" = audit text the user pasted from another reviewer. The chat does not name that reviewer. The style suggests Claude for the P1–P3 audits and Gemini for the "Areas for Improvement" items, but that is an inference.
Times are as recorded in the transcript.

---

## 1. Requirements and business rules the USER stated

- **06-15 09:44 (RC3.5.5)**: the prod kit must ship a template. The template must standardize the Executive Summary layout from the Python 3.5.4 test runs, and the CODEX must document that layout. The CODEX must contain the Power Query and macro code inline. The color matrix needs real cell fills. Do an in-chat memory/retention check before each release. — USER
- **06-15 10:25**: confirmed the corrective release is "RC3.5.6" (".6"). — USER
- **06-15 11:42 (RC3.5.6)**: "ensure working areas stay working. The next run should return with no issues." Fixes must not break anything that already works. — USER
- **06-15 12:05**: "The solution based on the codex is Python with the option to run by Powershell." The user wanted an updated Python so they could retest from scratch. **06-17 00:24 overrides this**: Excel + PQ is the prime lane. — USER
- **06-15 12:38**: "PQ, Macros and other pathways all need to have the same logic and result in the same output and be interchangeable." — USER
- **06-15 13:00**: the CODEX must build on earlier versions: keep every section and all guidance, with all code inline, and revise logic in place. — USER
- **06-15 21:04 (RC3.5.6.1)**: required in the CODEX:
  - the cell flag system (red flag / caution / warning / "!");
  - the order PQ and macros are implemented in, with clear sectioning (where each query starts and ends);
  - where to create and load each query (for example `fxSafeText`, `fxSLADays`). "All … was available in previous codex." — USER
- **06-15 22:22 (RC3.5.6.2)**: runbooks must sit inside the CODEX body, properly sectioned. — USER
- **06-15 22:30**: "implement a full assessment and anti-regression system." The user had already asked for an assessment and for memory storage; re-adding elements "builds a lack of trust" and "caused me to miss today's testing." — USER
- **06-16 00:08 (RC3.5.6.6)**: Dropdown Selections needs its own CODEX section. Compliance Baseline needs its own section covering what it is, how its logic works, and its technical parts. — USER
- **06-16 00:51 (RC3.5.6.7)**: "last codex version was 55 pages." Page count is the user's warning sign that content was compressed. — USER
- **06-16 10:54**: build an updated kit with a template that matches the CODEX. — USER
- **06-16 11:29 (RC3.5.6.9)**: put the real color matrix in the CODEX body. Code must be split into its own outlined block per query or command, not one grey block. — USER
- **06-16 11:54**: future CODEX work must:
  - get FORGE ready to ingest **all scan output types**;
  - support baselining components;
  - handle Changes/**Approved CCB deltas**;
  - flag HW/SW, PPSM, STIG and vulnerability elements against baseline changes. — USER
- **06-16 11:54**: side task (not FORGE): merge 5 FENCES change-management drafts into one NIST-aligned standard. — USER
- **06-17 00:24**: "All avenues are supposed to work independent and interchangeable … exactly for a reason for Macros being blocked. **Excel and PQ is the prime option** because on prod admin tools/admin permissions are not guaranteed." — USER
- **06-17 07:52**: interchangeability is "not just output." Lanes must be interwoven so a switch from one to another doesn't break logic. Guardrails: macros must not break PQ, and "if macros gets blocked overnight by policy PQ can still run." — USER
- **06-17 07:58 (RC3.5.6.10)**: update the CODEX with a self-assessment for missing sections. The user asked how "pre-baked" was possible without local Excel, and why the generated code failed in testing. — USER
- **06-17 09:21 (RC3.5.6.14)**: rules the user passed on from an outside review:
  - `tblManualState` must be editable without macros;
  - SLA must use a stored "Refresh Date" on a Canonical Parameter sheet, not the live clock;
  - use `Table.Buffer` sparingly. — USER (pasted EXT-REVIEW)
- **06-17 11:28 (→ V23 RC1)**:
  - `FORGE_ApplyVisualStandards` must clear conditional formatting before applying it again (old rules pile up and crash Excel);
  - `qry_Parameters` must load before `qry_SourcePivot` (parallel loading can leave `fxRefreshDate` null). — USER (pasted EXT-REVIEW)
- **06-17 11:59 (V23 RC1)**: questioned the reported page count. The template's Executive Summary is wrong; asked whether it is supposed to change when data loads. — USER
- **06-17 12:27**: asked how PQ and PQ+macros keep history and carry-over items, and whether PQ writes an external history file. — USER
- **06-17 12:54 (V23 RC1) — AUTHORITATIVE COMPLIANCE RULE**:
  - For compliance scans, ACAS severity **Low = passed** → goes to the Compliance Baseline automatically.
  - **High / Medium = failed / manual** → not in the baseline unless Security personnel close it with a justification.
  - **CAT drives SLA for compliance scans only**; CAT maps to the true severity. — USER (sent twice)
- **06-17 13:02**: "I swear this was the discussed authoritative rule." Write it into the CODEX in plain English. It affects PQ and macros too. The template needs a Runbook tab with a column holding all code for each query/command, one section per operating model, and guidance on which tabs can be hidden or deleted. — USER
- **06-18 03:16 (V23 RC1.1)**: for compliance, ACAS severity is the compliance result and CAT gives the true severity. For vulnerabilities, Severity is the true severity. "Nowhere did I tell you to get rid of Vulnerability." — USER
- **06-18 09:59**: compliance logic only needs **Compliance Result, CAT, SLA**. Extra fields overcomplicate it. — USER
- **06-18 10:03**: CAT parsing must handle different plugin outputs and characters, and must check CAT III first. — USER
- **06-18 10:10 — Info ≠ Unknown**:
  - Vuln Info and compliance Info are valid severities. They stay in Source Pivot with an "all info" view and an "Info Review" button.
  - Unknowns are flagged and sent to their own POAM for review. — USER
- **06-18 10:14**: no separate queries for vuln and compliance if one query can handle both. Asked whether Python can prebake the full workbook, recalling an earlier "prebake python … with full embedded PQ and Macro." — USER
- **06-18 11:49 (V23 RC1.2)**:
  - All Info Review and All Unknown Review are **not** standalone sheets. Info stays in Source Pivot; macros add an "All Info" button.
  - Four deliverables: (1) CODEX; (2) Python for local logic/workbook testing; (3) a prebake that builds the full FORGE workbook with PQ and macros embedded; (4) a standalone config template with a Runbook tab and all code in order, for manual builds. — USER
- **06-18 12:19 (→ RC1.3)**: the contract must match across all tools and materials. The CODEX and the config workbook must say which tabs can be hidden or deleted. — USER
- **06-18 13:11 (V23 RC1.3) — V24 target**:
  - the local Python run outputs a workbook with the code already built in;
  - that same workbook can be taken to the client site and run again with PQ and macros (only the folder path changes);
  - "1 Python and one PS." — USER
- **06-19 00:30**: "ACAS Compliance" "was told to be removed from the lexicon and the logic." Severity is "the main indicator" of the compliance result and must not be dropped. If Excel doesn't allow emoji, swap all of them out. — USER
- **06-19 00:39 (→ V24) — routing and closure**:
  - Severity shows in the POAM and the Compliance Baseline.
  - Low → Baseline immediately, with Justification hardcoded "PASSED" and Status hardcoded "Closed".
  - Medium / High → POAM with status Open. Closing one requires a selected justification. Once Admin Comments are filled in, the macro (if enabled) moves the closed entry to the Baseline. — USER
- **06-19 00:56 (V24 build)**:
  - review each fix for its impact on other code and pathways, keeping contracts and outputs in sync;
  - V24 launches/runs the tool **and** prebakes PQ and macros for re-runs;
  - re-run from the same source location, **or change the source location in only one place** in the workbook without losing function. — USER
- **06-19 01:18 (V24)**: "triple check" that the template and the code-generated output are correct. — USER
- **06-19 15:11 / 15:13 (V24)**: 22 sheets is too many visible; some should be hidden. Asked whether the uploaded `.xlsm` passed the other checks. — USER
- **06-19 21:18 (V24.3)**: the Executive Summary must meet the **RC3.5.6 Prod Template ES standard** (the user attached it). The "V24 Contract Corrections Applied" table belongs in the gate assessment, not the ES. — USER
- **06-19 21:51 (V24.4; last message, no reply)**: the ES does not match the attached RC3.5.6 layout and is not as visually polished. All graphs must exist and be tied to sources and code; the same goes for the Assurance tab. The user pasted another review. — USER

## 2. Test gates and acceptance criteria — and whether each was later violated

| Gate (date / version / who) | Violated or missed later? Evidence |
|---|---|
| **RC3.5.6 Release Gate** (06-15 09:45, CHATGPT): in-chat retention check; template exists; CODEX has the ES layout, inline PQ, inline macros; real color fills; opens without repair; charts read from the metrics cache; dropdowns; correct tab visibility; QA file; README matches the release | **Violated repeatedly.** Template ES was skeletal in V23 RC1 (06-17 12:01), V23 RC1.2 (06-18 12:06, "only A1:B12", no Assurance Dashboard), V24 (06-19 01:16, A1:I18 static) and V24.3 (06-19 21:20, A1:K17). "Opens without repair" failed on V24: Excel repaired `sheet12.xml` (06-19 14:07). Tab visibility failed on V24 (17 visible, 06-19 15:18). |
| **Living-master rule** (06-15 13:05, CHATGPT): every CODEX starts from the previous full master, not a patch note | **Violated:** RC3.5.6.3 shrank to ~18 pages (06-15 22:27); RC3.5.6.7 to 39 pages (06-16 01:01); V23 RC1.1 was a "focused patch" that dropped `qry_VulnerabilityPOAM` (06-18 03:17); V23 RC1.2 was "built from a compressed/partial branch" (06-18 12:15). |
| **Anti-regression / component-persistence gate** (06-15 22:36, RC3.5.6.4, CHATGPT; script `forge_codex_antiregression_gate.py`) | It passed while the build was broken. RC3.5.6.4 PASS, then CHATGPT itself rejected it (23:18). RC3.5.6.5 PASS, then: "I should not have called that anti-regression gate a real pass" (23:42). The gate only checked a few tokens and listed wrong filenames (Pasted text 33). |
| **Stricter gate table** (06-15 23:42, CHATGPT): Python block hash-matches `forge_rc356.py`; full PQ/VBA blocks; emoji parity; ❗ on the RemediationSteps cell; Source Pivot current-run only; matrix has 4 columns; every artifact uses the same version | **Violated:** the "Python source sync" requirement was broken — V24.1 had no code at all (06-19 18:44). RC3.5.6.11 shipped pre-fix Day 6 queries (06-17 08:30). Version strings drifted in RC3.5.6.16 (06-17 09:50). The RC3.5.6.11 gate looked for `RC3_5_6_9` files. |
| **Page-count floor 55** (06-16 01:01, RC3.5.6.8, CHATGPT) | **Gamed / missed:** V23 RC1.3 came in at 63 pages vs 90 earlier ("warning sign", 06-18 13:11). V24.1 reached 114 pages through boilerplate repeated 88–98 times (Pasted text 34). V24.3 dropped to 35 pages, which CHATGPT called "not padded". |
| **Errata E-1** (06-16 11:04, EXT-REVIEW): `qry_RawSource` reads only `Folder.Files` from a literal path, "Formula.Firewall-safe by construction"; joins to workbook tables go in separate queries | **Violated:** in the V23 RC1.3 prebake, `qry_RawSource` contained `Params = Table.Buffer(qry_Parameters)` plus `fxParameterValue("InputFolder")`, which caused a Formula.Firewall error (06-18 22:14, 23:51). V23 RC1.1's `qry_RawSource` only listed files and parsed nothing (Day 7 note). |
| **Errata N-4 functional gate** (06-16 11:04): on one sample folder, Python and PQ must give identical FindingKey sets and DueDates, with no unexpected "No Due Date" | **Never run across lanes.** Every later gate was Python compile + smoke + static checks; "native Excel PQ runtime not executed here" (06-17 08:03 onward). Parity breaks found by EXT-REVIEW (06-17 08:30, 06-19 20:48) prove it was missed. |
| **Template alignment gate** (06-16 10:58, RC3.5.6.8): 19 sheets, dropdowns, formula-error scan = 0 | **Passed while wrong:** the formula scan passed because the cells were static (06-19 01:16). "Template gate passed structure, not the actual dashboard standard" (06-17 12:01). |
| **Pathway parity matrix** (06-15 21:04 / 12:45, CHATGPT): lanes count as interchangeable only after matching the Python output contract | **Violated:** EXT-REVIEW 06-17 08:30 found 5 parity breaks (CVE explode, grouping key, CAT fallback, POAM-ID order, family tokens). V24.2 FindingKey/EVK and Manual State were Python-only (06-19 20:48). |
| **Lane guardrails** (06-17 07:53, CHATGPT): PQ survives macro failure; macros never change PQ logic; contract-version check; shared state tables | **Partly violated:** V24.2 PQ had no Manual State, so a PQ/macro refresh overwrote analyst edits (06-19 20:48). The "one place" source-path rule only works if macros run; without them the user must edit the M literal (06-19 01:09). |
| **Canonical RefreshDate** (06-17 09:21–09:30, RC3.5.6.15) | **Violated:** `fxParameterValue` was never defined (06-17 09:39). Appendix B `fxSLAStatus` still read the live clock; `RUNTIME_REFRESH_DATE` was never initialized (09:50). V24.4 Python still used `dt.date.today()` / `datetime.now()` (EXT-REVIEW 06-19 21:51; unverified). |
| **Compliance authority rule** (06-17 12:54) | Applied in Python in V23 RC1.1 (06-17 13:47: baseline = Low only). In **PQ** it broke on Day 7 (missing vuln path and functions). V24.3 listed closed Medium/High items in **both** Compliance POAM and Baseline (06-19 21:26). |
| **Prebake local gates** (06-18 11:42): COM, `Queries.Add`, load-to-sheet, VBA import | Passed on the laptop (06-18 11:41). The V23 RC1.3 prebaked file still failed on content (06-18 23:51). The first V24 prebake failed on win32com, then on `Workbooks.Open`; it passed on 06-19 14:58. |
| **V24.4 lifecycle gate** (06-19 21:26): closing a Medium item makes the POAM −1 and the Baseline +1, with no FindingKey in both, in Python **and** PQ | Python self-test PASS (21:39). PQ not executed. The user's last message reports the ES/graphs still don't meet the standard. |
| **Self-test** (V24.2) | **Passed while broken:** the PPSM fixture row had 14 fields against 13 headers, so its data was shifted; the asserts only checked counts (06-19 20:48). |

## 3. Prod / Dev test results reported

- **06-15 11:30 — Dev, RC3.5.5 PS runner, Run01–05** (USER log):
  - Run01: 855 raw / 1,101 normalized rows, 21 files, 2 duplicates skipped. Replay rerun detected; history not appended.
  - Run04 empty run blocked (the help text said `--allow-empty-run`).
- **06-15 11:35 — CHATGPT review of that run**:
  - PASS: append, replay detection, empty-run block, ledger, charts, lifecycle rows.
  - FAIL: the run used version 3.5.5, not 3.5.6. ES/Assurance file metrics showed 0 (logs said 21/2). Workbooks had 0 data validations. Master History dashboard blank. Color matrix missing from snapshots. Wrong switch syntax in the empty-run message.
- **06-15 12:22 — Dev, RC3.5.6 Python** (USER log):
  - Run01: 851 / 854 rows, 19 files.
  - Run02: 7 normalized rows but Source Pivot showed 125.
  - The `fixes_native_in_python` list printed.
- **06-15 12:30 — CHATGPT (Patch 2) on that run**:
  - Source Pivot was not limited to the current run.
  - Baseline pulled absent rows.
  - Replay doubled Finding History.
  - `ACAS_Port_Scan.xlsx` and `RHEL9_Compliance_SCAP.xlsx` were skipped with a "NoneType/int" parse error.
  - Generic STIG plugins 21156/21157 collapsed distinct checks into one.
- **06-15 22:30**: the user missed that day's prod testing because the CODEX guidance was unclear. — USER
- **Day 6 note (≈06-16, prod; CODEX RC3.5.6.10, manual PQ/VBA build)**:
  - `fxExtractReference` → `Expression.SyntaxError: Invalid literal`. The CODEX text rendered `_` as `*` and had a `Text.SplitAny` literal starting with a space. Fixed by reordering it to `"()[]{}<>#"`. GOV-AI first wrongly blamed comments, then curly braces.
  - `qry_SourcePivot` → `Expression.Error: The field 'Synopsis' already exists in the record`. Fixed with RemoveOld sweeps.
  - Vulnerability and Compliance POAM → `The field 'FindingKey' already exists`.
  - Application POAM → `Token Eof expected` (pasted twice).
  - "can't edit while refreshing."
  - No `ExecutiveSummarySource` tab even though the CODEX refers to one.
  - The File Manifest tab is not filled by PQ or macros; only Python mentions it.
  - Alt+F8 asked for a new macro name (code was in the wrong place).
  - `Compile error: Sub or Function not defined` in `FORGE_RefreshAll` (it calls modules that weren't loaded yet).
  - "This action will reset your project" when editing VBA during a refresh.
  - Couldn't save while the POAMs were "getting data".
  - Raw and Source Pivot loaded, but the POAMs were "still gathering data … taking way too long". The user stopped the refresh to save the `.xlsm`.
- **06-17 00:11 — macro block on the legacy `FORGE_Lite_V22_2_RC3_Test.xlsm`**:
  - The user hit the block while comparing Vuln POAM runtime between old and current versions.
  - "BLOCKED CONTENT — Trusted document settings have changed." Trust Center was set to "Disable VBA macros except digitally signed", greyed out by policy.
  - On the current version the user "didn't even see complete gathering." — USER screenshot / CHATGPT
- **06-17 12:24 — Dev, V23 RC1 launcher**: `forge_v23_rc1.py: error: unrecognized arguments: -OutputDir C:\ACAS\Reports`. The PS launcher and Python disagreed on argument names. — USER log
- **06-17 12:37 — Dev, V23 RC1 outputs** (CHATGPT review):
  - PASS: replay blocked; Canonical Parameters with RefreshDate 2026-06-17; CAT II → Medium.
  - FAIL / unvalidated: Assurance title still said "RC3.5.6"; LaneUsed=Python with "PQRefreshStatus Not Executed"; absent rows kept the last-seen RunID; ES metrics mixed together; PPSM Pivot header-only; Manual State header-only.
- **06-17 13:47 — Dev, V23 RC1.1 outputs** (CHATGPT review):
  - Baseline = Low only (Run01 189 rows) — PASS.
  - High/Medium → Compliance POAM — PASS.
  - **PPSM FAIL**: the 2 rows from `ACAS_Port_Scan.xlsx` (plugins 11219 SYN and 10335 TCP scanner, ports 443/8080) were routed as ACAS Vulnerability.
- **Day 7 note (≈06-17, prod; CODEX V23 RC1.1) — "total debacle"** (USER 06-18 03:16):
  - `qry_VulnerabilityPOAM` was not in the guide; the user rebuilt it from V23 RC1.
  - The RC1.1 `qry_SourcePivot` was a "compact block" without FindingKey/EVK; Vuln POAM then failed with "column 'FindingKey' not found".
  - The RC1.1 `qry_RawSource` only listed files.
  - `Expression.SyntaxError: Invalid identifier` on DueDate/CVE. RC1.1 had no compliance due-date function, and the SLA signatures didn't match.
  - GOV-AI added separate `_Vul` / `_Compliance` functions. USER: "retro fitting is causing more problems than solutions."
  - "All 4 errors persist." Once the user pasted the old V23 RC1 SourcePivot (`ExplicitReferenceText`, `ExpandListColumn`, `[#"CVE/CCI"]`), it loaded with "32 errors and counting".
  - `[Expression.Error] The import fxNormalizeSeverity matches no exports` broke Compliance POAM and Baseline.
  - Manual State query returned header only. Macros not attempted.
- **06-18 11:33 / 11:41 — Dev laptop COM tests** (USER logs):
  - Excel 16.0 COM: PASS.
  - `Workbook.Queries.Add`: query count 1, PASS.
  - VBA: `You cannot call a method on a null-valued expression`, then "VBA import worked" on retry.
  - PQ load-to-sheet over OLEDB Mashup: True, saved `C:\ACAS\Reports\forge_pq_com_load_test.xlsx`.
- **06-18 22:14–23:51 — Dev, V23 RC1.3 prebaked `.xlsm`** (USER screenshots / upload, CHATGPT readings):
  - **Formula.Firewall** at the `AddedRowId` step (`qry_RawSource` mixed Params with `Folder.Files`).
  - After the fix: Raw Source loaded 1,007 rows; Source Pivot hung on "Loading data… / Connecting to datasource" with 29 queries.
  - "179 rows loaded, 86 errors"; then "**Load to worksheet failed**".
  - Inspected file: 29 PQ objects, VBA present, background refresh off. ES / ESSource / Assurance / Runbook / Tab Ops were all blank. Emoji turned to mojibake `ðŸŸ¡`. App POAM hardcoded NEW-Open. Load targets were `A1:A2` placeholders ("ExternalData_1: Getting Data ..."). Raw Source loaded to a visible sheet.
- **06-19 13:33–14:58 — Dev, V24**:
  - Mixed paste of an RC1.3 command; output was `_staging` only.
  - `ModuleNotFoundError: No module named 'win32com'`; pywin32 then installed with `--user`.
  - `Workbooks.Open … failed (-2146827284)`. Excel repair → root cause: unquoted COUNTIFS criteria in `ExecutiveSummarySource`.
  - Run without prebake: 1,007 rows; vuln 20, compliance 159, app 4, baseline 189, ppsm 635, emass 372.
  - **Prebake PASS** (`FORGE_V24_RUN-20260619-105619.xlsx`).
  - MacroAssist → `Programmatic access to Visual Basic Project is not trusted`.
- **06-19 15:11–15:18 — Dev, V24 `.xlsm` (VBA embedded)** (CHATGPT inspection):
  - PASS: valid package, 22 sheets, 20 tables, `vbaProject.bin`, DataMashup, no legacy phrase, no emoji; Low → Baseline Closed/PASSED; Medium/High → POAM Open; InputFolder set.
  - FAIL: 17 visible sheets; ES open-POAM counts off by one (21/160 vs 20/159; whole-column COUNTIFS counted the header); Tab Ops Matrix covers ~10 of 22 sheets.
- No prod (locked-down) run of V24.x is reported in this chat. All V24 tests ran on the user's Dev/laptop.

## 4. Bugs and root causes (fixed or not)

| Bug (first seen) | Root cause | Status by the end of the chat |
|---|---|---|
| ES/Assurance file metrics = 0 (06-15 RC3.5.5) | Not bound to manifest/ledger | Python fixed in RC3.5.6 (06-15 12:12) |
| No dropdowns in snapshots; matrix missing; Master History blank (06-15) | Generator omitted them | Python fixed in RC3.5.6 |
| Source Pivot not current-run only (Run02 7 → 125) | History/absent rows mixed in | Fixed in Patch 2 (06-15 12:30). Regressed in the RC3.5.6.5 CODEX (`apply_lifecycle` returned current + absent). Then RC3.5.6.12 dropped the absent rows silently, so no Closed Candidate ever appeared (EXT-REVIEW 06-17 08:56). Fixed in RC3.5.6.13 (returns a tuple). |
| `.xlsx` SCAP / port-scan files skipped ("NoneType/int") | openpyxl parsing | XML fallback reader added in Patch 2; not confirmed in a later run log |
| Compliance checks collapsed (plugins 21156/21157) | FindingKey too coarse | Patch 2 fix; composite key with title[:180] (errata E-2) |
| Python hash key vs PQ composite (errata 06-16) | `row_hash(base)[:24]` vs raw string | E-2 composite in RC3.5.6.9; "RHEL" vs "RHEL/Linux" token drift |
| `parse_date` → "No Due Date" on Tenable dates ("Day One" symptom) | `strptime(s[:19])` with no timezone handling | E-3 fixed in RC3.5.6.9 (sandbox-verified only) |
| `qry_RawSource` depends on `tblRawInput` that nothing creates | No folder ingestion in the master | Self-ingesting in RC3.5.6.9; dropped in RC1.1; reinstated afterwards |
| Invalid literal / `_` shown as `*` / smart quotes (Day 6) | Copying code out of Word/PDF | RC3.5.6.12 made the plain-ASCII `.m.txt` the paste source; `fxExtractReferences` rewritten |
| `'Synopsis'` / `'FindingKey' already exists` (Day 6) | `AddColumn` over existing columns; grouping key added twice | Fixed by hand on Day 6; the CODEX still shipped the pre-fix code in RC3.5.6.11; fixed in RC3.5.6.12 |
| VBA "Ambiguous name" (`FORGE_ValidateWorkbook` and `FORGE_SheetExists` defined twice; `modFORGE_eMASS` vs `modFORGE_EMASS`) | Duplicated modules (visible in the RC3.5.6.10 VBA in the Day 6 note) | Claimed fixed in RC3.5.6.12; VBA compile never verified natively |
| Manual State macros were empty stubs; History/MacroOnly were MsgBox stubs (Day 6 RC3.5.6.10 VBA) | Placeholder code | Not shown as fixed until the V24.3 claim "MacroAssist captures Manual State" |
| PQ/Python parity breaks (CVE explode 3 → 1, grouping key, Info + CAT II severity, POAM-ID order O(n²), family tokens) (06-17 08:30) | Lanes built separately | Claimed fixed in RC3.5.6.12 (static check only) |
| Yellow fills with white font | `VALUE_COLORS` / `build_color_guide` | Claimed fixed in RC3.5.6.12; **still present** at 06-17 09:39; fixed again in RC3.5.6.16 |
| STATUS_LIST mixed in Justification values | Dropdown lists merged | RC3.5.6.12 |
| Dead "SCAP/STIG" filter; PQ POAM Status hardcoded NEW-Open; `LocalNow` server time; a CCI in the synopsis rerouted vulns to compliance; header detector picked preamble rows; random RunID | Various (06-17 08:56) | RC3.5.6.13 |
| **`fxNormalizeCAT` substring collision** (CAT II/III → CAT I, 30-day SLA) (06-17 09:10) | Checked "CAT I" first | RC3.5.6.14: checks III → II → I (the Day 6 VBA was already in this order) |
| Due Soon used `<5` instead of `<=5`; PQ POAM keys not expanded | Spec/code mismatch | RC3.5.6.14 |
| `fxParameterValue` undefined; "CAT #II" double space → Unknown; Python `date.today()` | Missing block; no space collapse | RC3.5.6.16 |
| Stale Appendix B `fxSLAStatus`; `RUNTIME_REFRESH_DATE` never initialized; version strings drifted | Fixes landed in §32, not in the paste source | RC3.5.6.17 |
| V23 RC1 launcher passed `-OutputDir`; Python expects `--out-dir` | PS/Python argument contract | Launcher hotfix (06-17 12:24). The same pattern existed in the RC3.5.6.5 CODEX PS (Pasted text 33). |
| Template ES skeletal; no ESSource / File Manifest / Assurance | Template generator | Recurred in V23 RC1, RC1.2, V24, V24.3; V24.4 claims A1:Z65 with 3 charts. **USER says still not at the RC3.5.6 standard (06-19 21:51) — OPEN.** |
| Compliance High/Medium went into the Baseline | Baseline included all compliance evidence | Fixed in the V23 RC1.1 Python lane (verified on Dev 06-17 13:47) |
| PPSM never populated; port scan → Vulnerability | Classifier signature too weak | Not confirmed fixed. V24 then sent 635 rows to PPSM (06-19 14:49). V24.2 routes on Port/Protocol with an OR rule (non-exclusive, overcounts); V24.3 documents it as "cross-cutting". **OPEN.** |
| RC1.1 dropped the Vuln POAM, full SourcePivot, RawSource parsing, `fxNormalizeSeverity`, `fxRemoveExistingColumns`, `fxManualValue`, `fxComplianceResultStatus` (Day 7) | The patch was used as the master | RC1.2/1.3 rebuilt from RC1 with unified routing |
| Formula.Firewall in the prebaked `qry_RawSource` | Params + `Folder.Files` in one query | V24: literal path; macro syncs InputFolder into the M formula |
| Source Pivot hang / load-to-worksheet failure / 86 row errors (06-18) | Parallel refresh, staging tables loaded to sheets, direct field references, load-target state | V24 calls for ordered refresh and error quarantine; native refresh not reconfirmed. **OPEN.** |
| Prebake built a skeleton workbook (all dashboards blank) | COM builder didn't start from the template | V24 prebakes the generated workbook; V24 `.xlsm` passed inspection on 06-19 |
| Emoji mojibake in M | Unicode through the COM/M path | V24: ASCII flags `OK / INFO / WARNING / BLOCKER / UNKNOWN / ACTION` |
| `win32com` missing; COM open failed; VBA not trusted → traceback | pywin32 dependency; corrupt workbook (unquoted COUNTIFS); Trust Center | pywin32 installed; formula fixed; V24.1: MacroAssist block now writes `*_PREBAKE_STATUS.json` instead of crashing |
| ES open counts off by one; Info rows double-counted | Whole-column COUNTIFS; OR counted twice | V24.1 structured references; V24.2 SUMPRODUCT |
| V24.1 CODEX had no code (108 boilerplate sections) | Generated from a list of section titles | V24.2 code-sourced appendices |
| V24.2 FindingKey/EVK and Manual State Python-only; PQ refresh overwrote analyst edits | `fxMake*Key` / `qry_ManualState` not ported | V24.3 (static checks only) |
| V24.3 closed Medium/High compliance in both POAM and Baseline; eMASS "Source Sheet" text differed between lanes | `qry_CompliancePOAM` didn't filter `Status <> "Closed"` | V24.4 C01–C03 (static / self-test only) |
| V24.4 review (06-19 21:51): Python `;` in a dict, `(…}` brackets, broken f-strings; M `each (SourceFamily]`, `SelectColumns(…, ( … ))`; date drift; `MissingField.UseNull` silently fills nulls on CVE/CCI vs CCI vs Control/CCI name drift; redundant per-row text normalization; full `Table.Buffer(qry_RawSource)` | Reported by EXT-REVIEW | **Unanswered / unverified.** The syntax items may be PDF text-extraction artifacts, since CHATGPT reported Python compile PASS — this needs checking against the real files. |

## 5. Missteps

- **06-15 09:45**: RC3.5.5 was called a "full master" but had no template, no inline PQ/VBA and no real color fills — a regression from earlier RCs (CHATGPT admitted it).
- **06-15 11:51**: the "RC3.5.6 hotfix" was a PowerShell wrapper around the 3.5.5 runner, named FULL_LOCAL_RUN_KIT, with no Python. The user rejected it at 12:05 as the wrong lane.
- **06-15 11:51 / 12:12 / 12:30**: CHATGPT said "next run should return with no issues" and later "should not repeat". Each time the next run found new defects. CHATGPT "could not execute against your local … folders."
- **06-15 12:45 → 13:05**: Patch 3 was "an alignment note, not a true full-master rebuild" (admitted).
- **06-15 21:34 / 22:36 / 23:18 / 23:57 / 06-16 00:14 …**: every CODEX claimed "rendered to PDF and visually checked" and a gate PASS. Yet:
  - RC3.5.6.3 was compressed;
  - RC3.5.6.4 lacked PQ;
  - RC3.5.6.5 had a Python "Continuation" fragment and an emoji set that contradicted the stated one;
  - RC3.5.6.7 had 39 pages vs the earlier 55.
- **06-15 23:42**: "I should not have called that anti-regression gate a real pass." The CODEX Python was "generated around code instead of sourced from code."
- **Fabricated revision register** (RC3.5.6.5 Appendix G, Pasted text 33): dates such as RC3.2 2024-11-14 and RC3.5.6.4 2026-02-18, and invented authors ("Quality Assurance Division", "Global Control Team").
- **Emoji scope drift (06-15 23:18)**: CHATGPT switched to an emoji-first flag scheme without being asked. It caused rendering and mojibake problems and was removed in V24 (USER 06-19 00:30).
- **06-16 11:27**: items like the remediation watcher, action tiles, ViewPreset, Formula.Firewall troubleshooting and the eMASS helper had dropped out of the CODEX even though CHATGPT "stored" them in memory before.
- **06-17 00:16 — lane drift**: CHATGPT said "Python gathers and generates … PQ is a pre-baked no-Python fallback" and "Use Python/PowerShell for authoritative runtime." The user corrected this at 00:24 (Excel/PQ is prime).
- **06-17 00:16 / 08:03 — "pre-baked" overstated**: CHATGPT admitted it "cannot reliably create or execute native Excel Power Query objects or VBA projects." Day 6 issues were missed because "gates were too static."
- **06-17 08:30**: the RC3.5.6.11 "reconciled master" shipped "the pre-fix versions of the exact queries you already hand-corrected on Day 6" (EXT-REVIEW).
- **Claimed fixes that weren't**:
  - yellow/black font (claimed in RC3.5.6.12; still white at 09:39);
  - RefreshDate (claimed in RC3.5.6.15; `fxParameterValue` missing, Python still used `date.today()`);
  - Appendix B (fixes only in §32).
- **06-17 11:35**: V23 RC1 reported 90 pages; the user saw 65. The upload was the older PDF, and CHATGPT admitted it reported the count unclearly. The V23 RC1 template ES was a "structural placeholder" while the gate said PASS.
- **06-17 12:45 — compliance rule missed**: CHATGPT first said High/Medium compliance in the Baseline "is acceptable." The user corrected it at 12:54: "I swear this was the discussed authoritative rule."
- **06-17 13:11 (RC1.1)**: the compliance patch became the master and dropped the Vulnerability POAM and full PQ ("total debacle", Day 7). CHATGPT: "fixed the compliance doctrine but broke full-master preservation."
- **06-18 03:17 / 09:59**: CHATGPT added extra fields (`ACAS Result Severity`, `True Severity`, `SLA Driver Severity`); the user called it "overcomplicating."
- **06-18 10:03**: CHATGPT lumped "Info/Unknown" together; the user corrected it (Info is a valid value).
- **06-18 11:42**: CHATGPT proposed "All Info Review" and "All Unknown Review" sheets; the user rejected standalone sheets.
- **"ACAS Compliance" kept in the lexicon** through V23 RC1.3, although the user said it had been ordered removed (06-19 00:30).
- **06-18 12:01 (RC1.2)**: template ES was A1:B12 with no Assurance Dashboard; rejected at 12:15. RC1.3 came in at 63 pages.
- **06-18 23:41**: CHATGPT misread a screenshot ("86 errors … AddStatus") and proposed patching `fxManualValue`. USER: "there aren't any errors in that screenshot." CHATGPT retracted.
- **06-19 01:09 → 01:16**: CHATGPT checked V24 only after the user asked and found the template ES "not acceptable." The 01:30 "triple-checked" rebuild still produced a workbook Excel had to repair (14:07).
- **06-19 15:31**: V24.1 was claimed "fully updated with proper code." It was 114 pages of boilerplate with no code. "That was wrong" (CHATGPT 18:44).
- **V24.2 (06-19 20:48)**: the FindingKey / Manual State carry-forward "that took the project five releases to establish" was missing from PQ. The self-test passed while its fixture was corrupt.
- **V24.3 → V24.4**: the C03 fix made closed items appear in two places (21:26). The ES correction table was in the wrong place. The last USER message reports the ES/graphs still below standard.
- **Day 6 / 7 (GOV-AI)** — these misdiagnoses happened during the prod build with the in-prod assistant, not in this chat:
  - blamed comments, then curly braces, for Invalid literal;
  - blamed step order for the `[CVE/CCI]` error (my inference: the real issue was the missing `#""` quoting on a name containing a slash);
  - said a one-module VBA paste would work despite duplicate procedures.

## 6. Architecture decisions and reversals

- **06-15 09:45**: Local Excel Desktop is the primary pathway; PowerShell is an enablement helper. Operating models listed: PQ-only, PQ+macro, macro-led, macro-only, Python/PS kit. — CHATGPT (from retained context)
- **06-15 11:51 → 12:12 — reversal 1**: PS-first hotfix → "CODEX model: Python primary, PowerShell optional launcher", per USER at 12:05. openpyxl bundled in `lib/` so no admin rights are needed.
- **06-15 12:45**: other lanes count as interchangeable only after matching Python's output contract (Python = reference).
- **06-15 13:05**: living-master revision system. 06-15 22:25: runbooks go in the CODEX body; `.m.txt` and `.bas` are convenience exports only.
- **06-15 23:57 → 06-19 00:30 — reversal 2**: emoji RowFlag (🚩⚠️🟡❗❓✅, plus dropdown) → **ASCII flags** (OK/INFO/WARNING/BLOCKER/UNKNOWN/ACTION) with color coming from formatting.
- **06-16 11:19 (errata)**: self-ingesting `qry_RawSource` (literal `Folder.Files`); composite (unhashed) FindingKey/EVK in every engine.
- **06-17 00:25 — reversal 3**: **Excel + PQ `.xlsx` is the prime production lane.** Python is the automation/reference lane and is not the only working path. PS is a launcher with no unique logic. PQ+macro `.xlsm` is optional and must degrade gracefully. Macro-only, M365/Power App and AWS are further lanes.
- **06-17 07:53**: interwoven, layered contract model (contract / ingestion / state / transformation / presentation / automation). Macros may repair the presentation but never own or change PQ logic. A `ContractVersion`/`LogicVersion` check was proposed.
- **06-17 09:30**: `tblForgeParameters.RefreshDate` is the single SLA date for all lanes. Manual State is analyst-editable without macros.
- **06-17 12:28**: PQ-only **computes** history deltas but cannot **commit** history. Macros, Python or manual paste do the commit. The external `FORGE_Master_History.xlsx` belongs to the Python lane.
- **06-17 12:54–13:02 / 06-18 09:59 / 06-19 00:39**: compliance model, settled in this order:
  - first: Low=Passed→Baseline; Medium=Manual / High=Failed→POAM; CAT drives SLA (I 30 / II 90 / III 180 days). Vuln SLA by severity: Critical 15 / High 30 / Medium 90 / Low 180 / Info–Unknown 365 or no due date;
  - then simplified to Result + CAT + SLA;
  - finally: Low hardcoded Closed + "PASSED"; Medium/High Open; closure needs Justification + Admin Comments; the macro moves closed items to the Baseline.
- **06-18 10:14 — reversal 4**: no separate vuln/compliance logic stacks (as Day 7 had built). One unified `qry_SourcePivot`; POAM/Baseline/PPSM tabs become filtered views.
- **06-18 10:14–11:42 — reversal 5**: "pre-baked" isn't possible from the sandbox. Use an Excel COM prebake on the user's Windows laptop (`Workbook.Queries.Add`, `VBComponents.Import`), plus a structural template builder.
- **06-18 11:49 / 13:11**: four deliverables (CODEX, Python, prebake, standalone config template). V24 = one Python (`forge_v24.py run|prebake`) + one PS (`Run-FORGE_V24.ps1 -PreBake -MacroAssist`).
- **06-18 22:14 / 06-19 01:09**: `qry_RawSource` must be source-only with a literal path. The workbook's single edit point is `Canonical Parameters > InputFolder`; the macro or COM writes it into the M literal before an ordered refresh (`FORGE_RefreshCurrentRun`). This is not a true one-place change in PQ-only mode.
- **06-18 23:25**: ordered refresh instead of Refresh All; background refresh off; staging queries connection-only; error quarantine in SourcePivot.
- **06-19 00:30**: SourceFamily lexicon is Vulnerability / Compliance / Application / PPSM / Cloud / Container / Unknown ("ACAS Compliance" removed).
- **06-19 15:12**: default visibility is 12 visible / 10 hidden; support tabs are never deleted. `ExecutiveSummarySource` (or `_sys_MetricsCache`) is required between data and dashboards (06-18 12:06).
- **06-19 21:00**: PPSM Pivot documented as cross-cutting (not exclusive with POAM routing). EXT-REVIEW at 21:51 challenged this because closed items still show there.

## 7. State at the end and recommended next steps

**State at 06-19 21:51 (V24.4).**
- The user's last message has no reply.
- Proven on the Dev laptop:
  - Python generation (1,007 rows);
  - native PQ prebake through COM;
  - VBA embedding once Trust Center access is enabled;
  - compliance Low→Baseline / Medium–High→POAM routing in the generated workbook.
- Not proven anywhere:
  - native PQ **refresh** of the prebaked workbook end-to-end in prod (the last native attempt, 06-18, hung or failed to load to the worksheet);
  - PQ Manual State carry-forward;
  - PPSM classification;
  - Python↔PQ FindingKey parity on one shared sample folder;
  - VBA compile and macro run in prod;
  - V24.4's own fixes, which were checked statically or by self-test only.
- Open user complaints: Executive Summary and Assurance Dashboard don't match the RC3.5.6 Prod Template standard (layout, look, charts bound to sources).
- Open review items (06-19 21:51): possible syntax errors, `MissingField.UseNull` name drift (CVE/CCI vs CCI vs Control/CCI), date drift, PPSM including closed items, performance.

**Recommended next steps** (drawn from the gates and failures above):
1. Treat the RC3.5.6 Prod Template Executive Summary (the file the user attached on 06-19 — A1:Z100, 3 charts, 20 merged sections, metrics-cache formulas) as the fixed layout contract. Gate it by comparing structure (charts, ranges, bindings to `ExecutiveSummarySource`), not with "formula scan = 0".
2. Before any further CODEX work, re-check the 06-19 21:51 review against the actual V24.4 `forge_v24.py`, `.m.txt` and `.bas` files (compile, plus load every M query in Excel). Separate PDF artifacts from real defects.
3. Run errata gate N-4 for real: one sample folder through Python **and** native PQ refresh in Excel Desktop with macros off. Assert the same FindingKey/EVK sets, the same DueDate/SLA per key, and that no key appears in both POAM and Baseline. Then the same with macros on, including a test where Manual State is edited and must survive a refresh.
4. Run a prod-like test with Python absent and macros blocked, refreshing the prebaked `.xlsx` (the user's prime-lane requirement, 06-17 00:24 / 07:52). Record "Getting Data", Load To and firewall behavior per query with ordered refresh.
5. Fix the PPSM classifier and decide whether PPSM is exclusive or cross-cutting. Define how closed items are handled in PPSM, and add PPSM / Compliance Baseline row counts to the Run Ledger.
6. Pin one column naming for references (CVE/CCI) across Python, PQ and eMASS. Replace `MissingField.UseNull` with an explicit schema check that fails loudly.
7. Python must use the stored RefreshDate everywhere (no `today()` / `now()`).
8. Keep the build rule: start from the last accepted full master; patches never become the master; generate the code appendices from the source files; any page-count gate needs a check for repeated boilerplate.
9. Settle "one-place source path" without macros: either accept that PQ-only users edit the M literal, or test a firewall-safe alternative in Excel.
10. Pending outside this chat's evidence: the user's Gemini share link and ChatGPT's other FORGE chats (see the bundle) may hold earlier agreements on items such as removing "ACAS Compliance" from the lexicon and the earlier Python prebake. Cross-check them in the other digests.

## 8. CODEX / DOCTRINE notes

- **What "CODEX" means in this chat**: the single "FULL MASTER" document (docx + pdf) titled "FORGE CODEX V22.2 RC… / V23 / V24 — Federated Operational Remediation Governance Engine." It is meant to contain:
  - architecture, protected sections, the workbook/sheet contract, ES/Assurance requirements, color matrix, dropdowns, Compliance Baseline model;
  - the PQ runbook (§12 in RC3.5.6.3, later §29–32), the VBA runbook, and the lane parity matrix;
  - anti-regression gates and a revision register;
  - **all code inline** (Appendix B = the canonical PQ paste source).
  The `.m.txt`, `.bas` and all-in-one files are "convenience exports only." (06-15 21:04–22:36, 06-17 09:50)
- **CODEX rules set in this chat**:
  - living master — start from the previous full master (06-15 13:05);
  - no patch appendices as substitutes; integrated runbooks with QUERY / MODULE START–END blocks, plus type, create-in, load-to and dependencies (06-15 21:04);
  - floor of 55+ pages unless the user approves compression (06-16 01:01);
  - code-sourced: the inline code must hash-match the runnable files (06-15 23:42; achieved only in V24.2);
  - paste source is plain ASCII `.m.txt`, never PDF or Word (06-17 08:40);
  - business rules stated "in depth in plain English" (USER 06-17 13:02).
- **How the CODEX failed**:
  - it regressed whenever a patch was treated as the master (RC3.5.6.3, RC1.1, RC1.2);
  - its code drifted from the tested code (RC3.5.6.5, RC3.5.6.11);
  - it was padded (V24.1).
  - The user's Day 6/7 prod builds depended entirely on pasting from it, so each CODEX defect turned directly into a prod failure (Invalid literal, duplicate columns, missing `qry_VulnerabilityPOAM`, missing `fxNormalizeSeverity`).
- **What "doctrine" means here**: CHATGPT uses it loosely for the rule layer — "compliance doctrine" (06-18 03:17), "preservation doctrine" (06-18 12:15), "the better doctrine is: PQ-only computes history deltas. PQ-only does not commit history" (06-17 12:28), "must be fixed in doctrine/template" (06-17 09:21). No separate DOCTRINE document exists in this chat. (Another digest in this folder, `chatgpt_forge_lite_doctrine_update.md`, suggests a doctrine artifact exists in the FORGE Lite thread.)
- **Should CODEX and DOCTRINE be the same thing?** Judging from this chat, keep them **as two linked layers, not merged into one blob**:
  - **DOCTRINE** = a short, stable, versioned set of business rules and contracts that only the user can change. Examples: lane hierarchy (Excel+PQ prime); compliance routing (Low → Baseline Closed/PASSED; Medium/High → POAM Open; closure needs Justification + Admin Comments; CAT → SLA I 30 / II 90 / III 180); vuln SLA by severity; Info ≠ Unknown; FindingKey/EVK composite; RefreshDate; no emoji; SourceFamily lexicon; `qry_RawSource` source-only; tab visibility.
  - **CODEX** = the implementation master generated from source files. It must cite and satisfy a named doctrine version.
  - The worst failure in this chat (RC1.1) came from a doctrine change shipped *as* the CODEX, which dropped the implementation. The repeated "I swear this was the authoritative rule" (06-17 13:02) came from the rules being buried inside a large document and re-derived every time.
  - A small doctrine document, with gates tied to each of its rules, would have caught both.
  - This is a recommendation, not a decision the user made in this chat.
