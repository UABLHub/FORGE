# ACAS Scan Processing Workflow

End-to-end: drop raw ACAS CSV exports in a folder, let the processor classify and
confirm what each file is, then aggregate everything into one POA&M workbook with a
platform-aware dashboard.

## What's here

**Sample ACAS exports (notional data)** — a folder's worth to test with:

| File | Family | Platform |
|------|--------|----------|
| `ACAS_RHEL_Vulnerability_<date>.csv` | Vulnerability | RHEL |
| `ACAS_RHEL_Compliance_<date>.csv` | Compliance/STIG | RHEL |
| `ACAS_Windows_Vulnerability_<date>.csv` | Vulnerability | Windows |
| `ACAS_Windows_Compliance_<date>.csv` | Compliance/STIG | Windows |
| `ACAS_Database_Vulnerability_<date>.csv` | Vulnerability | Database |
| `ACAS_Database_Compliance_<date>.csv` | Compliance/STIG | Database |

> In the real world you'd start with just two (one vulnerability export, one
> compliance export). The extra platforms are included so the dashboard's
> RHEL / Windows / Database breakouts have something to show.

**Tools**

| File | Purpose | Needs |
|------|---------|-------|
| `Process-Scans.py` | Classify a folder of exports, confirm, aggregate into a workbook | Python 3 + openpyxl |
| `Run-ProcessScans.ps1` | Launch the processor from PowerShell | Python 3 + the .py beside it |

**Sample output**

| File | What it is |
|------|------------|
| `POAM_Aggregated_<date>.xlsx` | Example of the workbook the processor produces from the samples above |

## How it works

### 1. Classify by content (filename is only a hint)
For each CSV the tool reads the header and a sample of rows and decides:
- **Family** — *Vulnerability* if the CVE column is populated; *Compliance/STIG* if
  it sees `Cross References` with `CAT|` tokens, `Family = Policy Compliance`, a
  Compliance Result column, `Type = compliance`, or a compliance engine Plugin ID
  (21156 / 21157 / 24760 / 66758).
- **Platform** — RHEL / Windows / Database / Application / Network / Other, from the
  STIG-ID prefix (RHEL-08, WN10), the Family value, the audit-file name, and plugin
  keywords. The filename is used only as a hint; if filename and content disagree
  the tool flags a **CONFLICT** in the plan and the manifest.

### 2. Show the plan and PAUSE
The tool prints, per file, what it detected, the row count, *why* it classified that
way, and the action it will take — then displays **"PLEASE STAND BY FOR
CONFIRMATION."** You choose:

```
[P]rocess as shown   [C]orrect a file   [S]kip a file   [Q]uit
```

Correcting a file lets you override its Family and Platform; the plan re-displays
until you confirm. Use `--dry-run` to see the plan without processing, or `--yes` to
proceed without the prompt (for scheduled runs).

### 3. Aggregate
- All **vulnerability** scans are combined into one set; all **compliance** scans
  into another.
- Compliance CAT severity is parsed from the Cross References field.
- Only **High/FAILED** and **Medium/MANUAL** compliance rows go into the POA&M.
  **PASSED/Low are excluded** from the POA&M but counted for the compliance pass-rate.
- Aging: a finding is **New** if first seen within the new-window (default 30 days)
  of the latest scan date, else **Existing**. Mandate due dates and OVERDUE status
  use the DoW timelines (vuln Critical/High 21d, Medium 45d, Low 180d; CAT I 30d,
  CAT II 90d, CAT III 180d) measured against the latest scan date.

### 4. Output workbook
- **Ingest Manifest** — the audit record: every file, how it was classified, the
  basis, any conflict, rows in vs kept, and disposition. (Your "what it will do"
  decisions, persisted.)
- **Vulnerabilities (All)** — aggregated, normalized, with Platform, Age, Days Open,
  Mandate, and Mandate Status.
- **Compliance POA&M (All)** — aggregated High/FAILED + Medium/MANUAL only, with CAT,
  Platform, Age, and mandate posture.
- **Dashboard** — findings by platform (vuln and compliance), severity spread, CAT
  spread, per-endpoint-type counts (findings, distinct hosts, avg/host), New vs
  Existing, OVERDUE posture, and compliance checks passed/excluded.

## Run it

```
# interactive, default folder C:\Users\kolaw\Downloads
python Process-Scans.py

# just show the classification plan
python Process-Scans.py --dry-run

# process without the prompt
python Process-Scans.py --input-dir "C:\Users\kolaw\Downloads" --yes

# from PowerShell
powershell -ExecutionPolicy Bypass -File .\Run-ProcessScans.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File .\Run-ProcessScans.ps1 -Yes
```

All data here is **notional — for pipeline testing, not real scan output.**

---

## Robustness — how noise is handled (nothing is dropped)

The processor is built on **conservation of rows**: every data row in every processed
file lands in exactly one visible bin, and the Ingest Manifest reconciles
`Rows In = -> Vuln + -> POA&M + -> Passed + -> Needs Review` for each file (with a
PASS/FAIL reconciliation line). If it ever fails to classify a row, that row is
**quarantined to the "Needs Review" tab with a reason — never silently discarded.**

| Noise / edge case | What the tool does |
|-------------------|--------------------|
| Administrative **preamble** above the table (title, date, agency, ACAS ID, blank rows) | Auto-detects the real header row by matching known ACAS column names in the first 30 lines; skips the preamble and **reports how many rows were skipped**. |
| **Ragged / misaligned** rows (wrong number of fields) | Padded/truncated to header width — never raises, never shifts columns. |
| Compliance row with **no Cross References** | Kept (if FAILED/MANUAL) with **CAT = "Unknown - REVIEW"**; surfaced as an Unknown-CAT count. Not dropped. |
| Vulnerability with **no CVE** | Kept. Vulns are never filtered on CVE. Only quarantined if it has *no* identifier at all (no Plugin, Name, or CVE). |
| **Blank fields** | Kept; formulas tolerate blanks (mandate/age left blank where inputs are missing). |
| **Blank / spacer rows** | Quarantined to Needs Review as "blank / spacer row". |
| **Combo export** (vuln + compliance in one file, or "too many categories" selected) | Flagged **MIXED** in the plan and routed **per row** — CVE rows to Vulnerabilities, STIG rows to the POA&M. |
| **Extra / unknown columns** | Ignored; a note is added if the column count is unusually high. |
| Compliance row whose **result can't be determined** | Quarantined (not assumed passed) with a reason. |
| File with **no recognizable header** (junk file in the folder) | Flagged **Unreadable** and left for manual review — not crashed, not silently skipped. |

### Output additions for review
- **Ingest Manifest** now shows, per file: preamble rows skipped, Rows In, and the
  per-bin routing counts, plus a **Reconciled? YES/NO** column and a bottom-line
  **RECONCILIATION: PASS/FAIL** statement.
- **Needs Review** tab lists every quarantined row with its source file, the reason,
  identifying fields, and a preview of the raw data — so you can fix the source and
  re-import.
- **Dashboard** adds data-quality KPIs: Unknown-CAT count, rows quarantined, and total
  input rows.

### Console flags
`--dry-run` shows the plan (including preamble-skipped and warnings) without
processing. `--list-exceptions` prints the quarantined rows to the console after a run.

---

## v3 workbook & script enhancements

**Why earlier runs missed compliance:** older versions parsed/detected CAT with `CAT|II` (pipe) instead of the real `CAT #II` (hash), leaned on a "Policy Compliance" Family value or a "Compliance Result" column that real exports often lack, and had no quarantine — so unclassifiable rows were silently skipped. All three are fixed: detection keys on the real Cross References STIG tokens + Plugin Output markers, result is resolved from Result text/Severity, and nothing is dropped.

**Workbook tabs now produced:**
ReadMe & Guidance (Finding Key, CAT/mandate definitions, POA&M workflow, tab guide) | Ingest Manifest (with reconciliation) | Validation (missing STIG ID/CAT/Rule ID/Host/IP/dates + duplicate findings) | Dashboard (single, platform-colored: by-platform bars, severity pie, CAT spread, aging buckets 0-30/31-90/91-180/180+, vuln mandate status by platform, Top Findings) | Compliance Summary (Platform x CAT matrix) | Compliance POA&M (All) | Compliance - RHEL / Windows / Database (per tech stack) | Vulnerabilities (All) | Passed Evidence (with `--include-passed`) | Needs Review.

All data ranges are real **Excel Tables** with filters. Compliance POA&M columns now include CCI, Rule ID, Vuln ID, Check Text, Fix Text, Plugin Output (excerpt), Description, Accept Risk Comment, plus working fields Status / POC / Comments / Target Completion. When only compliance files are processed, the empty Vulnerabilities sheet is relabeled "(none this run)" with a grey tab.

**New script behavior:**
- **Duplicate detection** — MD5-hashes every file; byte-identical files (e.g. `... (1).csv`) are flagged and skipped (prompted in interactive mode), so findings aren't double-counted.
- **`--include-passed`** — adds the Passed Evidence tab (PASSED/Low retained for pass-rate).
- Aging buckets, vuln mandate status by platform, Top Findings, and platform colors are all on the single Dashboard.

## Implementation pathways guide

`POAM_Implementation_Pathways_Guide.xlsx` walks through building this same outcome five ways, with an Overview/decision matrix, a Common Logic tab (the shared CAT/POA&M/mandate rules), and a detailed step-by-step tab per pathway:
1. **PowerShell / Python** (the tools here) — fastest, free, offline.
2. **Local Excel Power Query** — no scripting, one refreshable workbook.
3. **M365 Power Automate** — event-driven cloud ingestion + notifications.
4. **M365 Power App (GUI)** — full multi-user app on Dataverse with RBAC and AO approvals.
5. **AWS-centric** — S3 + Lambda + Glue/Athena + QuickSight, fusing Inspector/Security Hub.
