**ACAS POA&M V22.1 Engineering Rulebook  
**Solution 1 \| Standalone Excel + Power Query Primary Production
Design  
Python-first test harness for local validation

Generated: 2026-06-08 10:30

# 1. System Purpose and Production Priority

The V22.1 solution is an Excel-first ACAS/Nessus and SCAP/STIG POA&M
tracking and compliance baseline workbook. The primary production
pathway is Standalone Excel with Power Query/M logic. Python is a
development, build, validation, migration, and local test harness that
must produce the same workbook assets, tables, schemas, keys, statuses,
baseline repository structures, and metrics as the standalone Excel/PQ
implementation.

The rulebook, not Python, is the authoritative source of business logic.
Python and Power Query must both implement this rulebook identically.

# 2. Immediate Production vs Development Roles

Production primary: Standalone Excel workbook with embedded or manually
configured Power Query. Production secondary: manual Excel operation
using generated workbook tables. Development/testing: Python-first
toolkit used to validate schema, logic, charts, date typing,
persistence, and workbook layout before production testing. Optional:
VBA or Google Apps Script can provide live row movement but must not be
required for production.

# 3. Workbook Architecture

Visible tabs shall remain operationally lean: Executive Summary,
Vulnerability POAM, Compliance POAM, Current Findings Explorer,
Compliance Baseline Repository, Finding History, Assurance Dashboard,
Run Ledger, and ReadMe. Platform-specific tabs are not required because
Current Findings Explorer provides filtered views. Needs Review is not a
separate operational tab; it is a Status value and row-level formatting
condition.

| **Pathway**                    | **Production Role**                     | **Requirement**                                                                       |
|--------------------------------|-----------------------------------------|---------------------------------------------------------------------------------------|
| Standalone Excel + Power Query | Primary production use                  | Must implement all V22.1 rules and generate operational workbook views.               |
| Python-first Toolkit           | Non-production development/test harness | Must build same assets/results and validate before production testing.                |
| VBA Macro Appendix             | Optional enhancement                    | May automate refresh/stacking/live movement; not required and risk-accepted only.     |
| Google Apps Script Appendix    | Optional testing convenience            | Only for Google Sheets smoke tests; not authoritative.                                |
| Solution 2 v00 Future Modules  | Future architecture                     | Asset/software/PPS/AWS/cloud baselines reserved; not implemented in Solution 1 V22.1. |

# 4. FindingKey, InstanceKey, CVE Explosion, and Sanitization

FindingKey and InstanceKey are immutable processing keys. Every
implementation shall sanitize component text before constructing keys by
replacing embedded pipe delimiters with hyphens, normalizing CR/LF/TAB
to spaces, trimming leading/trailing whitespace, and collapsing repeated
spaces.

| **Object**                        | **Formula**                         | **Example**                                                   |
|-----------------------------------|-------------------------------------|---------------------------------------------------------------|
| Vulnerability FindingKey          | VUL\|Platform\|PluginID\|CVE        | VUL\|Windows\|26917\|CVE-2020-26917                           |
| Fallback Vulnerability FindingKey | VUL\|Platform\|PluginID\|PluginName | VUL\|RHEL\|12345\|Unsupported Package Detected                |
| Compliance FindingKey             | COMP\|Platform\|STIGID\|RuleID\|CAT | COMP\|Database\|SQL6-D0-004500\|SV-213902_rule\|CAT II        |
| InstanceKey                       | Platform\|Host\|IP\|FindingKey      | Windows\|WIN01\|10.0.0.1\|VUL\|Windows\|26917\|CVE-2020-26917 |

Multi-CVE handling is mandatory: one scanner row listing multiple CVEs
shall be exploded into one normalized record per CVE. This removes
Python/PQ ambiguity and enables granular closure and reporting.

### Python key sanitization and CVE explosion concept

def clean_key_component(value):  
s = str(value or '').replace('\|', '-').replace('\r',' ').replace('\n','
').replace('\t',' ')  
return re.sub(r'\s+', ' ', s).strip()  
  
def split_cves(raw):  
cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(raw or '').upper())  
return cves or \[''\]

# 5. Platform Classification

Platform classification must inspect Plugin Family, STIGID/RuleID,
Plugin Name, Synopsis, Description, Source File, and finally Host/DNS.
Database indicators win over Windows-looking hostnames when plugin
family, STIGID, or rule evidence indicates database.

| **Platform**       | **Indicators**                                                                    |
|--------------------|-----------------------------------------------------------------------------------|
| Database           | Plugin Family=Databases; SQL, Oracle, MySQL, PostgreSQL, DB2, SQL6/O19C STIG IDs. |
| Windows            | WN STIG IDs, Windows plugin family/name, Windows policy indicators.               |
| RHEL               | RHEL, Red Hat, Linux, RHSA, yum, dnf, RHEL STIG.                                  |
| Container/Registry | Docker, Kubernetes, image digest, container registry, ECR.                        |
| Application        | Apache, Tomcat, middleware, application framework.                                |
| Cloud              | AWS, Azure, GCP, IAM, S3, EC2, cloud config.                                      |
| Network            | Cisco, switch, router, firewall, network device.                                  |

# 6. Vulnerability POAM Schema

The Vulnerability POAM is a lean active remediation tracker. No
Vulnerability Baseline Repository exists in Solution 1. Closed/removed
vulnerability evidence is retained in Finding History, trends, and Run
Ledger.

| **Column**                | **Purpose**                                                                      |
|---------------------------|----------------------------------------------------------------------------------|
| POAM ID                   | Generated row identifier.                                                        |
| Plugin ID                 | ACAS/Nessus plugin traceability.                                                 |
| Plugin Name               | Human-readable plugin title.                                                     |
| CVE                       | Exploded CVE or blank fallback.                                                  |
| Severity                  | Critical/High/Medium/Low/Info.                                                   |
| Plugin Output             | Raw ACAS/Nessus evidence.                                                        |
| Remediation Steps         | Solution/fix text.                                                               |
| Host (IP)                 | Stacked host/IP evidence.                                                        |
| Status                    | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed. |
| Assigned To               | Owner.                                                                           |
| Due Date                  | True Excel date.                                                                 |
| SLA Status                | OVERDUE/Due Soon/Near Due/On Track/No Due Date.                                  |
| Target Completion         | True Excel date.                                                                 |
| Actual Completion         | True Excel date.                                                                 |
| Last Modified             | True date/datetime.                                                              |
| Milestones & Updates      | Manual history, newest on top.                                                   |
| Admin Comments & Evidence | Manual evidence/comments.                                                        |
| FindingKey                | Hidden support key.                                                              |

# 7. Compliance POAM Schema

Compliance POAM is STIG/SRG-oriented while preserving ACAS/Nessus
traceability. CAT is a standalone column. Severity and Result are paired
because grouping returns an aligned compliance assessment state. STIGID,
RuleID, and CCI are stacked into Control Reference. Distinct host counts
belong in Explorer/Dashboard, not POAM.

| **Column**                | **Purpose**                                                                      |
|---------------------------|----------------------------------------------------------------------------------|
| POAM ID                   | Generated compliance POAM identifier.                                            |
| Plugin ID                 | ACAS/Nessus dashboard traceability.                                              |
| Synopsis                  | Human-readable plugin/control title.                                             |
| Control Reference         | Stacked STIG ID, Rule ID, CCI.                                                   |
| CAT                       | CAT I/CAT II/CAT III/Unknown.                                                    |
| Severity (Result)         | Example: High (FAILED), Medium (MANUAL), Low (PASSED).                           |
| Plugin Output             | Raw scanner evidence; not the same as Result.                                    |
| Remediation Steps         | Fix text/remediation guidance.                                                   |
| Host (IP)                 | Stacked host/IP evidence.                                                        |
| Status                    | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed. |
| Justification             | Required when Status=Closed.                                                     |
| Assigned To               | Owner.                                                                           |
| Due Date                  | True Excel date.                                                                 |
| SLA Status                | Due posture.                                                                     |
| Target Completion         | True Excel date.                                                                 |
| Actual Completion         | True Excel date.                                                                 |
| Last Modified             | True date/datetime.                                                              |
| Milestones & Updates      | Manual notes.                                                                    |
| Admin Comments & Evidence | Manual evidence/comments.                                                        |
| FindingKey                | Hidden support key.                                                              |

| **Compliance Status** | **Meaning**                                                                                       | **Formatting**                  |
|-----------------------|---------------------------------------------------------------------------------------------------|---------------------------------|
| NEW-Open              | FindingKey never previously observed. Auto transitions to Open next run unless manually changed.  | Same fill as Open; yellow font. |
| Open                  | Known active deficiency requiring action.                                                         | Open fill/font.                 |
| In Progress           | Remediation or review actively underway.                                                          | Blue.                           |
| Pending Validation    | Believed addressed, awaiting validation.                                                          | Amber.                          |
| Reopened              | Previously closed or absent finding returned.                                                     | Dark orange/red.                |
| Needs Review          | Data/logic/classification issue requiring analyst review. Entire row orange except special cells. | Orange.                         |
| Closed                | No longer active in Compliance POAM; requires Justification.                                      | Gray.                           |

| **Justification**    | **Meaning**                                                |
|----------------------|------------------------------------------------------------|
| Remediated           | Validated corrected or no longer failing.                  |
| Accepted Risk        | Risk accepted by appropriate authority.                    |
| False Positive       | Finding determined invalid.                                |
| Not Applicable       | Control does not apply to environment.                     |
| Superseded           | Replaced by newer/alternate requirement.                   |
| Technical Dependency | Closure/exception driven by external technical dependency. |

# 8. Compliance Baseline Repository

The Compliance Baseline Repository is a baseline decisions and audit
completion repository. It contains PASSED, FAILED, and MANUAL
observations, plus closed compliance decisions and justifications. It
supports STIG audit completion tracking per Benchmark/Audit Name and
Version.

| **Required Field**     | **Notes**                                                                                                   |
|------------------------|-------------------------------------------------------------------------------------------------------------|
| Benchmark / Audit Name | Examples: Windows Server 2022 STIG, RHEL 9 STIG, SQL Server 2019 STIG.                                      |
| Benchmark Version      | Examples: V3R2, V2R4.                                                                                       |
| ACAS Policy Name       | Policy or scan name used to produce evidence.                                                               |
| Scan Type / Policy     | Credentialed Vulnerability, Compliance Audit, SCAP/STIG, Discovery.                                         |
| Audit File             | Source file.                                                                                                |
| Audit Date             | True date derived from scan metadata/date fields/file date.                                                 |
| Platform               | Windows/RHEL/Database/etc.                                                                                  |
| Host (IP)              | Resource evidence.                                                                                          |
| Plugin ID              | ACAS/Nessus trace.                                                                                          |
| Synopsis               | Human-readable title.                                                                                       |
| Control Reference      | STIG/Rule/CCI stacked.                                                                                      |
| CAT                    | Standalone.                                                                                                 |
| Severity (Result)      | Paired display.                                                                                             |
| Status                 | Current compliance status.                                                                                  |
| Justification          | Required for closed.                                                                                        |
| Completion Group       | Complete - Passed, Complete - Closed with Justification, Open - Failed, Open - Manual, Open - Needs Review. |
| FindingKey             | Hidden/support key.                                                                                         |

# 9. SLA and Reopened Recurrence Logic

Due Date is earliest FirstObserved in the current recurrence cycle plus
SLA days. Absolute historical first observed must not make a newly
reopened finding instantly overdue. Reopened findings use
RecurrenceStartDate from the first observed date after the prior Closed
state.

| **Type**           | **SLA**                        |
|--------------------|--------------------------------|
| Vuln Critical/High | 21 days                        |
| Vuln Medium        | 45 days                        |
| Vuln Low/Info      | 180 days                       |
| Compliance CAT I   | 30 days                        |
| Compliance CAT II  | 90 days                        |
| Compliance CAT III | 180 days                       |
| Unknown CAT        | Needs Review; no CAT fallback. |

### Due date logic concept

def due_date(first_observed, recurrence_start, status, sla_days):  
anchor = recurrence_start if status == 'Reopened' and recurrence_start
else first_observed  
return anchor + timedelta(days=sla_days) if anchor and sla_days else
None

# 10. Needs Review and Unknown CAT

Missing CAT for compliance shall not default to CAT II. It shall set
Status=Needs Review. Needs Review is visible in POAM/Explorer and
row-highlighted orange. It is not a separate tab in V22.1.

# 11. Executive Summary Requirements

Executive Summary shall include system/ownership information,
benchmark/audit/scan information, KPI cards, run delta, vulnerability
posture, compliance posture, SLA health, trends, platform ranking,
ownership dashboard, aging analysis, top findings, compliance decision
summary, STIG audit completion, data integrity, and run governance at
the bottom.

| **Section**               | **Required Content**                                                                                                                                                            |
|---------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| System/Ownership Header   | System Name, Acronym, Package, Environment, Classification, Mission Owner, System Owner, Information Owner, ISSM, ISSO, AO, Reporting Period, Generated Date, Workbook Version. |
| Benchmark/Audit/Scan Info | Benchmark/Audit Name, Benchmark Version, Audit Date, Assessment Type, ACAS Policy Name, ACAS Scan Type/Policy, Repository, Scan Window.                                         |
| KPI Cards                 | Open Vulns, Open Compliance, NEW-Open, Overdue, Closed This Run, Needs Review.                                                                                                  |
| Trend Section             | Open findings and overdue trend by run.                                                                                                                                         |
| STIG Completion           | Completion % per Benchmark/Audit Name Version.                                                                                                                                  |
| Charts                    | Severity, CAT, Status, SLA Health, Platform Risk, Ownership, Aging, Top Findings, Compliance Decision Summary, STIG Completion.                                                 |
| Run Governance            | RunID, rows imported, quarantined, opened/closed, net change, run status; lower priority bottom section.                                                                        |

# 12. Query-Driven Routing vs Live Teleporting

Production standalone Excel shall prefer query-driven routing, not
physical row movement. Active Compliance POAM is a filtered view of
compliance master/status data where Status \<\> Closed. Compliance
Baseline Repository is a filtered view where Status=Closed or PASSED
baseline evidence applies. VBA/Apps Script live teleporting is optional
only and risk-accepted because it can conflict with Power Query refresh
and duplicate records.

# 13. Power Query Implementation Procedure

Power Query must use Table.Combine across all files, alias-safe field
access, mandatory CVE explosion, key sanitization, CAT parse order CAT
III-\>CAT II-\>CAT I, status/justification validation, and query-driven
routing. The pre-bake seed utility is included in the toolkit for
Excel-authored seed workbooks.

### Power Query key concept

// sanitize before keying  
fxClean = (v as any) as text =\>
Text.Trim(Text.Replace(Text.Replace(Text.Replace(Text.From(v ?? ""),
"\|", "-"), "#(lf)", " "), "#(tab)", " "));  
// Vulnerability key after CVE explosion  
"VUL\|" & \[Platform\] & "\|" & \[PluginID\] & "\|" & (if \[CVE\] \<\>
"" then \[CVE\] else \[PluginName\])  
// Compliance key  
"COMP\|" & \[Platform\] & "\|" & \[STIGID\] & "\|" & \[RuleID\] & "\|" &
\[CAT\]

# 14. Python Test Harness Procedure

Python test output is used to validate the V22.1 schema and logic before
production Excel/PQ testing. Python output must not introduce columns,
statuses, or routing that the standalone Excel/PQ production
implementation cannot reproduce.

### Local test command

powershell.exe -ExecutionPolicy Bypass -File
.\Run-ProcessScans_v22_1.ps1 \`  
-InputDir "C:\ACAS\Run01" \`  
-OutDir "C:\ACAS\Reports" \`  
-HistoryBook "C:\ACAS\Reports\ACAS_POAM_Master.xlsx" \`  
-RunID "RUN-V22-TEST" \`  
-OutputName "ACAS_POAM_V22_1_Test.xlsx" \`  
-Yes

# 15. Validation and Acceptance Tests

| **Test**                        | **Pass Criteria**                                                        |
|---------------------------------|--------------------------------------------------------------------------|
| Workbook builds                 | Required tabs present, headers on row 1, no repair prompt.               |
| Compliance schema               | Columns match V22.1 compact schema; no staging columns.                  |
| Plugin Output/Remediation Steps | Both present in Vuln and Compliance POAM.                                |
| Compliance baseline             | PASSED/FAILED/MANUAL present with completion groups.                     |
| STIG completion chart source    | Completion % generated per benchmark/audit.                              |
| NEW-Open lifecycle              | New keys NEW-Open; next run transitions to Open unless manually changed. |
| Justification enforcement       | Closed compliance + blank Justification flagged.                         |
| Scope-aware closure             | Different-scope run does not mass close.                                 |
| InstanceKey                     | Platform\|Host\|IP\|FindingKey exactly after component sanitization.     |
| Dates                           | Due, Target Completion, Actual Completion, Last Modified are true dates. |
| Executive summary               | Header, charts, trends, completion, ownership, data quality present.     |

# Appendix A – Status and Justification Lists

### Dropdown values

Vulnerability Status = NEW-Open, Open, In Progress, Pending Validation,
Reopened, Needs Review, Closed  
Compliance Status = NEW-Open, Open, In Progress, Pending Validation,
Reopened, Needs Review, Closed  
Compliance Justification = Remediated, Accepted Risk, False Positive,
Not Applicable, Superseded, Technical Dependency

# Appendix B – Solution 2 Reserved Architecture

Asset Baseline Repository, Software Baseline Repository, and PPS
Baseline Repository are reserved for Solution 2 v00. Inputs may include
ACAS/Nessus, AWS Config, CloudTrail, Security Hub, Inspector, SSM
Inventory, CMDB exports, VPC Flow Logs, and firewall exports. These are
explicitly future modules and shall not drive Solution 1 V22.1
implementation complexity.
