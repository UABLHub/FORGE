# FORGE history: what it is, what was tried, what failed

Merged from six digests in `history/digests/` (ChatGPT chats, Claude chats, CODEX and rulebook documents, Gemini review). Each claim below is backed by a dated entry in those digests. Compiled 2026-12-26.

## 1. What FORGE is supposed to be

- Turns ACAS vulnerability and compliance exports into Vulnerability, Compliance and Application POAMs, a Compliance Baseline and an Executive Summary.
- Runs in a locked-down prod: Excel plus Power Query refresh. Python is blocked; macros are often blocked (Trust Center, 06-17) but the user reported "Macros is working on Prod site" on Lite Day 3. Confirm per site.
- A Dev "prebake" (Python driving Excel) builds the workbook so nobody hand-builds it on site. USER (Claude chat A): prebake only has to mirror what a prod Power Query refresh produces; Python, macros and Power Query must give identical outputs.
- Lanes must be interwoven so Power Query keeps working if macros are blocked overnight (USER, 06-17). VBA is optional, never the standard path.
- **FORGE (Full)**: history, run ledger, Assurance Dashboard, PPSM, eMASS preview, Database POAMs, delta baselines. Last user-named working baseline: V24.9 RC15.4.5; Lite was cut from RC15.5.8 on 2026-06-25.
- **FORGE Lite**: the user's idea (06-09): run focused, current findings, Compliance Baseline as the only retained history. Lite must be a profile of Full, not a rewrite (rule set after Lite RC1–RC3 lost the normalization engine by accident).

## 2. Business rules the user set (latest wins)

| Rule | Source |
| --- | --- |
| Compliance severity: Low = Passed → Baseline; Medium = Manual → POAM; High/Critical = Failed → POAM | USER 07-21, also 06-17 and V20–V22.2 rulebooks |
| Severity outranks raw Result; contradictions are flagged, never hidden ("medium and passed cant be a thing") | USER 07-21 |
| Info is a real ACAS tier, not Unknown; Info compliance belongs in the Baseline, not the POAM | USER 06-17; rc89 prod report (2026-11) |
| CAT found exhaustively in every field, numeric and Roman, III before II before I; never inferred from Severity, and Severity never from CAT | USER 07-21 |
| "Sort STIGs for true severity" = reconcile every CAT variant against Severity, not Excel sorting | USER 08-24 |
| Same Plugin ID with different Plugin Output = separate rows; each row lists only the hosts that produced that output | USER 12-15 |
| Closing a Medium/High item needs Status Closed + Justification + Admin Comments; it then moves to the Baseline | USER 06-17; CHATGPT 08-02 rule |
| No rows dropped; only High/FAIL and Medium/MANUAL go to the Compliance POAM | USER (Claude chats) |
| Compliance Baseline should be self-sustaining without an external document if at all possible | USER (Claude chats); debated 08-02 |
| Clear Current Run must keep the seed and operator input that feed the Baseline | USER 07-18 |
| No extra tabs or steps unless needed ("adding another step and another tab?") | USER 08-24 |
| Executive Summary: live on each refresh, distinct Plugin ID counts, SLA and Lifecycle sections, the 10-field ownership header; 4 charts (06-23) | USER, V24.5 chat |
| Vulnerability POAM: no Justification column; current run only | USER, V24 chats |
| Colors: Critical/High/CAT I red, Medium/CAT II amber, Low/CAT III green, fallback amber | Rulebooks; Option A palette |
| Deliverables are runnable standalone files, and the CODEX must hold the real code | USER 08-02, 07-19 |

**Unresolved conflict: SLA days.** V19–V22.2 rulebooks and the user: 21 / 21 / 45 / 180 (vuln) and CAT I 30 / II 90 / III 180 (compliance). CODEX RC3.5.6: 15 / 30 / 90 / 180 / 365, with "Due Soon" moved from ≤5 to <5 days, with no changelog. Needs a user decision.

## 3. Version arc

| Period | Line | Notes |
| --- | --- | --- |
| 06-03 → 06-15 | Process-Scans.py v1 → toolkits v4–v17.2 → v18–v20 → V21/V22.2 rulebooks → CODEX V22.2 RC3.x; FORGE named 06-09; FORGE_lite RC1–RC3 | ChatGPT "Script Improvement Suggestions"; Claude chat C |
| 06-15 → 06-19 | V22.2 RC3.5.5 → RC3.5.6.17 → V23 RC1–RC1.3 → V24 → V24.4 | "Prod Testing Issues"; Day 6/7 prod notes |
| 06-20 → 07-18 | V24.5 Exec Summary; V24.9 RC1 → RC15.5.8 (Full); Lite V24.9 RC1 → RC8; V25 Lite RC2 HF1–HF5 | "V24.5 Executive Summary Issues", "FORGE V24.9 RC15.5 Upgrade"; Claude chat B |
| 07-18 → 09-02 | V25 Lite rc3 → rc90, two lineages sharing numbers | "FORGE LITE DOCTRINE Update"; Claude chat A |
| 2026-11 → 12-15 | Claude rc91 → rc93 on rc86; user ran ChatGPT's rc89 on real prod scans | Claude chat A |

Closest-to-working points the user named: V24.9 RC15.4.5 (Full working baseline), V24.9 Lite RC8 (last version that produced Compliance POAM in prod, 08-31), Lite testing Day 2 (last Excel-confirmed good point in the June line), V25 rc87 (last file edited in prod).

## 4. How the trials failed

**Root cause of the prod Compliance POAM failure (09-02, user Tests 1 and 2, not yet fixed):** V25 reads `tblNormalizedSource` back from the worksheet with `Excel.CurrentWorkbook()`. A prebaked workbook loads; after refreshing Raw and Normalized, Compliance stops loading. V24.9 Lite RC8 kept the chain inside the query graph. Secondary: V25 Clear deletes data rows of query-bound tables (`DataBodyRange.Delete`), RC8 cleared contents. Grouping load was disproven as a cause (same group sizes in RC8 and V25).

**Gates that certified broken builds**
- RC88/RC89 passed every gate, including `compliance_poam_direct_normalized_table=true`, which enforced the exact round-trip that breaks prod. No gate ever tested Clear → save → reopen → refresh.
- Build-time package and binding gates passed while the post-refresh state failed.
- Known gaps (static Executive Summary, missing Route Exceptions KPI) were written as text inside an overall PASS.
- Self-scores and pre-filled PASS tables: v16.2, v17.1 (stub scored 94), v19 RC1 (self-score 92, audit 68), RC15.5.7 "14/14 pass" against 10 user-found failures, "QueryTables PASS" with none present.
- Page-count floors met with boilerplate (V24.1: 114 pages, no code).
- Claude's mashup gate (rc3–rc19) looked only at `connections.xml.rels`; the DataMashup sat in `customXml/item1.xml` all along, so the RUN-0005 "no live queries" diagnosis was wrong. RUN-0005's real problem: queries not bound to sheets, baseline seed not kept.

**Fixes that kept coming back**
- Unbounded `CalculateUntilAsyncQueriesDone` returned in RC46, RC65, RC68, RC70, RC72, RC73; still in VBA at RC81.
- Version identity wrong (RC46 called itself RC8; BUILD_NAME and DISPLAY_VERSION drift).
- Raw Source firewall rule (literal path only) broken by V23 RC1.3 and again by later V25 state reads.
- Compliance routing and CAT rules broken in RC46, RC65, RC70, RC72; RC81 had 50 false CAT Unknowns of 66.
- Dropdown "Stop" error style claimed fixed three times, still missing.
- Per-query `Workbook.Queries` enumeration reintroduced in RC68.

**Wrong layer and scope drift**
- RC87–RC90 rewrote Compliance grouping and Manual State; on 08-31 ChatGPT admitted "we have been optimizing the wrong part".
- About 15 Claude iterations chased zero-touch refresh, which the user said was never required.
- ChatGPT froze Source Pivot removal as "protected against refactoring" the day prod Compliance failed.
- "Prod-scale" milestones (RC81, RC86–RC89: 560/123/97) ran on ChatGPT's synthetic 10,923-row mirror, not real scans; real prod showed 120 vulnerability rows.

**Two assistants, one version number**
- ChatGPT built RC2, RC6 HF1, RC8–RC10 HF1, RC66, RC69, RC72 HF1, RC77, RC87–RC90; the user ran Claude's rc46–rc86 and renamed copies. ChatGPT's RC66–RC77 never ran natively, so their gate lists describe untested code.
- Two different files named rc2 HF4 exist; one wipes Python-filled data.

## 5. CODEX and DOCTRINE in the record

- Rulebooks V20–V22.2 (business rules) → Master Engineering Spec → CODEX (spec, build guide, ops, roadmap, inline code). The CODEX governed Full; Lite was never written into it.
- "DOCTRINE" was never a separate maintained file in ChatGPT; it was the CODEX's rule layer. In Claude chats a FORGE_DOCTRINE doc existed for V24.9 Full (defect classes, auto-FAIL rules).
- The V25 CODEX (RC2, 152 pages, 07-19) was never updated afterwards: it misses the compliance authority rule, the state model, Source Pivot and its reversal, Clear semantics and every RC6–RC90 defect.
- Quality problems: ~45% repeated appendices (RC3.2), boilerplate sections, empty defect register, stub VBA, rules ahead of code, flattened code indentation, manifest hashes that did not match delivered files.

## 6. Open at the end of the record

- Prod Compliance POAM load (root cause known, unfixed).
- Info routing, Cross Reference split, Plugin Output grouping, Severity/CAT colors (rc89, prod).
- Normalized Source slow on wide SCA exports.
- Live Executive Summary refresh (static only).
- Manual State before routing and reopened-seed suppression, never achieved in Power Query.
- Python/M parity tests never run on the M side.
- Full FORGE: native refresh on site never achieved; planned Full V25 rebuild never delivered.
- The Gemini capture in `history/gemini/` holds about 50K of 515K characters; the rest needs a second export.
