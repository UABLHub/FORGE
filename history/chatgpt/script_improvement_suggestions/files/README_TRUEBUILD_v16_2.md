# ACAS POA&M TRUEBUILD v16.2

This package is the full consolidated TRUEBUILD requested: a full-tab workbook, validated Executive Summary chart source ranges, Python-capable tools, Level 1 Power Query preconfiguration files, standalone Excel pathway workbook, pathway guide, and synthetic test data.

## Key validation performed

- Full workbook tab set generated.
- Executive Summary contains 8 native Excel charts.
- Chart source tables are populated and non-overlapping.
- Formula error marker scan found no `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, or `#N/A` markers.
- Ingest Manifest includes reconciliation logic and sample PASS.
- POA&M tabs are separated from grouped analysis tabs.
- Finding History retains individual instance rows.

## Run Python

```powershell
powershell.exe -ExecutionPolicy Bypass -File "C:\ACAS\Tool\Run-ProcessScans_v16_2.ps1" `
  -InputDir "C:\ACAS\Run01" `
  -OutDir "C:\ACAS\Reports" `
  -HistoryBook "C:\ACAS\Reports\ACAS_POAM_Master.xlsx" `
  -RunID "RUN-001" `
  -Yes `
  -IncludePassed
```

## Workbook layers

1. Executive Summary — senior leadership/AO overview with trends and charts.
2. Vulnerability POAM and Compliance POAM — operational trackers.
3. All Vulnerabilities and All Compliance — grouped/pivot-style analysis views.
4. All Current Findings Pivot — standalone pivot-style summary.
5. Finding History — individual host/IP evidence.
6. Import History, Ingest Manifest, Validation, Passed Evidence, Needs Review — audit/control tabs.

## Power Query

This is Level 1 preconfiguration. The `.pq` files and workbook tabs contain the full M code and install order. True Level 2 embedded Queries & Connections requires Excel Desktop authoring.
