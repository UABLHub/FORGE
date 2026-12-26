# FORGE reference lineage

Frozen copies of past generators. Nothing in `reference/` is edited; new work happens elsewhere in the repo and is tested against these files. Hashes are in `SHA256SUMS`.

## FORGE Lite V25

| File | Origin | Verified |
| --- | --- | --- |
| rc6 … rc81 | Uploaded by the user to ChatGPT (FORGE LITE DOCTRINE Update chat) | rc73 and rc76 hashes match the ones recorded in the Claude chat |
| rc86 | Built by Claude; uploaded to ChatGPT | Hash `181a481d…` matches Claude's original |
| rc87 | Rebuilt by replaying ChatGPT's patch (history/chatgpt_patches/step_164) on rc86 | rc88 built from this file matches the user's executed rc88, so rc87 is exact |
| rc88 | Rebuilt: steps 174 + 177 on rc87 | Matches `executed_script_sha256` in RC88_R01 gate result (`9981637…`) |
| rc89 | Rebuilt: step 192 on rc88 | Matches `executed_script_sha256` in RC89_R01 gate result (`efbc06f…`) |
| rc90 | Rebuilt: steps 205 + 208 on rc89 | Never run in prod; ChatGPT recommended shelving it |

**Workbook check (2026-12-26):** all 41 Power Query queries embedded in `FORGE_V25_0_LITE_RC87_R01.xlsm`, `RC88_R01` and `RC89_R01` match the queries the rebuilt rc87, rc88 and rc89 generate, character for character after whitespace. Tool: `tools/cmp_queries.py`. The workbooks themselves are kept out of git.

rc87 dated 2026-08-24 is the last V25 file edited in prod. rc89 is the last V25 run on real prod scans.

## FORGE Lite V24.9

| File | Origin | Note |
| --- | --- | --- |
| forge_lite_v249_rc8.py | Uploaded to ChatGPT 2026-08-31 | The user's last recalled version that produced Compliance POAM in prod |

## Root cause carried forward (ChatGPT, 2026-09-02, from the user's Tests 1 and 2)

- A prebaked RC89 loads Compliance POAM. After refreshing Raw then Normalized, Compliance POAM stops loading.
- V25 reads `tblNormalizedSource` back from the worksheet with `Excel.CurrentWorkbook()`. V24.9 RC8 kept the chain inside the query graph (`qry_RawSource` → `qry_NormalizedSource` → `qry_SourcePivot` → `qry_CompliancePOAM`).
- Secondary: V25's Clear uses `DataBodyRange.Delete` on query-bound tables; RC8 used `ClearContents`.
- Not primary: grouping load (same group sizes in RC8 and V25 on the 10,923-row mirror), CAT logic, Manual State, baseline.
