# ACAS export columns: what FORGE reads, what it needs, what it ignores

Status: researched 2026-12-26 from Tenable documentation and real-world parsers. Not yet checked
against a live ACAS export from this environment. When one is available, run any export through
the build and compare its header row with this page (see "How to verify" at the end).

## How FORGE treats columns

- **Extra columns are fine.** Raw Source keeps every column of every row, and nothing is dropped.
  Normalized Source picks the columns it knows by name and ignores the rest.
- **Column order doesn't matter.** Columns are matched by header name, never by position.
- **Aliases.** Each logical field has a list of accepted header names. The first non-empty one wins.
- **The POAM row rule works like a pivot table.** A POAM row = finding key + normalized per-host
  output. That is the same as a pivot with Plugin ID and Plugin Output as row fields. Hosts whose
  output is identical share a row. A host with different output gets its own row. Only real
  per-host output columns can feed that key. Description, Synopsis and other plugin-level text are
  the same for every host, so they never do. Using Description was the 12-15 prod defect: Security
  Center calls the column "Plugin Text", rc87 to rc89 didn't know that name, and the key fell back
  to Description.

## Bare minimum to build the POAMs

| Logical field | Why it's needed | Accepted headers (first match wins) |
|---|---|---|
| Plugin ID | Finding identity | Plugin ID, Plugin, Plugin_ID, PluginID, ACAS Plugin ID, Nessus Plugin ID, Tenable Plugin ID |
| Host | Who is affected | DNS Name, Host, Hostname, Asset, NetBIOS Name (display); IP Address, IP, Host IP |
| Severity | Routing and SLA | Severity, Risk, Risk Factor |
| Plugin output | **Row split (pivot rule)** | Plugin Output, **Plugin Text**, Evidence, Output, Finding Details, Actual Value, Details |
| Plugin Name or Synopsis | Readable title | Synopsis, Plugin Name, Name, Title |

Without a plugin output column the build still runs, but every host of a plugin lands on one row.
That is the correct result when there is no output to tell hosts apart.

Compliance also needs **a CAT source**: STIG Severity, CAT, CAT Level, or Cross References with
`CAT|I/II/III`, or CAT text in the output. Without one, CAT is Unknown. CAT is never guessed from
Severity.

## Recommended (used if present)

| Field | Headers | Used for |
|---|---|---|
| Solution | Solution, Fix Text, Recommendation, Remediation Steps | POAM remediation |
| CVE | CVE, CVE ID | Vulnerability POAM, cross-check |
| Cross References | Cross References, CrossReferences, References, Reference, STIG Reference | Raw Cross Reference column; CAT provenance is retained separately in CAT Source Field and CAT Source Value |
| STIG Severity | STIG Severity | CAT (I / II / III), first tier |
| Port / Protocol | Port, Protocol | Host detail |
| First Discovered / Last Observed | First Discovered, First Observed, First Seen, Last Observed, Last Seen | Age, SLA start |
| Family | Family, Plugin Family | Telling compliance apart from vulnerability (e.g. "Unix Compliance Checks") |
| Check Type | Check Type | Telling compliance apart from vulnerability |
| Repository | Repository | Context only |

## Tenable Security Center (ACAS) "vulnerability detail" CSV: full known column set

Plugin, Plugin Name, Family, Severity, IP Address, Protocol, Port, Exploit?, Repository, MAC Address,
DNS Name, NetBIOS Name, **Plugin Text**, First Discovered, Last Observed, Exploit Frameworks, Synopsis,
Description, Solution, See Also, Risk Factor, STIG Severity, CVSS Base Score, CVSS Temporal Score,
CVSS Vector, CPE, CVE, BID, Cross References, Vuln Publication Date, Patch Publication Date,
Plugin Publication Date, Plugin Modification Date, Exploit Ease, Check Type, Version.
Newer releases add CVSS v3/v4 scores and vectors, VPR, EPSS, Agent ID, Host UUID, OS / OS CPE,
Recast Risk, Accepted Risk, Vulnerability Priority Rating, and more. Every Security Center export
dialog lets the user pick columns, so any subset of these can show up.

## Nessus CSV (scanner export)

Plugin ID, CVE, CVSS v2.0 Base Score, Risk, Host, Protocol, Port, Name, Synopsis, Description,
Solution, See Also, **Plugin Output**, plus optional STIG Severity, CVSS v3, VPR, EPSS, Risk Factor,
BID, XREF, MSKB, Plugin Publication Date, Plugin Modification Date, Metasploit / Core Impact / CANVAS.

## Compliance (audit) results

- Compliance checks come through as plugins (for example the Unix, Windows and Database Compliance
  Checks families). Each check result is one row per host.
- The check details sit inside the per-host output (Plugin Text / Plugin Output): check name,
  information, **Result** (PASSED / WARNING / FAILED / ERROR), **Actual Value**, **Policy Value**, solution
  and reference. In .nessus files they are `cm:compliance-*` elements, for example
  compliance-check-name, compliance-result, compliance-actual-value, compliance-policy-value,
  compliance-reference, compliance-audit-file, compliance-benchmark-name/-version and
  compliance-control-id.
- The ACAS severity reflects the result: Info / Low = PASSED, Medium = WARNING (manual review),
  High / Critical = FAILED. FORGE routes on that: Low and Info go to Baseline, Medium and above go to
  POAM, and conflicts are flagged and kept in the POAM.
- Two hosts with the same check but a different Actual Value get different POAM rows, because the
  output differs. That is the pivot rule above.
- Tenable Vulnerability Management (cloud) host-audit exports use other names (Audit Name, Audit
  File, Benchmark, Control ID, Compliance Check ID, Actual Value, Policy Value, Result). They are not
  aliased yet. ACAS uses Security Center, so this is a Track B item.

## Names reported by Gemini, not yet in code (verify against a real header row)

- Vulnerability: CVSS V2 Base Score, CVSS V3 Base Score, VPR Score, Asset Criticality Rating (unsure),
  Operating System (unsure).
- Compliance: Check Name, Compliance Check Name, Check Result, Result, Status (unsure). These depend on
  which Security Center report the export came from. a12 already reads the `Result:` line inside
  Plugin Text, so a separate Result column is a bonus, not a requirement.

## Known limits

- The output key uses the first 500 characters of normalized output, in both lanes. Two outputs
  that agree for 500 characters and differ after that share a row. Track B should key on a full
  hash.
- Track A12 parses explicit Result: lines (PASSED / WARNING / FAILED / ERROR) in Plugin Text or Plugin Output.
  Scanner Result and Scanner Result Validation are diagnostic columns; CONFLICT is visible but does not
  change severity-derived routing or the existing structured-result conflict rule. Multiple distinct
  recognized results are retained and any disagreement stays flagged. Native Excel verification remains pending.

## How to verify against a real export

1. Copy the header row of a real ACAS vulnerability export and a real compliance export. Headers
   only, no data.
2. Compare them with the tables above. Any per-host output column not named here has to be added to
   the plugin output aliases in both lanes.
3. `tests/test_rules.py` has Security Center header fixtures (`SC_HEADERS`). Replace them with the
   real header row and rerun `pytest`.

Sources: Tenable developer docs (export file formats, compliance data export plugins), Tenable
Security Center compliance elements (cyber exposure study), Tenable VM findings and host audit
export field maps, and a public parser of Tenable/Nessus "vulnerability detail" CSVs that lists the
Security Center header set.
