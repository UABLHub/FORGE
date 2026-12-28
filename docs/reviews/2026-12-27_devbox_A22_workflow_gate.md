# FORGE workflow gate: FAIL

Workbook: C:\ACAS\Reports\A22_R01_20261227_220227\FORGE_V25_1_LITE_A22_R01_PROD.xlsx
Checks: 68, failed: 9

## Environment

- Excel 16.0; macros disabled (prod-like)
- FastCombine as built False, under test False, after reopen False
- Table source types: {"qry_RawSource": 3, "qry_NormalizedSource": 3, "qry_NeedsClassification": 3, "qry_VulnerabilityPOAM": 3, "qry_CompliancePOAM": 3, "qry_ApplicationPOAM": 3, "qry_ComplianceBaseline": 3, "qry_RouteReconciliation": 3}
- Expected counts (C:\ACAS\Reports\A22_R01_20261227_220227\FORGE_V25_1_LITE_A22_R01_GATE_RESULT.json): {"qry_RawSource": 10923, "qry_NormalizedSource": 10923, "qry_VulnerabilityPOAM": 560, "qry_CompliancePOAM": 123, "qry_ApplicationPOAM": 0, "qry_ComplianceBaseline": 97}
- Also check Excel > Options > Privacy (Trust Center/Query Options) is not set to 'Always ignore Privacy Level settings'.

## T1_refresh_in_order

| Query | Rows | Seconds | Error |
| --- | --- | --- | --- |
| qry_RawSource | 10923 | 7.6 |  |
| qry_NormalizedSource | 10923 | 389.1 |  |
| qry_NeedsClassification | 0 | 48.0 |  |
| qry_VulnerabilityPOAM | 560 | 201.6 |  |
| qry_CompliancePOAM | 123 | 91.9 |  |
| qry_ApplicationPOAM | 0 | 51.9 |  |
| qry_ComplianceBaseline | 97 | 90.2 |  |
| qry_RouteReconciliation | 10923 | 277.9 |  |

## T2_clear_save_reopen_refresh

| Query | Rows | Seconds | Error |
| --- | --- | --- | --- |
| qry_RawSource | 10923 | 8.5 |  |
| qry_NormalizedSource | 10923 | 390.4 |  |
| qry_NeedsClassification | 0 | 43.4 |  |
| qry_VulnerabilityPOAM | 560 | 197.1 |  |
| qry_CompliancePOAM | 123 | 91.5 |  |
| qry_ApplicationPOAM | 0 | 60.6 |  |
| qry_ComplianceBaseline | 97 | 91.0 |  |
| qry_RouteReconciliation | 10923 | 301.4 |  |

## T3 Refresh All

Nones; still refreshing: None; counts: null

## Python vs Power Query parity

Reference: C:\ACAS\Reports\A22_R01_20261227_220227\FORGE_V25_1_LITE_A22_R01_PYTHON_REFERENCE.xlsx

| Table | Python rows | Power Query rows | Only in Python | Only in Power Query |
| --- | --- | --- | --- | --- |

## Failed checks

- T1_refresh_in_order qry_NormalizedSource under 180s: 389.1s
- T1_refresh_in_order qry_VulnerabilityPOAM under 180s: 201.6s
- T1_refresh_in_order qry_RouteReconciliation under 180s: 277.9s
- T2_clear_save_reopen_refresh qry_NormalizedSource under 180s: 390.4s
- T2_clear_save_reopen_refresh qry_VulnerabilityPOAM under 180s: 197.1s
- T2_clear_save_reopen_refresh qry_RouteReconciliation under 180s: 301.4s
- T3 Refresh All completed: did not run
- Python reference found for row-by-row parity: no *_PYTHON_REFERENCE.xlsx next to the workbook; pass --python-reference
- no script error: STALLED (no progress for 600s) at {"stage": "REFRESH_ALL", "t": 1798430564.8902056}
