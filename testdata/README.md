# FORGE PROD-MIRROR test corpus — **SYNTHETIC, NOT REAL SCAN DATA**

Every row here is made up: fake hosts `prod-mirror-host-NNN` / `dev-app-NNN`, IPs 10.60.x.x / 10.40.x.x, made-up plugin IDs (100001+, 810001+, 920001+) and fake CVE numbers.
Keep it apart from real ACAS exports.

## How it was built
Rebuilt on 2026-12-26 by running ChatGPT's own generator code from its sandbox again, unchanged (`/home/claude/bundle/assistant_code.json`):

| Pack | assistant_code entry | ChatGPT ran it | Replayed script |
|---|---|---|---|
| mirror_full (`FORGE_PROD_MIRROR_TEST_PACK`) | #133 | 2026-08-20T00:27Z | `/home/claude/work/corpus_build/gen_full_133.py` |
| mirror_vul_comp (`FORGE_PROD_MIRROR_VUL_COMP_ONLY`) | #134 | 2026-08-20T00:51Z | `/home/claude/work/corpus_build/gen_vulcomp_134.py` |
| mirror_split_diagnostic (`FORGE_PROD_MIRROR_SPLIT_DIAGNOSTIC`) | #135 | 2026-08-20T01:13Z | `/home/claude/work/corpus_build/gen_split_135.py` |

Entry #132 is an earlier draft of #133. It is saved as `gen_full_132_superseded.py` and was not used.

The only change made to the code was the path rewrite `/mnt/data` → `/home/claude/work/corpus_build/mnt_data`.
The generators need no uploaded input files.
They use no randomness: `random.Random(250819)` is created but never used.
So the CSVs follow directly from the code and should match ChatGPT's originals.
They cannot be compared byte for byte because the original files have expired.

ChatGPT's sandbox had a module called `artifact_tool` that is not available here.
To run the code unchanged, it was replaced with a small shim built on openpyxl (`corpus_build/shim/artifact_tool.py`).
That shim only affects the `.xlsx` files: the companion Baseline/Manual State book and the prototype book.
Their cell values and table names match the original; styling may differ slightly (table style, fills).
Zip SHA-256 values differ from ChatGPT's because zip files store timestamps.

Evidence that the rebuild matches: rc87 static output reproduces every number ChatGPT recorded for this pack.
That covers 10,923 / 560 / 123 / 97, Baseline CAT 33/32/16/16, and the group shapes (Vulnerability averages 9.8 rows per group, max 13; Compliance averages 24.7, max 26).
Details are in `RC87_BASELINE_METRICS.md`.

## Layout
```
mirror_vul_comp/            <- the vulnerability + compliance only variant the user asked for on 2026-08-20 (use this one)
  Run01_PROD_MIRROR/        24 CSV, 10,923 rows (12 vuln = 5,500; 12 compliance = 5,423)
  Run02_PROD_MIRROR/        same shape; controlled severity/result transitions for reopen/close
  DEV_PROD_MIRROR_Compliance_Baseline.xlsx   30 prior-Baseline seed rows + 4 Manual State probes
  FORGE_Compliance_State_Mirror_Prototype.xlsx, EXPECTED_BEHAVIOR.json, MANIFEST.json, README.txt
mirror_full/                <- earlier mixed-family pack (vuln/compliance/app/PPSM/DB)
  Run01_PROD_MIRROR/, Run02_PROD_MIRROR/     24 CSV, 10,923 rows each
  (same companion files)
mirror_split_diagnostic/    <- vul_comp split into VUL_ONLY / COMP_ONLY folders per run (12 files each)
```

## Row counts per file
**mirror_vul_comp, Run01 and Run02 (identical counts):**
01..12_tenable_vuln_NN.csv = 475, 470, 465, 460, 455, 450, 445, 440, 435, 430, 425, 550 (total 5,500).
13..24_scap_compliance_NN.csv = 470, 465, 460, 455, 450, 445, 440, 435, 430, 425, 420, 528 (total 5,423).
Grand total 10,923.

**mirror_full, Run01 and Run02:**
01..10_tenable_vuln = 520, 515, 510, 505, 500, 495, 490, 485, 480, 475 (4,975).
11..18_scap_compliance = 620, 615, 610, 605, 600, 595, 590, 585 (4,820).
19..22_appsec_sca = 260, 255, 250, 245 (1,010).
23_ppsm_inventory = 60.
24_database_scan = 58.
Grand total 10,923.

## Column headers by file type
All CSVs are UTF-8 with a BOM.
- **tenable_vuln**: Scanner, Scan Type, Plugin ID, Plugin Name, Severity, Risk Factor, CVE, Synopsis, Plugin Output, Solution, Host, IP Address, Port, Protocol, First Observed
- **scap_compliance**: Scanner, Scan Type, Policy Name, Plugin ID, Rule ID, STIG ID, CCI, Rule Title, Severity, CAT Level, Cross References, Compliance Result, Check Text, Fix Text, Plugin Output, Host, IP Address, First Observed
- **appsec_sca** (full only): Scanner, Scan Type, Finding ID, Vulnerability ID, CVE, Severity, Vulnerable Package, Package Name, Fixed in, Fix Available, Application, Repository, Description, Plugin Output, First Observed
- **ppsm_inventory** (full only): Scanner, Scan Type, Host, IP Address, Port, Protocol, Service, Status, First Observed
- **database_scan** (full only): Scanner, Scan Type, Plugin ID, Plugin Name, Severity, CVE, Synopsis, Plugin Output, Solution, Database Name, Database Instance, DBMS, Host, IP Address, Port, Protocol, First Observed

## Known limitations as a stand-in for production
These headers are ChatGPT's own invention ("Rule Title", "Compliance Result", "CAT Level" and so on).
They are **not** real ACAS/Tenable.sc compliance export headers.
Real exports have things like "Description", the compliance text inside Plugin Output, "Cross References" and "Risk Factor".
There is no "Description" column, so in compliance files "Rule Title" is the closest thing to a description.

In compliance files each Plugin ID has exactly one Plugin Output: 220 Plugin IDs give 220 (Plugin ID, Plugin Output) pairs.
So this corpus **never** has the same compliance plugin with different outputs.
Vulnerability files do: each of the 280 plugins has exactly 2 output variants.
