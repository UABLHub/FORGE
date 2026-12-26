**ACAS POA&M V21  
Engineering Rulebook**

*Authoritative Technical Specification for Python-First Processing,
Standalone Excel, Power Query, VBA, Baseline Repositories, Run
Governance, and Future Database/M365/AWS Implementations*

**Version 21.0 \| Production Engineering Standard**

Generated: 2026-06-07

| **Primary Use**                                                            | **Immediate Production Priority**                                                                                                                                |
|----------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Python-first workbook generation and standalone Excel workbook operations. | Build and validate the V21 operational workbook that supports active POA&M work, baseline repositories, closure governance, run rollback, and ISSM/AO reporting. |

# Document Control

| **Item**                 | **Value**                                                                                                                                                    |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Document Name            | ACAS POA&M V21 Engineering Rulebook                                                                                                                          |
| Version                  | 21.0                                                                                                                                                         |
| Status                   | Production Engineering Standard / Build Baseline                                                                                                             |
| Primary Implementation   | Python-first processor generating an operational Excel workbook                                                                                              |
| Secondary Implementation | Standalone Excel with Power Query, optional pre-baked M, optional VBA persistence                                                                            |
| Future Implementations   | SharePoint Lists, Dataverse, SQL Server, PostgreSQL, AWS RDS/Aurora/Athena, or equivalent persistence backend                                                |
| Source Basis             | V20 technical rulebook, v19 unified implementation guidance, Power Query bake utility, VBA persistence concept, and V20 three-run test verification findings |

| **Version** | **Change Summary**                                                                                                                                                                             | **Operational Impact**                                                         |
|-------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| V17.x       | Introduced workbook visuals, validation tabs, color model, and grouping concepts.                                                                                                              | Validated visual layer but exposed stubbed processor and Power Query mismatch. |
| V18/V19     | Unified Python / Power Query / VBA / M365 pathway concepts.                                                                                                                                    | Defined persistence model and pathway parity expectations.                     |
| V20         | Python-first tool generated workbook directly with charts, real dates, dropdowns, direct fills, staging protection, and computed validation.                                                   | Proved major engine functionality but exposed persistence and closure defects. |
| V21         | Adds scope-aware closure, baseline repositories, run ledger, rollback governance, status/workflow/disposition split, simplified workbook architecture, and detailed implementation appendices. | Target production-grade ISSM operational use.                                  |

# Table of Contents

Use Microsoft Word: References \> Table of Contents \> Automatic Table
to generate/update this section before publishing. The heading structure
is prepared for automatic TOC generation.

1\. System Overview

2\. Authoritative Data Model

3\. FindingKey and InstanceKey Rules

4\. Platform Classification

5\. Vulnerability Processing

6\. Compliance/STIG Processing

7\. SLA and Due Date Engine

8\. Status / Workflow / Disposition

9\. Active POAM Engine

10\. Baseline Repositories

11\. Closure and Reopen Engine

12\. Needs Review Engine

13\. Manual Data Preservation

14\. Run Ledger and Rollback

15\. Workbook Architecture

16\. Executive Summary and Assurance Dashboard

17\. Current Findings Explorer

18\. Validation Gates

19\. Error Handling

20\. Implementation Appendices

# 1. System Overview

The ACAS POA&M V21 solution is a cyber risk processing and tracking
system that produces an ISSM-ready operational workbook. The workbook is
the immediate production artifact, while the rulebook preserves a
technology-agnostic contract so the same logic can later run in Power
Query, VBA, M365, SQL, or AWS-backed workflows.

## 1.1 Immediate Production Priority

The immediate production priority is Python-first workbook generation
and standalone Excel operational use. Admin rights, macros, and Power
Query pre-baking may not be available in the current environment, but
their required implementation procedures remain documented in appendices
for later use.

| **Pathway**      | **Current Priority**           | **Purpose**                                                                                                          | **Operational Constraint**                                          |
|------------------|--------------------------------|----------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| Python First     | Primary                        | Authoritative engine for testing and workbook generation.                                                            | Requires Python and openpyxl on test system.                        |
| Standalone Excel | Immediate operational fallback | Workbook is used manually by ISSM/analyst without Python. Inputs may be pasted or loaded through Excel capabilities. | Power Query/macros may not be available on all production machines. |
| Power Query      | Secondary                      | Refreshable no-code ingest/parsing path that must match Python logic.                                                | Requires Excel Desktop and configured queries.                      |
| VBA Macros       | Optional                       | Automates refresh, persistence commits, formatting, and snapshots.                                                   | May be blocked by macro policy.                                     |
| M365 / Database  | Future                         | Multi-user, audit-friendly persistence backend.                                                                      | Requires tenant/cloud architecture approval.                        |

## 1.2 Engineering Objectives

- No silent file drops or silent row loss.

- No analyst-entered data loss on refresh or rerun.

- One authoritative FindingKey and InstanceKey contract across all
  pathways.

- All dates stored as true dates, not text.

- Scope-aware closure to avoid mass-closing unrelated platforms.

- PASSED compliance evidence preserved in baseline repository.

- Closed findings persist across runs.

- Run Ledger supports bad-run ignore, rollback, and rebuild history.

- Workbook layout optimized for ISSM/AO review, not developer debugging.

## 1.3 Supported Inputs

| **Input Type**                             | **Examples**                                                                       | **V21 Handling**                                                                              |
|--------------------------------------------|------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| ACAS/Nessus vulnerability CSV              | Plugin, Plugin ID, CVE, Severity, Host, IP, First Discovered                       | Normalized into vulnerability Finding History and active/baseline vulnerability repositories. |
| ACAS/Nessus compliance/SCAP CSV            | Plugin 21156/21157, Cross References, Plugin Output, Result, CAT, STIG-ID, Rule-ID | Parsed into compliance evidence, active Compliance POAM, and Compliance Baseline Repository.  |
| Database audit files                       | SQL STIG, Oracle STIG, plugin family Databases                                     | Classified as Database platform by family/STIG/plugin evidence, not hostname alone.           |
| Container/registry/app/cloud/network scans | Future scan types                                                                  | Classified by platform detection rules and preserved in Explorer/baseline structures.         |

# 2. Authoritative Data Model

V21 maintains distinct layers so operational POA&M work, historical
evidence, baseline reporting, and run governance do not overwrite or
confuse each other.

| **Layer**           | **Granularity**                                                                           | **Primary Key**                          | **Workbook Location**                                              | **Retention Rule**                                        |
|---------------------|-------------------------------------------------------------------------------------------|------------------------------------------|--------------------------------------------------------------------|-----------------------------------------------------------|
| Finding History     | One row per observed host/IP/finding instance per run.                                    | RunID + InstanceKey                      | Finding History                                                    | Never delete; bad runs marked Ignored through Run Ledger. |
| Active POAM         | One row per actionable FindingKey.                                                        | FindingKey                               | Vulnerability POAM / Compliance POAM                               | Contains only active/open operational items.              |
| Baseline Repository | One row per current and historical baseline observation, retaining host/resource context. | RepositoryKey / InstanceKey / FindingKey | Vulnerability Baseline Repository / Compliance Baseline Repository | Never delete except defined retention policy.             |
| Run Ledger          | One row per processing run.                                                               | RunID                                    | Run Ledger hidden or Assurance Dashboard section                   | Never delete; run status controls inclusion.              |

## 2.1 Relationship Model

Run Ledger (RunID)  
└── Finding History (RunID + InstanceKey)  
├── Current Findings Explorer (filtered/grouped view)  
├── Vulnerability POAM (active VUL FindingKeys)  
├── Compliance POAM (active COMP FindingKeys)  
├── Vulnerability Baseline Repository (all vuln evidence)  
└── Compliance Baseline Repository (FAILED/MANUAL/PASSED control
evidence)

## 2.2 FindingKey

Grouped logical finding identifier used for POAM rows.

## 2.2 InstanceKey

Host/IP/resource-specific identifier used for closure and recurrence.

## 2.2 RepositoryKey

Baseline repository identifier for stable long-term audit record.

## 2.2 RunID

Processing cycle identifier used for trend, rollback, and bad-run
governance.

# 3. FindingKey and InstanceKey Specification

FindingKey and InstanceKey are the central contracts. If Python, Power
Query, VBA, or future database pipelines produce different keys, manual
carry-forward, closure, history, and baseline reporting will fail.

| **Object**                              | **Formula**                         | **Example**                                                                            | **Editable?** |
|-----------------------------------------|-------------------------------------|----------------------------------------------------------------------------------------|---------------|
| Vulnerability FindingKey                | VUL\|Platform\|PluginID\|CVE        | VUL\|Windows\|26917\|CVE-2020-26917                                                    | No            |
| Vulnerability FindingKey when CVE blank | VUL\|Platform\|PluginID\|PluginName | VUL\|RHEL\|12345\|Unsupported Package Detected                                         | No            |
| Compliance FindingKey                   | COMP\|Platform\|STIGID\|RuleID\|CAT | COMP\|Database\|SQL6-D0-004500\|SV-213902_rule\|CAT II                                 | No            |
| InstanceKey                             | Platform\|Host\|IP\|FindingKey      | Database\|dbsrv-01\|10.40.1.10\|COMP\|Database\|SQL6-D0-004500\|SV-213902_rule\|CAT II | No            |

## 3.1 Collision Handling

A collision occurs when different source rows produce the same
FindingKey but represent materially different controls or
vulnerabilities. V21 shall not silently merge conflicting records.
Conflicting PluginName, STIGID, RuleID, CAT, platform, or source type
values under the same FindingKey shall be flagged in Assurance Dashboard
and, when severe, Workflow = Needs Review.

## 3.2 Host/IP Handling

InstanceKey includes both Host and IP. This prevents one host
remediation from closing another host. Host rename and IP change are not
automatically merged; they are tracked as new instances unless a future
asset identity/CMDB mapping is added.

## 3.3 Multi-CVE Handling

Where a scan row lists multiple CVEs, the engine may either create one
row per CVE or preserve the plugin-level CVE list. The selected strategy
must be consistent across Python and Power Query. For POA&M closure and
mitigation traceability, one FindingKey per CVE is preferred when CVE
parsing is reliable.

# 4. Platform Classification Engine

Platform classification shall inspect multiple fields. Database
classification must be first-class and must not be overridden by
Windows-looking hostnames such as WIN-SQL01 when STIG or plugin
indicators show Database.

| **Priority** | **Field / Evidence**        | **Reason**                                                                                 |
|--------------|-----------------------------|--------------------------------------------------------------------------------------------|
| 1            | Plugin Family               | Most reliable for ACAS families such as Databases, Windows, Red Hat Local Security Checks. |
| 2            | STIGID / RuleID             | SQL6, O19C, RHEL, WN22 patterns strongly indicate platform.                                |
| 3            | Plugin Name / Synopsis      | Contains Oracle, SQL Server, RHEL, Windows, Apache, Cisco, etc.                            |
| 4            | Description / Plugin Output | Useful fallback.                                                                           |
| 5            | Source filename             | ACAS_Database_Compliance, RHEL_Vulnerability, etc.                                         |
| 6            | Hostname / DNS              | Lowest priority because hostnames can include misleading strings.                          |

| **Platform** | **Positive Indicators**                                                                                                         | **Conflict Rule**                                                                         |
|--------------|---------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| Database     | Plugin Family = Databases; STIGID starts SQL, O19C, ORACLE; plugin name includes SQL, Oracle, DB2, MySQL, PostgreSQL, Database. | Database wins over Windows when both hostname and database indicators exist.              |
| Windows      | STIGID begins WN; plugin family Windows; plugin name includes Windows; host/domain indicators.                                  | Do not classify as Windows solely because host contains WIN if Database indicators exist. |
| RHEL         | RHEL, Red Hat, Linux, RHSA, yum/dnf packages, RHEL STIG.                                                                        | RHEL wins over Application when package/security advisory is OS-level.                    |
| Application  | Apache, Tomcat, application framework, middleware, web application.                                                             | Application wins over RHEL/Windows only when finding is application-layer.                |
| Container    | Docker, container image, Kubernetes workload, image digest.                                                                     | Container wins over Application if image metadata present.                                |
| Registry     | Container registry, image repository, registry scan.                                                                            | Registry is separate from Container when finding belongs to stored image repository.      |
| Cloud        | AWS, Azure, GCP, IAM, S3, EC2, cloud configuration.                                                                             | Cloud wins when resource is cloud service/configuration.                                  |
| Network      | Cisco, firewall, router, switch, appliance, network device.                                                                     | Network wins when asset is infrastructure device.                                         |

Python classification concept:  
  
priority_evidence = \[plugin_family, stig_id, rule_id, plugin_name,
synopsis, source_file, host\]  
if database_indicator(priority_evidence): return "Database"  
if rhel_indicator(priority_evidence): return "RHEL"  
if windows_indicator(priority_evidence): return "Windows"  
...  
return "Other"

# 5. Vulnerability Processing Engine

The vulnerability engine processes active/passive/agent ACAS/Nessus
vulnerability rows and creates instance evidence, active POA&M rows, and
baseline repository records.

| **Input Alias Group** | **Accepted Source Columns**                                 | **Normalized Field** |
|-----------------------|-------------------------------------------------------------|----------------------|
| Plugin Identifier     | Plugin, Plugin ID, Plugin_ID                                | PluginID             |
| Plugin Name           | Plugin Name, Name, Synopsis                                 | PluginName           |
| Severity              | Severity, Risk                                              | Severity             |
| CVE                   | CVE, CVEs                                                   | CVE                  |
| Host                  | Host, Host ID, Host_ID, DNS Name, NetBIOS Name              | Host                 |
| IP                    | IP Address, IP, IP_Address                                  | IP                   |
| First Seen            | First Discovered, First Observed, FirstObserved, First Seen | FirstObserved        |
| Last Seen             | Last Observed, LastObserved, Last Seen                      | LastObserved         |
| Output                | Plugin Output, Output                                       | PluginOutput         |
| Fix                   | Solution, Steps to Remediate, Fix Text, Fix                 | RemediationSteps     |

## 5.1 Vulnerability Inclusion Rules

- Rows with CVE or vulnerability plugin type are vulnerability
  candidates.

- Rows missing Host, IP, PluginID, Severity, or FirstObserved route to
  Needs Review.

- Rows with valid vulnerability evidence enter Finding History and
  Vulnerability Baseline Repository.

- Rows with Status = Open enter Vulnerability POAM.

## 5.2 Vulnerability Baseline Fields

- Platform

- Host

- IP

- PluginID

- PluginName

- CVE

- Severity

- First Seen

- Last Seen

- Scan Count

- Current Status

- Workflow

- Disposition

- Last RunID

- Closure Reason

## 5.3 Recurrence Tracking

- A finding that disappears and later reappears shall set Status = Open
  and Workflow = Reopened unless the analyst already manually reopened
  it.

- Baseline repository retains recurrence count and prior closure dates.

- Recurring findings must be visible in Assurance Dashboard.

# 6. Compliance / SCAP / STIG Processing Engine

Compliance processing supports STIG baseline analysis and POA&M
generation. Unlike vulnerability closure, compliance evidence is a
long-term environment baseline. PASSED, FAILED, and MANUAL controls are
all preserved in the Compliance Baseline Repository.

## 6.1 Cross Reference Parsing

Compliance CAT and identifiers are parsed from Cross References and
Plugin Output. CAT parsing order is mandatory: CAT III, CAT II, CAT I.
This avoids misclassifying CAT III as CAT I because CAT I is a substring
of CAT II and CAT III.

| **Element** | **Accepted Patterns**                                                                  | **Output**                         |
|-------------|----------------------------------------------------------------------------------------|------------------------------------|
| CAT         | CAT \#I, CAT \#II, CAT \#III, CAT\|I, CAT\|II, CAT\|III, CAT I, CAT II, CAT III, CAT:I | CAT I / CAT II / CAT III / Unknown |
| CCI         | CCI \#CCI-000366, CCI: CCI-000366, CCI\|CCI-000366                                     | CCI-000366                         |
| STIGID      | STIG-ID \#WN22-SO-000005, STIG-ID: SQL6-D0-004500                                      | WN22-SO-000005                     |
| RuleID      | Rule-ID \#SV-254300_rule                                                               | SV-254300_rule                     |
| VulnID      | Vuln-ID \#V-254300                                                                     | V-254300                           |

CAT parsing order:  
for token in \["CAT III", "CAT \#III", "CAT\|III", "CAT:III"\]: check
first  
then CAT II  
then CAT I  
else Unknown  
  
Power Query must follow the same order using Text.Contains checks.

## 6.2 Compliance Result Logic

| **Signal**                             | **Internal Result** | **Active Compliance POAM?** | **Baseline Repository?**         |
|----------------------------------------|---------------------|-----------------------------|----------------------------------|
| Plugin Output contains Result: FAILED  | FAILED              | Yes                         | Yes                              |
| Severity = High compliance row         | FAILED              | Yes                         | Yes                              |
| Plugin Output contains Result: WARNING | MANUAL              | Yes                         | Yes                              |
| Severity = Medium compliance row       | MANUAL              | Yes                         | Yes                              |
| Plugin Output contains Result: PASSED  | PASSED              | No                          | Yes                              |
| Severity = Low compliance row          | PASSED / Evidence   | No                          | Yes                              |
| Unknown result                         | UNKNOWN             | Needs Review                | Needs Review only until resolved |

Medium compliance rows usually represent manual checks or warnings. They
are POA&M eligible and must carry analyst notes forward by FindingKey.
They must not be discarded or treated as PASSED.

## 6.3 Compliance Baseline Repository

The Compliance Baseline Repository is not a POA&M tab. It is the
authoritative environment baseline. It contains every compliance control
observation, including PASSED controls, manual controls, accepted risks,
false positives, and not applicable records.

| **Column Group** | **Columns**                                                                                                |
|------------------|------------------------------------------------------------------------------------------------------------|
| Audit Context    | RunID, Audit File, Audit Date, Scan Scope, Platform, SourceType                                            |
| Asset Context    | Host, IP, DNS, Repository/Asset ID when available                                                          |
| Control Identity | STIGID, RuleID, VulnID, CCI, CAT, FindingKey, InstanceKey                                                  |
| Result State     | Result, Status, Workflow, Disposition, SLAStatus                                                           |
| Evidence         | Description, Plugin Output, RemediationSteps, FirstObserved, LastObserved, Audit Count                     |
| Manual Fields    | Assigned To, Milestones, Admin Comments/Evidence, Target Completion, Actual Completion Date, Last Modified |

# 7. SLA, Due Date, and Date Typing Engine

| **Vulnerability Severity** | **SLA Days** |
|----------------------------|--------------|
| Critical                   | 21           |
| High                       | 21           |
| Medium                     | 45           |
| Low                        | 180          |
| Info                       | 180          |

| **Compliance CAT** | **SLA Days**               |
|--------------------|----------------------------|
| CAT I              | 30                         |
| CAT II             | 90                         |
| CAT III            | 180                        |
| Unknown            | No Due Date / Needs Review |

DueDate is calculated at the grouped FindingKey level using the earliest
FirstObserved among all active instances associated with that
FindingKey.

DueDate = MIN(FirstObserved for all active InstanceKeys under
FindingKey) + SLA_Days  
  
Do not use LastObserved.  
Do not use scan date.  
Do not use workbook creation date.  
Do not use latest host FirstObserved.

| **Field**              | **Type Requirement**     | **Format**                     | **Notes**                                         |
|------------------------|--------------------------|--------------------------------|---------------------------------------------------|
| Due Date               | Real Excel Date          | yyyy-mm-dd                     | No text dates.                                    |
| Target Completion      | Real Excel Date          | yyyy-mm-dd                     | Analyst-controlled.                               |
| Actual Completion Date | Real Excel Date          | yyyy-mm-dd                     | Required for closed/remediated.                   |
| Last Modified          | Real Excel Date/DateTime | yyyy-mm-dd or yyyy-mm-dd hh:mm | Updated on analyst change or system transition.   |
| FirstObserved          | Real Excel Date          | yyyy-mm-dd                     | Source-derived.                                   |
| LastObserved           | Real Excel Date          | yyyy-mm-dd                     | Source-derived or current run scan date fallback. |

Excel structured formula concept:  
=IF(OR(\[@\[Earliest
FirstObserved\]\]="",\[@SLADays\]=""),"",\[@\[Earliest
FirstObserved\]\]+\[@SLADays\])  
  
SLAStatus formula concept:  
=IF(\[@\[Due Date\]\]="","No Due Date",IF(\[@\[Due
Date\]\]\<TODAY(),"OVERDUE",IF(\[@\[Due Date\]\]-TODAY()\<=5,"Due
Soon",IF(\[@\[Due Date\]\]-TODAY()\<=15,"Near Due","On Track"))))

# 8. Status, Workflow, and Disposition Model

V21 splits the older single Status field into Status, Workflow, and
Disposition. This resolves ambiguity between active work, remediation,
exceptions, accepted risk, false positives, and baseline compliance
state.

| **Field**   | **Allowed Values**                                                            | **Purpose**                               |
|-------------|-------------------------------------------------------------------------------|-------------------------------------------|
| Status      | Open, Closed                                                                  | Top-level active/closed state.            |
| Workflow    | In Progress, Pending Validation, Reopened, Needs Review, Technical Dependency | Operational work state for open findings. |
| Disposition | Remediated, Accepted Risk, False Positive, Not Applicable, Superseded         | Closure or exception reason.              |
| Result      | FAILED, MANUAL, PASSED, OPEN, UNKNOWN                                         | Source assessment result.                 |

## 8.1 State Transition Matrix

| **From**                  | **To**                    | **Allowed?** | **Required Action**                            |
|---------------------------|---------------------------|--------------|------------------------------------------------|
| Open / blank Workflow     | Open / In Progress        | Yes          | Analyst begins remediation.                    |
| Open / In Progress        | Open / Pending Validation | Yes          | Evidence or remediation believed complete.     |
| Open / Pending Validation | Closed / Remediated       | Yes          | Validated not observed or manually confirmed.  |
| Closed / Remediated       | Open / Reopened           | Yes          | Finding reappears or analyst manually reopens. |
| Open / Needs Review       | Open / In Progress        | Yes          | Analyst resolves data issue.                   |
| Open                      | Closed / Accepted Risk    | Yes          | Risk acceptance evidence required.             |
| Open                      | Closed / False Positive   | Yes          | False positive evidence required.              |
| Open                      | Closed / Not Applicable   | Yes          | N/A justification required.                    |
| Closed                    | Open / Pending Validation | No           | Closed findings must reopen first.             |

# 9. Active POAM Engine

Active POAM tabs are the primary analyst work surfaces. Analysts edit
POAM rows directly. Hidden persistence stores may be generated by the
tool, but the analyst-facing edit surface is the POAM itself.

| **POAM**           | **Include**                                                                                                                                   | **Exclude / Route Elsewhere**                                                                                                                               |
|--------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Vulnerability POAM | Status = Open; valid vulnerability FindingKey; Workflow may be In Progress, Pending Validation, Reopened, Needs Review, Technical Dependency. | Closed vulnerabilities move to Vulnerability Baseline Repository and Closed Findings view.                                                                  |
| Compliance POAM    | Status = Open; Result = FAILED or MANUAL; valid compliance FindingKey.                                                                        | PASSED controls go to Compliance Baseline Repository. Closed/Accepted Risk/False Positive/Not Applicable controls remain in Compliance Baseline Repository. |

## 9.1 Active POAM Default Sort

Sort order:  
1. Status = Open first  
2. Workflow = Needs Review / Reopened / Pending Validation / In Progress
/ Technical Dependency  
3. Severity or CAT priority  
4. SLAStatus priority: OVERDUE, Due Soon, Near Due, On Track, No Due
Date  
5. Due Date ascending  
6. Platform  
7. FindingKey

# 10. Baseline Repository Architecture

V21 creates separate repositories for vulnerability and compliance
baselines. This prevents the active POAM from becoming a historical
landfill while preserving all audit evidence needed for AO/SCA/ISSM
review.

| **Repository**                    | **Contains**                                                                                                                        | **Primary Use**                                                                |
|-----------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| Vulnerability Baseline Repository | All vulnerabilities ever observed, including remediated, recurring, accepted risk, false positive, and not applicable records.      | Historical vulnerability posture, remediation trend, recurrence, host history. |
| Compliance Baseline Repository    | All compliance controls ever observed, including FAILED, MANUAL, PASSED, Accepted Risk, Not Applicable, False Positive, Remediated. | Environment baseline, STIG audit record, control posture over time.            |

PASSED compliance controls are not discarded and are not optional
evidence. They automatically populate the Compliance Baseline Repository
and use the same row formatting scheme as other baseline rows.

# 11. Closure and Reopen Engine

### Scope-Aware Closure Rule

V21 shall never close findings merely because they are absent from a run
that did not include their platform, source type, audit file family, or
scan scope. Closure is allowed only when the current run explicitly
covers the same scope as the prior finding evidence.

| **Scenario**                                                                       | **Closure Allowed?** | **Reason**                                  |
|------------------------------------------------------------------------------------|----------------------|---------------------------------------------|
| Current run includes Database only; prior Windows finding absent                   | No                   | Windows was not in current closure scope.   |
| Current run includes RHEL vulnerability scan; prior RHEL vulnerability absent      | Yes                  | Same platform and source type were scanned. |
| Current run includes Database compliance only; prior Database vulnerability absent | No                   | Same platform but not same source type.     |
| Current run includes full environment; prior finding absent                        | Yes                  | Full scope confirms absence.                |

## 11.1 Instance-Level Closure

When an InstanceKey disappears from a valid current scan scope, that
instance is a remediation candidate. This does not automatically close
the entire FindingKey if other host/IP instances remain active.

Prior active instances for FindingKey:  
WIN01\|10.0.0.1\|VUL\|Windows\|26917\|CVE-2020-26917  
WIN02\|10.0.0.2\|VUL\|Windows\|26917\|CVE-2020-26917  
  
Current scan contains WIN02 only.  
Result: WIN01 instance marked Remediated; FindingKey remains active
because WIN02 remains active.

## 11.2 Finding-Level Closure

A FindingKey closes only when all active instances for that FindingKey
are absent from a valid current scan scope. Closed findings must persist
across all future runs until explicitly purged by retention policy.

## 11.3 Reopen Precedence

Manual reopen overrides automatic closure. If an analyst sets Status =
Open and Workflow = Reopened, the row remains in the active POAM even if
not observed in the current scan. A future run may update evidence, but
it shall not drop the reopened row.

# 12. Needs Review Engine

Needs Review is a workflow state, not a separate operational tab. Needs
Review rows remain visible in the appropriate POAM or Explorer view and
are highlighted orange across the row except cells with dedicated
risk/status formatting.

| **Condition**                       | **Routing**             | **Required Evidence / Fix**                                           |
|-------------------------------------|-------------------------|-----------------------------------------------------------------------|
| Missing Host                        | Workflow = Needs Review | Correct source file or provide host mapping.                          |
| Missing IP                          | Workflow = Needs Review | Correct source file or provide IP mapping.                            |
| Missing PluginID                    | Workflow = Needs Review | Verify scanner export columns.                                        |
| Missing FirstObserved / bad date    | Workflow = Needs Review | Fix date source or apply approved fallback.                           |
| Compliance missing CAT              | Workflow = Needs Review | Do not default to CAT II. Parse or manually assign CAT with evidence. |
| Compliance missing STIGID or RuleID | Workflow = Needs Review | Correct Cross References or map control ID manually.                  |
| Unknown SourceType                  | Workflow = Needs Review | Classify as Vulnerability or Compliance.                              |

Routing must be exclusive: a quarantined/Needs Review source row shall
not also be counted in Finding History or baseline repositories until
resolved. Operational Needs Review rows may be represented in the POAM
as generated review work items, but raw malformed source records are not
counted as valid evidence.

# 13. Manual Data Preservation and Analyst Edit Surface

V21 defines the POAM tabs as the analyst edit surface. Manual Input
Tables may exist as hidden persistence tables for Power Query/VBA
compatibility, but users shall not be instructed to edit them directly
in normal operations.

| **Field**                  | **Editable?**  | **Preserved Across Runs?** | **Date Type?** |
|----------------------------|----------------|----------------------------|----------------|
| Assigned To                | Yes            | Yes                        | No             |
| Status                     | Yes            | Yes                        | No             |
| Workflow                   | Yes            | Yes                        | No             |
| Disposition                | Yes            | Yes                        | No             |
| Milestones and Updates     | Yes            | Yes                        | No             |
| New Milestone/Update       | Yes            | Committed then cleared     | No             |
| Admin Comments/Evidence    | Yes            | Yes                        | No             |
| New Admin Comment/Evidence | Yes            | Committed then cleared     | No             |
| Target Completion          | Yes            | Yes                        | Yes            |
| Actual Completion Date     | Yes            | Yes                        | Yes            |
| Last Modified              | System/Analyst | Yes                        | Yes            |

Comment stacking rule:  
If New Admin Comment/Evidence is not blank:  
Admin Comments/Evidence = "\[YYYY-MM-DD USER\]" + NewComment + blank
line + ExistingComments  
New Admin Comment/Evidence = blank  
Last Modified = current date/time  
  
Newest comments appear on top.

# 14. Run Ledger, Bad-Run Recovery, and Rollback Governance

V21 restores the earlier toolkit concept of bad-run recovery using a
formal Run Ledger. Runs are not physically deleted; they are assigned
statuses and excluded or restored through rebuild logic.

| **Run Ledger Column** | **Definition**                                                                                |
|-----------------------|-----------------------------------------------------------------------------------------------|
| RunID                 | Unique run identifier supplied by user or generated by system.                                |
| RunDate               | Execution date/time.                                                                          |
| CurrentRunScanDate    | Derived from max LastObserved, filename date, file modified time, or execution date fallback. |
| InputFiles            | List of files processed.                                                                      |
| FileHashes            | Hash of each input file for duplicate and tamper detection.                                   |
| ScanScope             | Platform/source type/audit families included.                                                 |
| RowsImported          | Raw row count.                                                                                |
| RowsGrouped           | FindingKey count.                                                                             |
| RowsPassed            | PASSED compliance controls.                                                                   |
| RowsNeedsReview       | Rows routed to review.                                                                        |
| RowsClosed            | Findings or instances closed this run.                                                        |
| Status                | Active, Ignored, Failed, Superseded, Rollback Point.                                          |

| **Operation**   | **Behavior**                                                                 |
|-----------------|------------------------------------------------------------------------------|
| Dry Run         | Parse, validate, and produce a report without replacing final workbook.      |
| No Closure      | Ingest new data without automatic closure. Useful for partial scans.         |
| Ignore Run      | Mark bad run ignored and rebuild current state without it.                   |
| Restore Run     | Re-enable ignored run and rebuild state.                                     |
| Rollback To Run | Build workbook as of a selected RunID.                                       |
| Rebuild History | Recompute current state from all non-ignored runs and preserved manual data. |

# 15. Workbook Architecture

The V21 workbook reduces operational clutter while preserving assurance
data. Developer-centric tabs are consolidated or hidden. The workbook is
optimized for ISSM, AO, and SCA review.

| **Tab**                                              | **Visible?**                | **Purpose**                                                                         |
|------------------------------------------------------|-----------------------------|-------------------------------------------------------------------------------------|
| Executive Summary                                    | Yes                         | Leadership-facing KPIs and charts.                                                  |
| Assurance Dashboard                                  | Yes                         | Validation, ingest, trend, run ledger summary, color legend, and health checks.     |
| Vulnerability POAM                                   | Yes                         | Active vulnerability work items.                                                    |
| Compliance POAM                                      | Yes                         | Active FAILED/MANUAL compliance work items.                                         |
| Current Findings Explorer                            | Yes                         | Filterable/sortable view replacing platform-specific tabs.                          |
| Vulnerability Baseline Repository                    | Yes                         | All vulnerability history and dispositions.                                         |
| Compliance Baseline Repository                       | Yes                         | All compliance controls including PASSED.                                           |
| Closed Findings                                      | Yes                         | Operational view of closed/remediated/exception findings.                           |
| Finding History                                      | Yes/Optional                | Detailed evidence layer; may be hidden for executive distribution but should exist. |
| ReadMe                                               | Yes                         | Usage guidance and rule summary.                                                    |
| Run Ledger                                           | Hidden or Assurance Section | Run governance data.                                                                |
| Chart Sources / Validation Store / Persistence Store | Hidden                      | Support data for charts and automation.                                             |

# 16. Executive Summary and Assurance Dashboard

Executive Summary is for busy senior review. Assurance Dashboard is for
ISSM/developer confidence. The Executive Summary shall not depend on
hidden hardcoded values; it must source live workbook tables or computed
support ranges.

| **Chart**                   | **Required Source**                        | **Validation**                                       |
|-----------------------------|--------------------------------------------|------------------------------------------------------|
| Severity Distribution       | Current active findings by Severity        | No empty series; title present.                      |
| Compliance CAT Distribution | Active compliance by CAT                   | PASSED shown in baseline chart only, not POAM chart. |
| SLA Status                  | Active POAM due posture                    | Correct categories and counts.                       |
| Findings by Platform        | Current Explorer grouped by Platform       | Includes Database if present.                        |
| Overdue by Platform         | Platform + OverdueCount only               | One series only.                                     |
| Aging Buckets               | Age from earliest FirstObserved            | Valid date cells only.                               |
| Top Findings by Host Count  | Grouped FindingKeys by distinct host count | No text fields as series.                            |
| Trend                       | Run Ledger / trend snapshot                | Only FindingRows and OVERDUE by RunID.               |

# 17. Current Findings Explorer

The Explorer replaces individual platform tabs. It shall default sort to
show the same views previously provided by Vulnerability -
Windows/RHEL/Database/etc. via filters and sort order rather than dozens
of tabs.

| **Default Column**  | **Purpose**                       |
|---------------------|-----------------------------------|
| SourceType          | Vulnerability or Compliance       |
| Platform            | Filter Windows/RHEL/Database/etc. |
| Status              | Open/Closed                       |
| Workflow            | In Progress/Needs Review/etc.     |
| Disposition         | Remediated/Accepted Risk/etc.     |
| Severity            | Vulnerability risk                |
| CAT                 | Compliance category               |
| SLAStatus           | Due posture                       |
| Due Date            | Sort ascending                    |
| FindingKey          | Trace to POAM/baseline            |
| Hosts/IPs           | Operational impact                |
| Distinct Host Count | Priority indicator                |

# 18. Visual Standards, Colors, Dropdowns, Conditional Formatting

| **Category** | **Value**            | **Cell Fill** | **Font** |
|--------------|----------------------|---------------|----------|
| Severity     | Critical             | 800000        | FFFFFF   |
| Severity     | High                 | FF0000        | FFFFFF   |
| Severity     | Medium               | FFC000        | 000000   |
| Severity     | Low                  | 00B050        | FFFFFF   |
| Severity     | Info                 | 808080        | FFFFFF   |
| CAT          | CAT I                | FF0000        | FFFFFF   |
| CAT          | CAT II               | FFC000        | 000000   |
| CAT          | CAT III              | 00B050        | FFFFFF   |
| CAT          | Unknown              | 808080        | FFFFFF   |
| SLAStatus    | OVERDUE              | FF0000        | FFFFFF   |
| SLAStatus    | Due Soon             | 800000        | FFFFFF   |
| SLAStatus    | Near Due             | FFC000        | 000000   |
| SLAStatus    | On Track             | 00B050        | FFFFFF   |
| SLAStatus    | No Due Date          | 808080        | FFFFFF   |
| Status       | Open                 | FF0000        | FFFFFF   |
| Status       | Closed               | 808080        | FFFFFF   |
| Workflow     | In Progress          | 5B9BD5        | FFFFFF   |
| Workflow     | Pending Validation   | FFC000        | 000000   |
| Workflow     | Technical Dependency | 4472C4        | FFFFFF   |
| Workflow     | Reopened             | C00000        | FFFFFF   |
| Workflow     | Needs Review         | ED7D31        | FFFFFF   |
| Disposition  | Accepted Risk        | 7030A0        | FFFFFF   |
| Disposition  | False Positive       | A64D79        | FFFFFF   |
| Disposition  | Not Applicable       | BFBFBF        | 000000   |
| Disposition  | Remediated           | 808080        | FFFFFF   |

Apply actual cell fill for generated values and conditional formatting
for future manual edits. The entire row shall be orange when Workflow =
Needs Review, except cells with dedicated
Severity/CAT/SLA/Status/Workflow/Disposition coloring.

Example conditional formulas, adjusted per table column:  
=\[@Severity\]="Critical"  
=\[@CAT\]="CAT I"  
=\[@SLAStatus\]="OVERDUE"  
=\[@Status\]="Open"  
=\[@Workflow\]="Needs Review"  
=\[@Disposition\]="Accepted Risk"

# 19. Validation Gates

| **Check / Condition**     | **Requirement / Behavior**                 | **Rationale**                                                 |
|---------------------------|--------------------------------------------|---------------------------------------------------------------|
| FormulaErrorCount         | 0                                          | Scan workbook for \#REF!, \#DIV/0!, \#VALUE!, \#NAME?, \#N/A. |
| DuplicateFindingKeyCount  | 0 in active POAMs                          | Duplicate active FindingKeys indicate grouping defect.        |
| DuplicateInstanceKeyCount | 0 per RunID                                | Duplicate instances may indicate duplicate file ingestion.    |
| TextDateCount             | 0 for date fields                          | Date columns must be true dates.                              |
| MissingDueDateCount       | 0 except approved Unknown CAT/Needs Review | Unknown CAT shall be Needs Review.                            |
| UntitledChartCount        | 0                                          | Every executive chart titled.                                 |
| DropdownMissingCount      | 0 required columns                         | Status/Workflow/Disposition/Severity/CAT/SLAStatus.           |
| TabColorMissingCount      | 0 visible required tabs                    | Operational tabs colored by function.                         |
| ClosureScopeViolations    | 0                                          | No closures outside current scan scope.                       |

# 20. Error Handling and Overwrite Protection

| **Check / Condition** | **Requirement / Behavior**                                                   | **Rationale** |
|-----------------------|------------------------------------------------------------------------------|---------------|
| Missing input folder  | Abort with human-readable error; do not create empty workbook.               |               |
| Empty input folder    | Abort unless Dry Run requested.                                              |               |
| Bad CSV               | Route file/rows to Assurance error report; do not crash without explanation. |               |
| Duplicate files       | Detect by hash; mark duplicate in Run Ledger/Assurance Dashboard.            |               |
| Locked workbook       | Abort; preserve staging file; tell user to close Excel.                      |               |
| Missing openpyxl      | PowerShell wrapper halts and instructs install.                              |               |
| Schema drift          | Alias fallback; if required fields cannot map, route to Needs Review.        |               |
| Final overwrite       | Always save staging first, verify, then replace final file.                  |               |

Safe write sequence:  
1. Build workbook in memory.  
2. Save to OutDir\\staging\\RunID\>.staging.xlsx.  
3. Reopen staging workbook to verify structural validity.  
4. Run validation gates.  
5. If validation passes, replace final output.  
6. If validation fails, preserve staging and abort with findings.

# 21. Method-Agnostic Parity Requirements

All pathways must produce the same business outputs. Python is the
immediate authoritative engine, but standalone Excel, Power Query, VBA,
and future backend implementations must match.

| **Capability**        | **Python First**      | **Standalone Excel** | **Power Query**                       | **VBA**                | **M365/DB Future**  |
|-----------------------|-----------------------|----------------------|---------------------------------------|------------------------|---------------------|
| Grouped POAM          | Full                  | Manual/use workbook  | Full                                  | Full                   | Full                |
| FindingKey parity     | Authoritative         | Must match           | Must match                            | Must not modify        | Must match          |
| Baseline repositories | Full                  | Workbook tables      | Derived/read-only                     | Can append/commit      | Native tables/lists |
| Manual persistence    | Reads/writes workbook | Analyst edits POAM   | Join hidden persistence tables        | Commit macros          | Native persistence  |
| Closure engine        | Full scope-aware      | Manual review        | Derived from archive + scope metadata | Can assist             | Full workflow       |
| Run rollback          | Run Ledger            | Manual file recovery | Archive-based                         | Macro support possible | Native status flags |

# Appendix A – Python-First Implementation Procedure

1.  Place Process-Scans_v21.py and Run-ProcessScans_v21.ps1 in
    C:\ACAS\Tool.

2.  Place current scan CSVs in C:\ACAS\Run01.

3.  Run with -InputDir, -OutDir, -RunID, and -OutputName.

4.  Use -HistoryBook for second and later runs to preserve manual data
    and prior state.

5.  Use -DryRun to validate before writing final workbook.

6.  Use -NoClosure for partial or uncertain scope runs.

7.  Use -ClosureScope Platform or FileSet when performing scope-limited
    scans.

8.  Use -IgnoreRun and -RebuildHistory to remove a bad run from current
    state.

powershell.exe -ExecutionPolicy Bypass -File
C:\ACAS\Tool\Run-ProcessScans_v21.ps1 \`  
-InputDir "C:\ACAS\Run01" \`  
-OutDir "C:\ACAS\Reports" \`  
-HistoryBook "C:\ACAS\Reports\ACAS_POAM_Master.xlsx" \`  
-RunID "RUN-001" \`  
-OutputName "ACAS_POAM_Master.xlsx" \`  
-Yes

# Appendix B – Standalone Excel Procedure

9.  Open the V21 workbook in Excel Desktop or compatible viewer.

10. Use the POAM tabs as the analyst edit surface.

11. Filter Workflow = Needs Review for review queue.

12. Use Current Findings Explorer to replace platform-specific tabs.

13. Do not edit hidden persistence tables unless specifically
    instructed.

14. Use Assurance Dashboard to validate counts, dates, charts, run
    status, and closure status.

# Appendix C – Power Query Implementation Procedure

15. Create tblConfiguration with ScanFolder and HistoryWorkbook.

16. Use Table.Combine across all promoted CSV tables to prevent
    first-file schema loss.

17. Implement helper functions for field aliasing, CAT parsing, platform
    classification, date conversion, and SLA calculation.

18. Load active POAM queries to operational tabs and baseline queries to
    repository tabs.

19. Power Query must not include PASSED controls in Compliance POAM but
    must include them in Compliance Baseline Repository.

20. Use scan archive folders for no-code history accumulation if
    write-back is unavailable.

Power Query key parity:  
VUL = "VUL\|" & \[Platform\] & "\|" & \[PluginID\] & "\|" & (if \[CVE\]
\<\> "" then \[CVE\] else \[PluginName\])  
COMP = "COMP\|" & \[Platform\] & "\|" & \[STIGID\] & "\|" & \[RuleID\] &
"\|" & \[CAT\]  
  
Use Table.Combine(ListOfTables), not Table.ColumnNames(FirstFile).

# Appendix D – Pre-Baked Power Query Seed Procedure

21. Build a one-time Excel seed containing tblConfiguration and one
    connection-only blank query per required query name.

22. Save as Seed.xlsx using Excel Desktop.

23. Run the bake utility to replace Formulas/Section1.m inside the
    DataMashup part.

24. Open baked workbook and run Data \> Refresh All.

25. If repair prompt appears, use manual Power Query install path.

python bake_powerquery_into_seed.py --seed Seed.xlsx --m
ACAS_POAM_PowerQuery_v21.m --out ACAS_POAM_V21_PreBaked.xlsx  
python bake_powerquery_into_seed.py --selftest

# Appendix E – VBA Macro Procedure

26. Use only where macros are allowed and signed per local policy.

27. Macros may refresh queries, append trend snapshots, commit new
    comments/milestones, reapply formatting, and write persistence
    stores.

28. Macro-free workbook must remain available for restricted domains.

29. VBA shall not change FindingKey/InstanceKey logic; it may only
    assist persistence/formatting/refresh.

# Appendix F – M365 / Database / AWS Future Implementation

30. Future database implementation means moving the system of record out
    of Excel into SharePoint Lists, Dataverse, SQL Server, PostgreSQL,
    AWS RDS/Aurora, or equivalent.

31. Excel remains a reporting/export artifact, not the only data store.

32. The same FindingKey, InstanceKey, SLA, closure, baseline, and run
    ledger rules apply.

33. M365 likely path: SharePoint/Dataverse persistence + Power Automate
    ingest + Power BI dashboard + Excel export.

34. AWS likely path: S3 scan archive + Lambda/ECS parser +
    RDS/Aurora/Athena + QuickSight/Excel output.

# Appendix G – Production Acceptance Test Plan

35. Test 1: clean first run builds workbook and all required tabs.

36. Test 2: second run preserves manual edits and stacks comments
    newest-on-top.

37. Test 3: removed finding closes only within same scope and persists
    into third run.

38. Test 4: Database-only run does not close Windows/RHEL findings.

39. Test 5: PASSED compliance controls populate Compliance Baseline
    Repository.

40. Test 6: Medium compliance rows enter active Compliance POAM as
    MANUAL.

41. Test 7: missing CAT routes to Workflow = Needs Review and orange
    row.

42. Test 8: bad run can be ignored and history rebuilt.

43. Test 9: all dates are real dates, no text dates.

44. Test 10: charts titled and correctly sourced.

# Appendix H – Core Data Dictionary

| **Field**                  | **Type**      | **Owner**      | **Required**        | **Definition**                                                                    |
|----------------------------|---------------|----------------|---------------------|-----------------------------------------------------------------------------------|
| RunID                      | Text          | System/User    | Yes                 | Processing cycle identifier.                                                      |
| RunDate                    | DateTime      | System         | Yes                 | Execution date/time.                                                              |
| ScanScope                  | Text          | System         | Yes                 | Platform/source family scope for closure logic.                                   |
| SourceFile                 | Text          | System         | Yes                 | Input file name.                                                                  |
| FileHash                   | Text          | System         | Yes                 | Hash for duplicate/bad-run control.                                               |
| SourceRowNumber            | Number        | System         | Yes                 | Original CSV row number.                                                          |
| SourceType                 | Text          | System         | Yes                 | Vulnerability, Compliance, Needs Review.                                          |
| Platform                   | Text          | System         | Yes                 | Windows, RHEL, Database, Container, Registry, Application, Cloud, Network, Other. |
| Host                       | Text          | Source         | Conditional         | Hostname/resource name.                                                           |
| IP                         | Text          | Source         | Conditional         | IP address.                                                                       |
| FindingKey                 | Text          | System         | Yes                 | Grouped finding identifier.                                                       |
| InstanceKey                | Text          | System         | Yes                 | Host/IP/resource instance identifier.                                             |
| PluginID                   | Text          | Source         | Vulnerability       | ACAS/Nessus plugin ID.                                                            |
| PluginName                 | Text          | Source         | Vulnerability       | Plugin title/synopsis.                                                            |
| CVE                        | Text          | Source         | Vulnerability       | CVE identifier or list.                                                           |
| STIGID                     | Text          | Source/Parsed  | Compliance          | STIG control identifier.                                                          |
| RuleID                     | Text          | Source/Parsed  | Compliance          | STIG rule ID.                                                                     |
| CCI                        | Text          | Source/Parsed  | Compliance          | CCI mapping.                                                                      |
| CAT                        | Text          | Source/Parsed  | Compliance          | CAT I/II/III/Unknown.                                                             |
| Result                     | Text          | System         | Compliance          | FAILED, MANUAL, PASSED, UNKNOWN.                                                  |
| Severity                   | Text          | System/Source  | Vulnerability       | Critical, High, Medium, Low, Info.                                                |
| FirstObserved              | Date          | Source         | Yes                 | Earliest observed date. True date.                                                |
| LastObserved               | Date          | Source/System  | Yes                 | Latest observed date. True date.                                                  |
| SLADays                    | Number        | System         | Yes                 | SLA days based on Severity or CAT.                                                |
| Due Date                   | Date          | System         | Active POAM         | True Excel date.                                                                  |
| SLAStatus                  | Text          | System/Formula | Active POAM         | OVERDUE, Due Soon, Near Due, On Track, No Due Date.                               |
| Status                     | Text          | Analyst/System | Active/Baseline     | Open or Closed.                                                                   |
| Workflow                   | Text          | Analyst/System | Open Findings       | In Progress, Pending Validation, Reopened, Needs Review, Technical Dependency.    |
| Disposition                | Text          | Analyst/System | Closed Findings     | Remediated, Accepted Risk, False Positive, Not Applicable, Superseded.            |
| Assigned To                | Text          | Analyst        | Optional            | Responsible owner.                                                                |
| Target Completion          | Date          | Analyst        | Optional            | True date.                                                                        |
| Actual Completion Date     | Date          | Analyst/System | Closed              | True date.                                                                        |
| Last Modified              | Date/DateTime | System         | Yes                 | Updated when manual/system fields change.                                         |
| Milestones and Updates     | Long Text     | Analyst        | Optional            | Stacked history.                                                                  |
| New Milestone/Update       | Text          | Analyst        | Optional            | Staging field committed on next run/macro.                                        |
| Admin Comments/Evidence    | Long Text     | Analyst        | Optional            | Stacked evidence/comments.                                                        |
| New Admin Comment/Evidence | Text          | Analyst        | Optional            | Staging field committed on next run/macro.                                        |
| Closure Reason             | Text          | System/Analyst | Closed              | Reason for closure/remediation/exception.                                         |
| Audit File                 | Text          | System         | Compliance Baseline | Original compliance file.                                                         |
| Audit Date                 | Date          | System         | Compliance Baseline | CurrentRunScanDate or parsed audit date.                                          |
| Scan Count                 | Number        | System         | Baseline            | Times observed.                                                                   |
| Recurrence Count           | Number        | System         | Baseline            | Times reopened/recurred.                                                          |

# Appendix I – Production Readiness Scorecard

| **Acceptance Item**                         | **Result** | **Evidence**                                            |
|---------------------------------------------|------------|---------------------------------------------------------|
| Workbook builds without errors              | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Workbook opens without repair prompt        | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Required tabs present                       | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Hidden support tabs present or consolidated | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| All date fields real dates                  | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| FindingKey uniqueness                       | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| InstanceKey uniqueness                      | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Scope-aware closure                         | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Closed findings persistence                 | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Needs Review exclusive routing              | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Manual carry-forward                        | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Comment stacking                            | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| PASSED compliance baseline                  | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Medium compliance MANUAL handling           | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Database platform classification            | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Run Ledger present                          | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Bad-run ignore/rollback                     | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Executive charts titled                     | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Overdue by Platform one series              | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Trend chart two series                      | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Dropdowns present                           | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Conditional formatting present              | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Direct cell fills present                   | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Formula errors zero                         | Pass/Fail  | Evidence required in Assurance Dashboard or test report |
| Text dates zero                             | Pass/Fail  | Evidence required in Assurance Dashboard or test report |

# Appendix J – Detailed Python V21 Module Specification

This appendix defines the required Python-first module behavior. The
production script may be organized differently, but it must preserve the
same control flow, data conservation rules, and error handling.

| **Function / Module** | **Required Behavior**                                                                                                                          | **Failure Handling**                                           |
|-----------------------|------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| preflight()           | Validate InputDir, OutDir, HistoryBook lock status, output lock status, Python/openpyxl availability, and command-line options.                | Abort before processing.                                       |
| read_inputs()         | Read CSVs, preserve SourceFile and SourceRowNumber, compute FileHash, detect duplicate files.                                                  | Unreadable files report to Run Ledger and Assurance Dashboard. |
| normalize()           | Map aliases, classify SourceType, parse platform/CAT/STIG/Rule/CCI/CVE, generate FindingKey and InstanceKey.                                   | Malformed rows route exclusively to Needs Review.              |
| group_findings()      | Group valid current evidence by FindingKey and aggregate Hosts, IPs, plugin output, descriptions, earliest FirstObserved, and distinct counts. | Conflicting grouped values reported as validation warnings.    |
| build_baselines()     | Update Vulnerability and Compliance Baseline repositories from current valid evidence and prior repository state.                              | Never delete prior repository rows.                            |
| apply_manual()        | Carry forward analyst-entered Status, Workflow, Disposition, Assigned To, Target/Actual dates, comments, and milestones.                       | Visible POAM edits win over hidden persistence.                |
| closure_engine()      | Perform scope-aware instance and finding closure.                                                                                              | No closure outside current scan scope.                         |
| run_ledger_update()   | Append RunID, RunDate, ScanScope, input file list, hashes, counts, and status.                                                                 | Failed runs marked Failed.                                     |
| rollback_engine()     | List, ignore, restore, rollback, and rebuild from valid runs.                                                                                  | Never physically delete evidence.                              |
| write_workbook()      | Create workbook with required tabs, tables, charts, formatting, dropdowns, validation, and staged save.                                        | Preserve staging file if validation fails.                     |

# Appendix K – Detailed Python Control Flow Pseudocode

Required end-to-end processing sequence for v21 Python-first build.

def process_run(args):  
preflight(args)  
prior = load_prior_workbook(args.history_book)  
run = create_run_ledger_entry(args)  
raw_rows = read_inputs(args.input_dir)  
valid = \[\]  
review = \[\]  
for raw in raw_rows:  
rec = normalize(raw)  
if rec.needs_review_reason:  
review.append(rec)  
continue \# exclusive routing: do not also count as valid evidence  
valid.append(rec)  
current_scope = derive_scan_scope(valid, args)  
grouped = group_findings(valid)  
baselines = update_baselines(prior.baselines, valid, current_scope,
run)  
active_poam = build_active_poam(grouped, prior.manual, baselines)  
closed = closure_engine(prior, valid, current_scope, args)  
active_poam = apply_reopen_precedence(active_poam, prior.manual)  
assurance = compute_validation(active_poam, baselines, closed, review,
run)  
workbook = render_workbook(active_poam, baselines, closed, assurance,
run)  
save_staging_validate_replace(workbook, args.out_path)

# Appendix L – Detailed Power Query M Design

Power Query must match Python logic exactly where used. This appendix
captures mandatory query functions and behaviors.

| **M Function / Query**   | **Purpose**                                        | **Mandatory Detail**                                                          |
|--------------------------|----------------------------------------------------|-------------------------------------------------------------------------------|
| fxField                  | Alias-safe record field access.                    | Accepts possible column names and returns normalized value.                   |
| fxDate                   | Converts source text/date values to nullable date. | Invalid dates return null and trigger Needs Review when required.             |
| fxCAT                    | Extracts CAT.                                      | Checks CAT III, CAT II, CAT I in that order.                                  |
| fxPlatform               | Classifies platform.                               | Database evidence wins over hostname-only Windows evidence.                   |
| qry_RawScans             | Loads all CSVs.                                    | Uses Table.Combine across promoted tables; never first-file column expansion. |
| qry_NormalizedFindings   | Normalizes all rows.                               | Builds Python-identical FindingKey and InstanceKey.                           |
| qry_ActiveCompliancePOAM | Compliance POAM feed.                              | FAILED/MANUAL only. PASSED excluded.                                          |
| qry_ComplianceBaseline   | Compliance baseline feed.                          | Includes FAILED, MANUAL, PASSED.                                              |
| qry_AssuranceDashboard   | Computed validation.                               | Produces counts from tables, not hardcoded PASS values.                       |

Power Query key parity:  
VUL = "VUL\|" & \[Platform\] & "\|" & \[PluginID\] & "\|" & (if \[CVE\]
\<\> "" then \[CVE\] else \[PluginName\])  
COMP = "COMP\|" & \[Platform\] & "\|" & \[STIGID\] & "\|" & \[RuleID\] &
"\|" & \[CAT\]  
  
Raw ingest requirement:  
Combined = Table.Combine(WithTables\[T\])

# Appendix M – Detailed VBA Macro Design

VBA is optional and only for macro-enabled environments. It must not
change the authoritative business logic.

| **Macro**               | **Purpose**                                                        | **Constraint**                          |
|-------------------------|--------------------------------------------------------------------|-----------------------------------------|
| Btn_RefreshAndStamp     | Refreshes Power Query, recalculates workbook, stamps refresh time. | Must not alter keys or source evidence. |
| Btn_CommitManualNotes   | Commits new POAM comments/milestones into persistence store.       | POAM tabs are visible edit surface.     |
| Btn_AppendTrendSnapshot | Adds run snapshot to trend/run store.                              | RunID required.                         |
| Btn_ApplyFormatting     | Reapplies V21 colors and conditional formatting.                   | Uses exact V21 palette.                 |
| Btn_ValidateWorkbook    | Computes validation counts.                                        | Must report actual counts.              |
| Btn_PrepareForAOReview  | Hides support sheets and protects formulas in distribution copy.   | Master workbook remains unmodified.     |

# Appendix N – Standalone Excel Operating Procedure

This is the near-term production operating model when Python, macros,
admin rights, or Power Query are not available. The workbook remains the
operational artifact.

| **Step** | **Action**                                                    | **Expected Result**                                                           |
|----------|---------------------------------------------------------------|-------------------------------------------------------------------------------|
| 1        | Open V21 workbook and review ReadMe.                          | User understands which tabs are operational and which are baseline/reporting. |
| 2        | Use Vulnerability POAM and Compliance POAM as edit surfaces.  | Analyst works active issues directly.                                         |
| 3        | Filter Workflow = Needs Review.                               | Review queue visible without separate tab.                                    |
| 4        | Use Current Findings Explorer for platform views.             | No platform-tab sprawl required.                                              |
| 5        | Use Compliance Baseline Repository for STIG baseline posture. | PASSED/FAILED/MANUAL controls visible long term.                              |
| 6        | Use Assurance Dashboard before AO/ISSM distribution.          | Validation and ingestion quality checked.                                     |
| 7        | Save master workbook before next automation run.              | Python/PQ/VBA can preserve manual fields.                                     |

# Appendix O – M365 / SharePoint / Dataverse Future Implementation

Future database implementation includes SharePoint Lists or Dataverse.
This is not Monday priority, but V21 must define how logic carries
forward.

| **Component**          | **Recommended Object**             | **Purpose**                                 |
|------------------------|------------------------------------|---------------------------------------------|
| Scan Drop              | SharePoint Document Library        | Stores raw ACAS/SCAP CSVs and metadata.     |
| Finding Instances      | Dataverse table or SharePoint list | One row per InstanceKey per RunID.          |
| Findings               | Dataverse table/list               | One row per FindingKey.                     |
| Compliance Baseline    | Dataverse table                    | All compliance control states.              |
| Vulnerability Baseline | Dataverse table                    | All vulnerability history.                  |
| Run Ledger             | Dataverse table/list               | Run governance, ignore, rollback.           |
| Power Automate         | Flows                              | Ingestion, notifications, workflow actions. |
| Power BI               | Reports                            | Leadership dashboards.                      |
| Excel Export           | Generated workbook                 | AO/ISSM portable artifact.                  |

# Appendix P – AWS / Cloud-Native Future Implementation

AWS/cloud-native implementation is a future pathway for larger-scale
automation. It must not change the V21 rules.

| **Component**         | **Use**                                   | **Rulebook Constraint**                        |
|-----------------------|-------------------------------------------|------------------------------------------------|
| S3                    | Raw scan archive and processed artifacts. | Objects keyed by RunID and file hash.          |
| Lambda/ECS            | Parser and normalizer.                    | Same FindingKey/InstanceKey and closure logic. |
| Glue/Athena           | Data lake catalog and queries.            | Partition by RunID, Platform, SourceType.      |
| RDS/Aurora/PostgreSQL | Operational relational store.             | Findings, Instances, Baselines, Run Ledger.    |
| QuickSight            | Dashboards.                               | Metrics must match Executive Summary.          |
| Excel export job      | Creates workbook artifact.                | Must match V21 workbook architecture.          |

# Appendix Q – SQL Logical Schema

A future relational backend should use the following logical schema so
workbook, M365, and AWS implementations remain aligned.

| **Table**             | **Primary Key**           | **Purpose**                        |
|-----------------------|---------------------------|------------------------------------|
| Runs                  | RunID                     | Run governance.                    |
| InputFiles            | RunID + FileHash          | Input file traceability.           |
| FindingInstances      | RunID + InstanceKey       | Per-run evidence.                  |
| Findings              | FindingKey                | Grouped current state.             |
| VulnerabilityBaseline | RepositoryKey             | Vulnerability historical baseline. |
| ComplianceBaseline    | RepositoryKey             | Compliance/STIG baseline.          |
| ManualNotes           | FindingKey + Timestamp    | Comment/milestone stack.           |
| StateTransitions      | FindingKey + TransitionID | Status/workflow/disposition audit. |
| ValidationResults     | RunID + CheckName         | Computed QA results.               |

Suggested constraints:  
UNIQUE(RunID, InstanceKey) on FindingInstances  
UNIQUE(FindingKey) on Findings  
UNIQUE(RunID, FileHash) on InputFiles  
FOREIGN KEY FindingInstances.RunID -\> Runs.RunID

# Appendix R – Three-Run Persistence Harness

This test proves persistence, closure, and bad-run behavior better than
a single workbook inspection.

| **Run**                    | **Input Change**                              | **Expected Result**                                            |
|----------------------------|-----------------------------------------------|----------------------------------------------------------------|
| R1 Baseline                | Full valid dataset.                           | Active POAM populated; baselines populated; Run Ledger Active. |
| R2 Removed finding         | Remove one valid finding in same scope.       | One finding/instance closes; active count decreases.           |
| R3 Another removed finding | Remove a second valid finding.                | R2 closed finding persists and R3 closure added.               |
| R4 Scope rotation          | Run Database only after Windows/RHEL history. | Only Database scope evaluated; Windows/RHEL not mass-closed.   |
| R5 Bad run                 | Corrupt or partial dataset.                   | Run can be marked Ignored and rebuild excludes it.             |

# Appendix S – Closure Decision Table

This table is the operational guardrail against accidental mass-closure.

| **Prior State**             | **Current Scope**              | **Current Evidence**    | **Action**                                                     |
|-----------------------------|--------------------------------|-------------------------|----------------------------------------------------------------|
| Open VUL Windows            | Windows vulnerability included | Instance absent         | Close instance; close FindingKey only if all instances absent. |
| Open VUL Windows            | Database vulnerability only    | Windows absent          | No closure; out of scope.                                      |
| Open COMP Database CAT II   | Database compliance included   | Rule absent             | Close/remediate if all instances absent and no exception.      |
| Closed / Accepted Risk      | Same scope                     | Absent                  | Remain Closed / Accepted Risk.                                 |
| Closed / Remediated         | Same scope                     | Present again           | Status Open, Workflow Reopened.                                |
| Open / Needs Review         | Same scope                     | Malformed still present | Remain Open / Needs Review.                                    |
| Open / Technical Dependency | Same scope                     | Absent                  | Flag for review; do not auto-close unless policy allows.       |

# Appendix T – Needs Review Decision Table

Needs Review is exclusive routing for malformed source records and an
operational workflow for analyst correction.

| **Defect**                       | **Severity** | **Workflow**          | **Evidence Counted?**                             |
|----------------------------------|--------------|-----------------------|---------------------------------------------------|
| Missing Host                     | High         | Needs Review          | No valid evidence until corrected.                |
| Missing IP                       | High         | Needs Review          | No valid evidence until corrected.                |
| Missing CAT for compliance       | High         | Needs Review          | No due date; do not default.                      |
| Missing RuleID/STIGID            | High         | Needs Review          | No valid FindingKey.                              |
| Missing FirstObserved            | Medium       | Needs Review          | No due date until corrected or approved fallback. |
| Unknown platform                 | Medium       | Needs Review or Other | Allowed only if Other is approved.                |
| Duplicate file hash              | Medium       | Assurance warning     | Duplicate file excluded unless allowed.           |
| Duplicate InstanceKey same RunID | High         | Validation fail       | Must resolve before production ready.             |

# Appendix U – Production Test Checklist

Use this checklist to validate each V21 build before production use.

| **Test ID** | **Test**                        | **Pass Criteria**                                                    |
|-------------|---------------------------------|----------------------------------------------------------------------|
| T01         | Python builds workbook          | Output workbook exists and opens without repair.                     |
| T02         | Required tabs                   | All visible V21 tabs present; support tabs hidden/consolidated.      |
| T03         | Database classification         | Database test files populate Database platform in Explorer/baseline. |
| T04         | Actual Completion Date typing   | Actual Completion Date cells are real dates.                         |
| T05         | Last Modified typing            | Last Modified cells are real dates/datetimes.                        |
| T06         | Needs Review display            | Needs Review rows orange; no separate operational tab required.      |
| T07         | Scope closure                   | Database-only run does not close Windows/RHEL.                       |
| T08         | Closed persistence              | Closed findings persist across R2/R3.                                |
| T09         | PASSED compliance baseline      | PASSED controls present in Compliance Baseline Repository.           |
| T10         | Medium compliance POAM          | MANUAL rows active in Compliance POAM.                               |
| T11         | Explorer replaces platform tabs | Explorer filters to Windows/RHEL/Database and shows the same fields. |
| T12         | Run rollback                    | Ignored run excluded from rebuild.                                   |
| T13         | Bad file handling               | Bad CSV does not crash; Assurance Dashboard reports error.           |
| T14         | Charts                          | All Executive charts titled, sourced, and non-empty.                 |
| T15         | Validation                      | Formula/TextDate/Duplicate checks computed, not self-attested.       |
