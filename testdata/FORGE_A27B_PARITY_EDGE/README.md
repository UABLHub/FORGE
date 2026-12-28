# a27b parity edge fixture (inputs, Python/M parity, routing)

Synthetic only: documentation IP ranges (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24) and `*.example.test`
hosts. Written by `tools/make_a27b_parity_fixture.py`; committed byte-exact (`testdata/** -text`).
`tests/test_a27b_inputs_routing.py::test_fixture_is_the_generator_output` keeps the two in step.

Optional native run (D7: not part of the usual mirror run):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ACAS\FORGE_A14\tools\Run-ForgeDevTest.ps1 -InputDir C:\ACAS\FORGE_A14\testdata\FORGE_A27B_PARITY_EDGE\inputs
```
The runner builds the Python reference from the same files; the workflow gate compares the refreshed Power Query
tables with it cell for cell. Python lane counts: Vulnerability POAM 19, Compliance POAM 1, Application POAM 1,
Compliance Baseline 2, Needs Classification 7.

| File | What it probes | Expected (both lanes) | Why that is right |
|---|---|---|---|
| 01-vuln-non-bmp | emoji / CJK Ext-B in Plugin Output and title; a pair at units 499/500, at 498/499, at title unit 179/180, at the 32,767 cap; hosts `Ａ-host` and `😀-host` on one finding | 7 POAM rows with the text intact; key cuts step back off a pair; 270006 ends ` ... (+7263 more characters)`; 270007 host list starts `😀-host` | R2 B1: a cut never splits a pair and M never errors on one; R2 m2: ordinal is UTF-16 units (U+FF21 sorts after a pair) |
| 02 / 03 dup-headers | `Plugin Output` and `PLUGIN OUTPUT` in opposite orders in two files; one row where only the upper-case copy has a value | 270101 `A canonical spelling wins`, 270102 `B canonical spelling wins`, 270103 the copy's value | ChatGPT B05: one precedence contract (exact spelling first), never column order or file |
| 04-d3-severity-matrix | no Plugin ID, no CVE: Critical, High, Medium, Low, Info, blank severity; a blank line; an identified compliance check; an identified application finding; a Medium with a CVE | Critical, High → Vulnerability POAM, Flags `Unclassified – no Plugin ID`; Medium, Low, Info, Unknown → Needs Classification; blank line → Source Pivot Only; compliance → Compliance POAM; application → Application POAM; CVE → Vulnerability POAM, no flag | D3 (Critical/High on the POAM, below that Needs Classification, never hidden); identified findings keep their route |
| 05-reserved-metadata-headers | the export has SourceFile (`STIG_benchmark_export.csv`), ImportStatus, SourceRow, `__a26b_merge_Plugin Output` columns | imports; those columns become `<name> (export)`; the row stays a Vulnerability POAM row | ChatGPT M07: M import never breaks and FORGE's own SourceFile is never spoofed (STIG would make it Compliance) |
| 06-utf8-literal-replacement-char | valid UTF-8 with `café` and a literal U+FFFD | UTF-8, `café � …` | ChatGPT M08: only an invalid byte sequence means Windows-1252 (RC1 gave `cafÃ© ï¿½`) |
| 07-stray-nul-byte | a NUL in the second byte | UTF-8; the NUL becomes a space; the row routes | ChatGPT M08: a stray NUL is not UTF-16 (RC1 read the file as UTF-16 and lost it) |
| 08-preamble-two-header-words | a preamble line `Filters: ,Severity,Plugin Name` | `Imported_HEADERLINE4` | R3-3: the line with the most header names is the header |
| 09-preamble-35-lines | 35 preamble lines | `Imported_HEADERLINE36` | R3-3: window widened from 30 to 100 lines |
| 10-not-a-scan-export | `Asset Tag,Owner,Location` | `Imported_NOHEADER`; 2 rows on Needs Classification; GATE warning | R1 MAJOR-4: a non-scan CSV is never a clean import, its rows never vanish |
| 11-inventory-without-id-column | `Host,IP Address,Port,Description` | `Imported_NOIDCOLUMN`; 1 row on Needs Classification | the header has scan words but nothing that identifies a finding |
| 12-header-only / 13-zero-bytes | no data rows | one placeholder Raw Source row each: `Imported_NOROWS` / `Imported_NOHEADER_NOROWS`, SourceRow 1, ImportError `No data rows`; Source Pivot Only | a truncated export must stay visible (D2b would otherwise read its findings as fixed) |
| 14-header-alias-case | `PLUGIN ID`, `plugin name`, `ip address`, `LAST OBSERVED`, `endpoint`, `line number` | one Vulnerability POAM row; Last Observed read in both lanes | ChatGPT M05: the registry covers every looked-up name |
| 15-compliance-baseline-caps | one passing check on 1,500 hosts plus a second output; a passing check whose evidence key exceeds 32,767 | Baseline Host (IP) ends `... (+N more)` within the limit; the long one's EvidenceVariantKeyList is `... (+1 more)`; Route Reconciliation all PASS | R2 M2, ChatGPT M06: the marker survives the Baseline union; R3-4: no ORPHAN for the second output |

GATE_RESULT `metrics.input_safety.import_warnings` lists 10, 11, 12, 13 (NOHEADER, NOIDCOLUMN, NOROWS,
NOHEADER+NOROWS); `redecoded_files` is empty; `preamble_skipped_files` lists 08 (line 4) and 09 (line 36).
