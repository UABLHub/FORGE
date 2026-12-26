**ACAS POA&M V22.2  
MASTER ENGINEERING SPECIFICATION**

**Merged Authoritative Rulebook & Engineering Implementation Guide**

**Production Authority: Standalone Excel + Power Query  
**Python Role: Build, Validation, Migration, Regression, and Local Test
Harness  
Version: V22.2 Full Engineering Specification  
Generated: 2026-06-08

| **Document Control Item** | **Value**                                                                                                                      |
|---------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| Document Name             | ACAS POA&M V22.2 Master Engineering Specification                                                                              |
| Status                    | Authoritative Engineering Baseline for V22.2 implementation and local validation                                               |
| Primary Production Path   | Standalone Excel workbook with embedded Power Query / M logic                                                                  |
| Secondary Path            | Python workbook generator and validation harness; must match Excel + Power Query outputs                                       |
| Optional Enhancements     | VBA and Apps Script may support refresh, formatting, and live actions when explicitly risk accepted                            |
| Future Architecture       | Solution 2 v00: asset/software/PPS/cloud baseline modules; M365, Dataverse, SQL, AWS exports                                   |
| Source Basis              | Merged from V20 Technical Rulebook, V21 Engineering Rulebook concepts, V22.2 frozen architecture, and production test findings |

# Table of Contents

Use Microsoft Word: References \> Table of Contents \> Automatic Table
to generate or refresh the table of contents before final publication.
The document uses Word heading styles for automatic TOC generation.

Major sections: Governance, Workbook Architecture, Data Model,
Vulnerability Processing, Compliance Processing, Baseline Repository,
Status Lifecycle, SLA, Closure, Persistence, Executive Summary, Current
Findings Pivot, Assurance Dashboard, Validation, Implementation
Procedures, Testing, Deployment, and Appendices.

# 0. Version Reconciliation and Authoritative Decisions

This section resolves conflicts across V20, V21, V22.1, and V22.2. Where
prior documents conflict, the V22.2 frozen architecture governs. V20
technical formulas and validation rules remain authoritative when not
contradicted by V22.2. V21 implementation appendices remain
authoritative where adapted to the V22.2 Excel-first production model.

| **Topic**                         | **Prior position**                                                                            | **V22.2 governing decision**                                                         | **Implementation consequence**                                                                                                     |
|-----------------------------------|-----------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| Production authority              | V20/V21 emphasized Python-first or hybrid build paths                                         | Standalone Excel + Power Query is the primary production path                        | All Python outputs must reproduce Excel/PQ logic; Python is not required in production                                             |
| Visible workbook tabs             | Earlier versions used many source, validation, platform, closed, and ledger tabs              | Eight visible tabs only                                                              | Source, validation, run, trend, color, and lookup tables move into Assurance or hidden support tabs                                |
| Vulnerability baseline repository | V21 included a Vulnerability Baseline Repository                                              | Removed from Solution 1                                                              | Closed/removed vulnerability visibility is retained through Finding History, Current Findings Pivot, trend metrics, and run ledger |
| Compliance baseline repository    | V20 stored active/compliance work but did not fully formalize a long-term baseline repository | Retained as first-class authoritative environment baseline                           | PASSED, FAILED, MANUAL, closed, and justified decisions remain preserved for STIG audit baseline tracking                          |
| Status model                      | V21 separated Status, Workflow, and Disposition                                               | Single Status field plus Compliance Justification field                              | Technical Dependency is a Justification for compliance closure, not a status                                                       |
| Needs Review                      | Earlier versions sometimes had a separate Needs Review tab                                    | Needs Review is a Status value; no visible Needs Review tab                          | Rows are orange in operational views and summarized in Assurance Dashboard                                                         |
| Manual updates                    | Earlier designs used New Milestone / New Admin staging columns                                | Only Milestones & Updates and Admin Comments & Evidence remain visible manual fields | No visible New Milestone/Update or New Admin Comment/Evidence columns in V22.2 POAM tabs                                           |
| Multi-CVE handling                | V20/V21 allowed strategy choice                                                               | Mandatory CVE explosion                                                              | One normalized record and one FindingKey per CVE                                                                                   |
| Reopened findings SLA             | Prior DueDate used absolute earliest FirstObserved                                            | Reopened uses current recurrence-cycle anchor                                        | Prevents a returned finding from becoming instantly overdue due to old historical first-seen date                                  |
| Current Findings Explorer/Pivot   | V21 used Explorer concept                                                                     | Use Current Findings Pivot                                                           | Default views replace all former platform-specific tabs                                                                            |
| Run Ledger                        | Former separate/hidden tab                                                                    | Absorbed into Assurance Dashboard                                                    | Run governance is at the bottom of Assurance/Executive, not a prime standalone tab                                                 |

# 1. Governance, Purpose, and Production Authority

The ACAS POA&M V22.2 solution is an ISSM-ready operational workbook
design and data-processing standard. It transforms ACAS/Nessus
vulnerability and compliance exports into actionable POA&M tracking,
long-term compliance baseline evidence, executive reporting, and
assurance validation. The workbook is designed for restricted
environments where Python, macros, internet access, cloud connectors,
and admin rights may not be available.

| **Pathway**                    | **Role**                                                           | **Requirement**                                                                                                               |
|--------------------------------|--------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| Standalone Excel + Power Query | Primary production system of record                                | Must implement all V22.2 rules, refresh from ACAS/SCAP exports, and produce the operational workbook without Python or macros |
| Python toolkit                 | Local validation, build, migration, regression, and parity testing | Must produce identical schemas, keys, statuses, due dates, and metrics as the Excel/PQ implementation                         |
| VBA macros                     | Optional enhancement only                                          | May refresh, format, stack comments, and prepare AO copies only when macros are authorized and risk accepted                  |
| Google Apps Script             | Non-authoritative testing convenience                              | May be used for Google Sheets smoke testing only; not a production implementation                                             |
| M365 / Dataverse / SQL / AWS   | Future Solution 2 architecture                                     | Must preserve the V22.2 key, SLA, closure, validation, and baseline rules if implemented later                                |

## 1.1 Engineering Objectives

- No silent file drops, skipped rows, or unreconciled ingestion totals.

- No loss of analyst-entered fields across refresh, rebuild, or rerun.

- One FindingKey and InstanceKey contract across Excel, Power Query,
  Python, VBA, and future backends.

- All date fields stored as true Excel dates, not text strings.

- Scope-aware closure so partial scans do not mass-close unrelated
  findings.

- PASSED compliance evidence preserved in the Compliance Baseline
  Repository.

- Closed vulnerabilities remain visible through Finding History, Current
  Findings Pivot, trend metrics, and run governance.

- The Executive Summary must be AO/ISSM-ready and not merely a developer
  metric sheet.

# 2. Workbook Architecture

V22.2 uses a compact eight-tab visible workbook. This resolves prior tab
sprawl while preserving all operational, evidence, baseline, reporting,
and validation functions. Hidden support tabs may exist but must not
become the analyst workflow surface.

| **Visible Tab**                | **Purpose**                                                                                                        | **Primary Audience**               | **Key Rules**                                                                                     |
|--------------------------------|--------------------------------------------------------------------------------------------------------------------|------------------------------------|---------------------------------------------------------------------------------------------------|
| Executive Summary              | Leadership dashboard with ownership, benchmark, scan, KPI, trend, risk, STIG completion, and data quality sections | AO, ISSM, ISSO, leadership         | Must source live tables/computed ranges only; never hardcoded PASS/metric values                  |
| Vulnerability POAM             | Active vulnerability work items, one row per active vulnerability FindingKey                                       | ISSM, engineers, remediation teams | No Vulnerability Baseline Repository; closed vulnerabilities remain in history/pivot              |
| Compliance POAM                | Active FAILED/MANUAL compliance findings, one row per active compliance FindingKey                                 | ISSM, ISSO, SCA, system owners     | Uses V22.2 compact schema; PASSED excluded                                                        |
| Current Findings Pivot         | Filterable/sortable cross-cut replacing platform-specific tabs                                                     | ISSM, engineers, reviewers         | Default views reproduce former Windows/RHEL/Database/etc. platform tabs                           |
| Compliance Baseline Repository | Long-term STIG/control baseline and decision repository                                                            | ISSM, ISSO, AO, SCA                | Contains PASSED controls and closed/justified compliance decisions                                |
| Finding History                | Evidence layer, one row per host/IP/finding instance per run                                                       | Data engineer, ISSM, audit support | Never delete; bad runs are ignored through run governance, not physically removed                 |
| Assurance Dashboard            | Validation, manifest, run ledger, trend history, color legend, and health checks                                   | ISSM, developer, QA, AO pre-check  | Absorbs former separate governance tabs                                                           |
| ReadMe                         | User guidance, production procedure, and support warnings                                                          | All users                          | Explains edit surfaces, refresh steps, do-not-check-Data-Model guardrail, and production recovery |

## 2.1 Hidden Support Tabs

| **Hidden / Support Tab** | **Contents**                                                           | **Used By**                                     |
|--------------------------|------------------------------------------------------------------------|-------------------------------------------------|
| Pivot Source             | Flat current findings table with dimensions and metrics                | Current Findings Pivot, Executive Summary       |
| Executive Summary Source | KPI tables, chart source ranges, cross-tabs, trend sources             | Executive Summary charts and KPI cards          |
| Trend History Source     | Per-run metrics: open, closed, overdue, NEW-Open, needs review, totals | Executive trend chart and Assurance history     |
| Validation Source        | Computed validation gate counts                                        | Assurance Dashboard and Data Integrity Snapshot |
| Run History Source       | Run ledger detail with file hashes, scope, row counts, status          | Assurance Dashboard run governance              |
| Lookup Lists             | Dropdown lists and color standards                                     | Data validation and conditional formatting      |

# 3. Authoritative Data Model

V22.2 separates evidence, operational work, baseline decisions, and run
governance into distinct layers. This avoids mixing raw instances with
grouped POA&M rows or confusing active remediation with historical
baseline evidence.

| **Layer**              | **Granularity**                                    | **Key**                                   | **Workbook location**                 | **Retention**                                 |
|------------------------|----------------------------------------------------|-------------------------------------------|---------------------------------------|-----------------------------------------------|
| Finding History        | One observed host/IP/finding instance per run      | RunID + InstanceKey                       | Finding History                       | Never delete; bad runs marked Ignored         |
| Active POAM            | One actionable FindingKey                          | FindingKey                                | Vulnerability POAM / Compliance POAM  | Active items only; Status not Closed          |
| Compliance Baseline    | One compliance control observation and/or decision | FindingKey / InstanceKey / Benchmark keys | Compliance Baseline Repository        | Never delete except approved retention policy |
| Current Findings Pivot | Current flattened findings and rollups             | FindingKey and dimensions                 | Current Findings Pivot / Pivot Source | Rebuilt each run from current state           |
| Run Ledger             | One processing run                                 | RunID                                     | Assurance Dashboard                   | Never delete; status controls inclusion       |

## 3.1 Relationship Model

Run Ledger (RunID)  
-\> Finding History (RunID + InstanceKey)  
-\> Current Findings Pivot (latest/current flattened view)  
-\> Vulnerability POAM (active VUL FindingKeys)  
-\> Compliance POAM (active COMP FindingKeys)  
-\> Compliance Baseline Repository (PASSED, FAILED, MANUAL, Closed +
Justification)  
-\> Executive Summary Source / Trend History Source / Assurance
Dashboard

# 4. Key Contracts: FindingKey, InstanceKey, RepositoryKey, RunID

Keys are immutable processing contracts. Any pathway producing different
keys will break carry-forward, closure, reopen, trend, and baseline
logic.

| **Object**                              | **Formula**                            | **Example**                                                   | **Editable**            |
|-----------------------------------------|----------------------------------------|---------------------------------------------------------------|-------------------------|
| Vulnerability FindingKey                | VUL\|Platform\|PluginID\|CVE           | VUL\|Windows\|26917\|CVE-2020-26917                           | No                      |
| Vulnerability FindingKey when CVE blank | VUL\|Platform\|PluginID\|PluginName    | VUL\|RHEL\|12345\|Unsupported Package Detected                | No                      |
| Compliance FindingKey                   | COMP\|Platform\|STIGID\|RuleID\|CAT    | COMP\|Database\|SQL6-D0-004500\|SV-213902_rule\|CAT II        | No                      |
| InstanceKey                             | Platform\|Host\|IP\|FindingKey         | Windows\|WIN01\|10.0.0.1\|VUL\|Windows\|26917\|CVE-2020-26917 | No                      |
| RunID                                   | User or engine provided run identifier | RUN-V22-2-001                                                 | No after run acceptance |

## 4.1 Key Sanitization

Before any key component is inserted into a composite key, the component
must be sanitized so delimiter collisions do not corrupt downstream
string splitting. Sanitization applies equally to Python, Power Query,
Excel formulas, VBA, and future database implementations.

| **Input condition**                  | **Required normalization**                                                |
|--------------------------------------|---------------------------------------------------------------------------|
| Pipe character \| inside source text | Replace with hyphen -                                                     |
| Carriage return / line feed / tab    | Replace with single space                                                 |
| Multiple spaces                      | Collapse to single space                                                  |
| Leading/trailing whitespace          | Trim                                                                      |
| Null values                          | Use blank string and route to Needs Review when the component is required |

def clean_key_component(value):  
s = str(value or '').replace('\|','-').replace('\r',' ').replace('\n','
').replace('\t',' ')  
return re.sub(r'\s+',' ', s).strip()  
  
def split_cves(raw):  
cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(raw or '').upper())  
return cves or \[''\]

# 5. Platform Classification Engine

Platform classification must inspect multiple fields. Database
classification is first-class and must not be overridden by
Windows-looking hostnames when plugin family, STIGID, RuleID, plugin
name, or other evidence indicates Database.

| **Priority** | **Evidence field**          | **Reason**                                                                                      |
|--------------|-----------------------------|-------------------------------------------------------------------------------------------------|
| 1            | Plugin Family               | Most reliable ACAS grouping; identifies Databases, Windows, Red Hat Local Security Checks, etc. |
| 2            | STIGID / RuleID             | SQL6, O19C, RHEL, WN22, and related patterns strongly indicate platform                         |
| 3            | Plugin Name / Synopsis      | Contains Oracle, SQL Server, RHEL, Windows, Apache, Cisco, etc.                                 |
| 4            | Description / Plugin Output | Useful fallback when metadata is incomplete                                                     |
| 5            | Source filename             | ACAS_Database_Compliance, RHEL_Vulnerability, Windows_STIG, etc.                                |
| 6            | Hostname / DNS              | Lowest reliability; hostnames may include misleading strings                                    |

| **Platform**         | **Positive indicators**                                                                  | **Conflict rule**                                                                            |
|----------------------|------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| Database             | Plugin Family=Databases; SQL, Oracle, MySQL, PostgreSQL, DB2; SQL6/O19C STIG identifiers | Database wins over Windows when DB evidence exists                                           |
| Windows              | WN STIG IDs; Windows family/name; Windows server plugin names                            | Do not classify as Windows solely because hostname contains WIN if database indicators exist |
| RHEL                 | RHEL, Red Hat, Linux, RHSA, yum/dnf package references, RHEL STIG                        | RHEL wins when finding is OS/package level                                                   |
| Application          | Apache, Tomcat, middleware, web application, application framework                       | Application wins when finding is app-layer, not OS-layer                                     |
| Container / Registry | Docker, Kubernetes, container image, image digest, ECR, registry                         | Container wins when image/workload metadata exists                                           |
| Cloud                | AWS, Azure, GCP, IAM, S3, EC2, cloud configuration/service evidence                      | Cloud is source-type/platform when evidence is cloud control based                           |
| Network              | Cisco, router, switch, firewall, network device identifiers                              | Network wins over generic appliance naming when device evidence exists                       |

# 6. Vulnerability Processing Specification

The Vulnerability POAM is a lean, transaction-oriented active tracker.
V22.2 does not maintain a visible Vulnerability Baseline Repository.
Closed vulnerabilities are retained and reviewable in Finding History,
Current Findings Pivot filtered to Status = Closed, trends, and run
governance.

## 6.1 Input Aliases

| **Canonical field** | **Accepted aliases**                           |
|---------------------|------------------------------------------------|
| Plugin ID           | Plugin, Plugin ID, PluginID, Plugin Identifier |
| Plugin Name         | Plugin Name, Name, Synopsis                    |
| CVE                 | CVE, CVEs, CVE List                            |
| Severity            | Severity, Risk                                 |
| Host                | Host, Host ID, DNS Name, NetBIOS Name          |
| IP                  | IP Address, IP                                 |
| FirstObserved       | First Discovered, First Observed, First Seen   |
| LastObserved        | Last Observed, Last Seen                       |
| Plugin Output       | Plugin Output, Output                          |
| Remediation Steps   | Solution, Steps to Remediate, Fix, Remediation |

## 6.2 Vulnerability POAM Schema

| **Column**                | **Purpose**                        | **Source / rule**                                                               | **Editable**               |
|---------------------------|------------------------------------|---------------------------------------------------------------------------------|----------------------------|
| POAM ID                   | Operational tracker ID             | Generated sequentially or preserved by FindingKey                               | No                         |
| Plugin ID                 | ACAS/Nessus traceability           | Source plugin identifier                                                        | No                         |
| Plugin Name               | Human-readable vulnerability title | Source plugin name/synopsis                                                     | No                         |
| CVE                       | Exploded individual CVE            | Mandatory one CVE per normalized record when CVE exists                         | No                         |
| Severity                  | Risk severity                      | Critical/High/Medium/Low/Info                                                   | Controlled correction only |
| Plugin Output             | Raw scanner evidence               | Source plugin output aggregated by FindingKey                                   | No                         |
| Remediation Steps         | Fix text or solution               | Solution/Fix/Remediation source field                                           | No                         |
| Host (IP)                 | Affected host/IP evidence          | Stacked Host (IP) values; truncate with Finding History reference if excessive  | No                         |
| Status                    | Operational state                  | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed | Yes                        |
| Assigned To               | Owner / team                       | Manual carry-forward by FindingKey                                              | Yes                        |
| Due Date                  | True Excel date                    | Earliest current-cycle FirstObserved + SLA                                      | Formula/system             |
| SLA Status                | Due posture                        | Live formula or computed snapshot                                               | Formula/system             |
| Target Completion         | Planned remediation date           | Manual true date                                                                | Yes                        |
| Actual Completion         | Closure date                       | Manual or closure engine true date                                              | Yes                        |
| Last Modified             | Last analyst/system update         | Set when manual fields change or engine updates                                 | Yes/system                 |
| Milestones & Updates      | Manual history field               | Analyst editable; newest entries on top                                         | Yes                        |
| Admin Comments & Evidence | Manual evidence/notes field        | Analyst editable; newest entries on top                                         | Yes                        |
| FindingKey                | Hidden support key                 | Generated immutable key                                                         | Hidden / no                |

# 7. Compliance / SCAP / STIG Processing Specification

Compliance processing covers ACAS/Nessus compliance plugins, SCAP/STIG
audit CSVs, database audit files, and similar control assessment
exports. The active Compliance POAM contains only FAILED and MANUAL work
items whose Status is not Closed. PASSED controls and closed/justified
decisions are preserved in the Compliance Baseline Repository.

## 7.1 CAT, STIG, Rule, CCI Parsing

| **Element** | **Accepted patterns**                                     | **Canonical output**            |
|-------------|-----------------------------------------------------------|---------------------------------|
| CAT         | CAT \#I/II/III; CAT\|I/II/III; CAT:I/II/III; CAT I/II/III | CAT I, CAT II, CAT III, Unknown |
| CCI         | CCI \#CCI-000366; CCI: CCI-000366; CCI\|CCI-000366        | CCI-000366                      |
| STIGID      | STIG-ID \#WN22-SO-000005; STIG-ID: SQL6-D0-004500         | WN22-SO-000005 or equivalent    |
| RuleID      | Rule-ID \#SV-254300_rule; Rule-ID: SV-213902_rule         | SV-254300_rule                  |
| VulnID      | Vuln-ID \#V-254300; V-ID: V-254300                        | V-254300                        |

> **Engineering note:** CAT parsing order is mandatory: CAT III, then
> CAT II, then CAT I. CAT I is a substring of CAT II and CAT III;
> checking CAT I first can misclassify higher-numbered CAT values.

for cat in ('III','II','I'):  
if re.search(rf'CAT\s\*\[#\|:\]?\s\*{cat}\b', cross_refs, re.I):  
return f'CAT {cat}'  
return 'Unknown'

## 7.2 Result Logic

| **Signal**                             | **Internal Result**    | **Compliance POAM?** | **Baseline Repository?**    |
|----------------------------------------|------------------------|----------------------|-----------------------------|
| Plugin Output contains Result: FAILED  | FAILED                 | Yes                  | Yes                         |
| Severity = High compliance row         | FAILED                 | Yes                  | Yes                         |
| Plugin Output contains Result: WARNING | MANUAL                 | Yes                  | Yes                         |
| Severity = Medium compliance row       | MANUAL                 | Yes                  | Yes                         |
| Plugin Output contains Result: PASSED  | PASSED                 | No                   | Yes                         |
| Severity = Low compliance row          | PASSED                 | No                   | Yes                         |
| Unknown or conflicting result          | UNKNOWN / Needs Review | Needs Review status  | Needs Review until resolved |

## 7.3 Compliance POAM Schema

| **Column**                | **Purpose**                           | **Source / rule**                                                               | **Editable**               |
|---------------------------|---------------------------------------|---------------------------------------------------------------------------------|----------------------------|
| POAM ID                   | Operational tracker ID                | Generated sequentially or preserved by FindingKey                               | No                         |
| Plugin ID                 | ACAS/Nessus dashboard backtracking    | Source plugin identifier                                                        | No                         |
| Synopsis                  | Human-readable control/plugin title   | Plugin Name / Synopsis                                                          | No                         |
| Control Reference         | Stacked STIG ID, Rule ID, and CCI     | Multi-line field: STIG, Rule, CCI                                               | No                         |
| CAT                       | Compliance category                   | CAT I / CAT II / CAT III / Unknown; standalone column                           | Controlled correction only |
| Severity (Result)         | Paired severity and compliance result | Example: High (FAILED), Medium (MANUAL), Low (PASSED)                           | No                         |
| Plugin Output             | Raw ACAS/Nessus evidence              | Source plugin output; not equal to Result                                       | No                         |
| Remediation Steps         | Fix text                              | Solution/Fix/Steps to Remediate                                                 | No                         |
| Host (IP)                 | Affected host/IP evidence             | Stacked Host (IP) values                                                        | No                         |
| Status                    | Operational state                     | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed | Yes                        |
| Justification             | Closure or exception rationale        | Required when Status = Closed                                                   | Yes for compliance         |
| Assigned To               | Owner / team                          | Manual carry-forward by FindingKey                                              | Yes                        |
| Due Date                  | True Excel date                       | Earliest current-cycle FirstObserved + CAT SLA                                  | Formula/system             |
| SLA Status                | Due posture                           | Live formula or computed snapshot                                               | Formula/system             |
| Target Completion         | Planned completion date               | Manual true date                                                                | Yes                        |
| Actual Completion         | Actual closure date                   | Required for Closed when available                                              | Yes/system                 |
| Last Modified             | Last analyst/system update            | Set when manual fields change or engine updates                                 | Yes/system                 |
| Milestones & Updates      | Manual history field                  | Analyst editable; newest entries on top                                         | Yes                        |
| Admin Comments & Evidence | Manual evidence/notes field           | Analyst editable; newest entries on top                                         | Yes                        |
| FindingKey                | Hidden support key                    | Generated immutable key                                                         | Hidden / no                |

> **Engineering note:** The visible V22.2 Compliance POAM must not
> include New Milestone/Update or New Admin Comment/Evidence staging
> columns. The two manual fields retained on the POAM are Milestones &
> Updates and Admin Comments & Evidence.

# 8. Compliance Baseline Repository

The Compliance Baseline Repository is the authoritative environmental
STIG/control baseline. It is not merely a closed findings tab. It
preserves passed controls, failed controls, manual controls, closed
decisions, and justification decisions needed for authorization package
review and audit continuity.

| **Field**              | **Purpose**                                                                                                |
|------------------------|------------------------------------------------------------------------------------------------------------|
| Benchmark / Audit Name | Name of STIG/SRG/SCAP benchmark or audit file family                                                       |
| Benchmark Version      | Version/release of benchmark, e.g., V3R2                                                                   |
| ACAS Policy Name       | ACAS/Nessus scan or audit policy name                                                                      |
| Scan Type / Policy     | Credentialed vulnerability, SCAP compliance, database audit, etc.                                          |
| Audit File             | Source file that contributed the control observation                                                       |
| Audit Date             | True date from export metadata, LastObserved, filename, or file metadata fallback                          |
| Platform               | Windows, RHEL, Database, Container, Application, Cloud, Network, Other                                     |
| Host (IP)              | Resource evidence for the observed control                                                                 |
| Plugin ID              | Traceability to ACAS/Nessus dashboard                                                                      |
| Synopsis               | Control or plugin title                                                                                    |
| Control Reference      | Stacked STIG/Rule/CCI                                                                                      |
| CAT                    | CAT I/II/III/Unknown                                                                                       |
| Severity (Result)      | Severity paired with PASSED/FAILED/MANUAL                                                                  |
| Status                 | Open/Closed/Needs Review/etc. or PASSED evidence state as appropriate                                      |
| Justification          | Required for Closed non-PASSED decisions                                                                   |
| Completion Group       | Complete - Passed; Complete - Closed with Justification; Open - Failed; Open - Manual; Open - Needs Review |
| FindingKey             | Hidden key for matching and rollups                                                                        |

## 8.1 STIG Completion Engine

STIG completion tracking answers: how complete is the assessed baseline
for each benchmark/audit name and version? This is separate from
counting open findings. It is intended for AO, ISSM, SCA, and
baseline-review use.

| **Metric**              | **Formula / definition**                                                                                   |
|-------------------------|------------------------------------------------------------------------------------------------------------|
| Total Controls Observed | PASSED + FAILED + MANUAL + Needs Review for a Benchmark/Audit Name + Version                               |
| Completed Controls      | PASSED + Status = Closed with valid Justification                                                          |
| Open Controls           | NEW-Open + Open + In Progress + Pending Validation + Reopened + Needs Review + unresolved MANUAL/FAILED    |
| Completion %            | Completed Controls / Total Controls Observed                                                               |
| Completion Group        | Complete - Passed; Complete - Closed with Justification; Open - Failed; Open - Manual; Open - Needs Review |

# 9. SLA, Due Date, and Recurrence Engine

| **Finding Type** | **Driver**  | **SLA Days**                       |
|------------------|-------------|------------------------------------|
| Vulnerability    | Critical    | 21                                 |
| Vulnerability    | High        | 21                                 |
| Vulnerability    | Medium      | 45                                 |
| Vulnerability    | Low         | 180                                |
| Vulnerability    | Info        | 180                                |
| Compliance       | CAT I       | 30                                 |
| Compliance       | CAT II      | 90                                 |
| Compliance       | CAT III     | 180                                |
| Compliance       | Unknown CAT | No Due Date; route to Needs Review |

## 9.1 Due Date Formula

DueDate is calculated at grouped FindingKey level. The date anchor is
the earliest FirstObserved value among active instances in the current
recurrence cycle. It must not use LastObserved, scan date, workbook
created date, or the latest host FirstObserved.

DueDate = Earliest FirstObserved in current recurrence cycle + SLA
Days  
  
Excel structured formula:  
=IF(OR(\[@\[Earliest
FirstObserved\]\]="",\[@SLADays\]=""),"",\[@\[Earliest
FirstObserved\]\]+\[@SLADays\])  
  
Python snapshot:  
def due_date(first_observed, recurrence_start, status, sla_days):  
anchor = recurrence_start if status == 'Reopened' and recurrence_start
else first_observed  
return anchor + timedelta(days=sla_days) if anchor and sla_days else
None

## 9.2 SLA Status Formula

| **SLA Status** | **Logic**           | **Color** |
|----------------|---------------------|-----------|
| OVERDUE        | DueDate \< TODAY()  | Red       |
| Due Soon       | 0-5 days remaining  | Maroon    |
| Near Due       | 6-15 days remaining | Amber     |
| On Track       | 16+ days remaining  | Green     |
| No Due Date    | DueDate blank       | Gray      |

=IF(\[@\[Due Date\]\]="","No Due Date",  
IF(\[@\[Due Date\]\]\<TODAY(),"OVERDUE",  
IF(\[@\[Due Date\]\]-TODAY()\<=5,"Due Soon",  
IF(\[@\[Due Date\]\]-TODAY()\<=15,"Near Due","On Track"))))

# 10. Status Lifecycle, Justification, and Transitions

| **Status**         | **Meaning**                                                                                                    | **Formatting**                                |
|--------------------|----------------------------------------------------------------------------------------------------------------|-----------------------------------------------|
| NEW-Open           | FindingKey never previously observed; automatically promotes to Open on the next run unless analyst changed it | Same fill as Open; yellow font                |
| Open               | Known active deficiency requiring action                                                                       | Red fill / white font                         |
| In Progress        | Remediation or review underway                                                                                 | Blue fill / white font                        |
| Pending Validation | Believed addressed; awaiting validation                                                                        | Amber fill / black font                       |
| Reopened           | Previously closed/absent finding returned                                                                      | Dark red fill / white font                    |
| Needs Review       | Data, parsing, classification, or logic issue                                                                  | Entire row orange except dedicated risk cells |
| Closed             | No longer active; compliance requires Justification                                                            | Gray fill / white font                        |

| **Justification**    | **Meaning**                                                                                                              |
|----------------------|--------------------------------------------------------------------------------------------------------------------------|
| Remediated           | Verified corrected or resolved                                                                                           |
| Accepted Risk        | AO or risk authority accepts residual risk                                                                               |
| False Positive       | Finding determined not valid                                                                                             |
| Not Applicable       | Control does not apply to environment/resource                                                                           |
| Superseded           | Control/finding replaced by newer requirement or merged item                                                             |
| Technical Dependency | Closure/exception depends on external technical constraint, enterprise GPO, inherited service, vendor, or upstream owner |

## 10.1 Transition Matrix

| **From**           | **To**                              | **Allowed?**    | **Required action**                                                                                          |
|--------------------|-------------------------------------|-----------------|--------------------------------------------------------------------------------------------------------------|
| NEW-Open           | Open                                | Yes / automatic | Engine pre-pass promotes next run unless analyst changed status                                              |
| Open               | In Progress                         | Yes             | Analyst begins remediation or review                                                                         |
| In Progress        | Pending Validation                  | Yes             | Believed fixed and awaiting scan/audit validation                                                            |
| Pending Validation | Closed                              | Yes             | Confirm absence or approved decision; compliance requires Justification and Actual Completion where possible |
| Closed             | Reopened                            | Yes             | Finding reappears or analyst manually reopens                                                                |
| Needs Review       | Open / In Progress                  | Yes             | Analyst resolves data issue                                                                                  |
| Closed             | Open or Pending Validation directly | No              | Must move through Reopened for recurrence tracking                                                           |

# 11. Query-Driven Routing, Closure, and Reopen Engine

Production Excel prefers query-driven routing over physical row
movement. The Active Compliance POAM is a filtered view where Status is
not Closed. The Compliance Baseline Repository is the view where PASSED
evidence and Closed compliance decisions are preserved. VBA or Apps
Script live row movement is optional and risk accepted because it can
conflict with Power Query refresh.

| **Scenario**                                                              | **Close?** | **Reason**                            |
|---------------------------------------------------------------------------|------------|---------------------------------------|
| Current run Database only; prior Windows finding absent                   | No         | Windows not in current scope          |
| Current run RHEL vulnerability scan; prior RHEL vulnerability absent      | Yes        | Same platform and source type scanned |
| Current run Database compliance only; prior Database vulnerability absent | No         | Same platform but wrong source type   |
| Current run full environment; prior finding absent                        | Yes        | Full scope confirms absence           |

## 11.1 Scope Derivation

- ScanScope is derived from valid evidence in the current run:
  platforms, source types, audit-file families, and source filenames.

- No-code Excel/PQ path may derive scope from scan archive folder names
  and metadata columns.

- Python local validation may allow explicit override parameters such as
  -NoClosure or -ClosureScope, but must record the override in Assurance
  Dashboard.

- A finding may only close when all its active instances are absent from
  a valid current scope covering the same platform and source type.

# 12. Needs Review Engine

Needs Review is a Status value, not a separate visible tab. Rows with
Needs Review are visible on POAM/Pivot surfaces and summarized in
Assurance Dashboard. Routing is exclusive: malformed source rows routed
to Needs Review are not also counted as normal Finding History or
baseline rows until resolved.

| **Condition**                       | **Routing**                                 | **Expected fix**                                        |
|-------------------------------------|---------------------------------------------|---------------------------------------------------------|
| Missing Host or IP                  | Status = Needs Review                       | Correct source export or provide approved mapping       |
| Missing Plugin ID                   | Status = Needs Review                       | Fix source export / alias map                           |
| Missing FirstObserved / bad date    | Status = Needs Review                       | Fix source date or apply approved fallback              |
| Compliance missing CAT              | Status = Needs Review                       | Do not default to CAT II; parse or assign with evidence |
| Compliance missing STIGID or RuleID | Status = Needs Review                       | Correct Cross References or map control ID              |
| Unknown SourceType                  | Status = Needs Review                       | Classify as Vulnerability or Compliance                 |
| Duplicate/conflicting FindingKey    | Status = Needs Review / Assurance collision | Resolve key collision; do not silently merge            |

# 13. Manual Data Preservation

POAM tabs are the analyst edit surface in the V22.2 workbook. Hidden
persistence tables may exist for Power Query/VBA compatibility, but
analysts are not required to edit them directly. Manual fields must
survive refresh, rebuild, and rerun by Joining on FindingKey.

| **Manual field**          | **Applies to**               | **Carry-forward key** | **Rules**                                                   |
|---------------------------|------------------------------|-----------------------|-------------------------------------------------------------|
| Assigned To               | Vulnerability and Compliance | FindingKey            | Preserve unless analyst clears                              |
| Status                    | Vulnerability and Compliance | FindingKey            | Preserve except NEW-Open pre-pass and closure/reopen engine |
| Justification             | Compliance                   | FindingKey            | Required when Status = Closed                               |
| Target Completion         | Vulnerability and Compliance | FindingKey            | True date                                                   |
| Actual Completion         | Vulnerability and Compliance | FindingKey            | True date; required/expected for closures                   |
| Milestones & Updates      | Vulnerability and Compliance | FindingKey            | Manual history; newest entry on top                         |
| Admin Comments & Evidence | Vulnerability and Compliance | FindingKey            | Manual evidence; newest entry on top                        |
| Last Modified             | Vulnerability and Compliance | FindingKey            | Set on manual or engine update                              |

> **Engineering note:** Visible staging columns named New
> Milestone/Update and New Admin Comment/Evidence are not part of the
> V22.2 POAM schema. Optional VBA/Python can assist timestamping, but
> analysts may type directly into Milestones & Updates and Admin
> Comments & Evidence.

# 14. Current Findings Pivot

Current Findings Pivot replaces former platform-specific tabs. It must
let users reproduce all previously separate views through
filters/slicers while keeping visible tabs limited. If native
PivotTables are unavailable, a structured filtered table with
slicer-like filters is acceptable.

| **Default view / filter**                                                     | **Equivalent removed tabs**                                   |
|-------------------------------------------------------------------------------|---------------------------------------------------------------|
| SourceType = Vulnerability; Platform = Windows                                | Vulnerability - Windows                                       |
| SourceType = Vulnerability; Platform = RHEL                                   | Vulnerability - RHEL                                          |
| SourceType = Vulnerability; Platform = Database                               | Vulnerability - Database                                      |
| SourceType = Vulnerability; Platform = Container / Registry                   | Vulnerability - Container / Registry                          |
| SourceType = Vulnerability; Platform = Application / Cloud / Network          | Vulnerability - Application / Cloud / Network                 |
| SourceType = Compliance; Platform = Windows                                   | Compliance - Windows                                          |
| SourceType = Compliance; Platform = RHEL                                      | Compliance - RHEL                                             |
| SourceType = Compliance; Platform = Database                                  | Compliance - Database                                         |
| SourceType = Compliance; Platform = Container / Application / Cloud / Network | Compliance - Container / Application / Cloud / Network        |
| Status = Closed; SourceType = Vulnerability                                   | Closed vulnerability visibility without a separate repository |

| **Pivot Source Field** | **Purpose**                                      |
|------------------------|--------------------------------------------------|
| SourceType             | Vulnerability vs Compliance                      |
| Platform               | Windows/RHEL/Database/etc. filtering             |
| Status                 | Lifecycle filtering                              |
| Justification          | Compliance decision filtering                    |
| Severity               | Vulnerability risk filtering                     |
| CAT                    | Compliance category filtering                    |
| SLAStatus              | Due posture filtering                            |
| Due Date               | Sort ascending for work prioritization           |
| FindingKey             | Traceability                                     |
| Hosts/IPs              | Evidence summary                                 |
| Distinct Host Count    | Reporting metric; belongs here, not POAM tracker |
| Benchmark / Audit Name | STIG/audit filtering                             |

# 15. Executive Summary Design

The Executive Summary must read like an ISSM/AO decision dashboard
rather than a developer output sheet. It must be elegant, grouped, and
sourced from live tables/computed ranges. It must not display hardcoded
PASS values or static chart data.

| **Section order**                | **Required content**                                                                                                                                                           |
|----------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1\. System / Ownership Header    | System Name, Acronym, Package, Environment, Classification, Mission Owner, System Owner, Information Owner, ISSM, ISSO, AO, Reporting Period, Generated Date, Workbook Version |
| 2\. Benchmark & Scan Information | Benchmark/Audit Name, Benchmark Version, Audit Date, Assessment Type, ACAS Policy Name, Scan Type/Policy, Repository, Scan Window, Scanner Version when available              |
| 3\. Executive KPI Cards          | Open Vulnerabilities, Open Compliance, NEW-Open, Overdue, Closed This Run, Needs Review                                                                                        |
| 4\. Run Delta Summary            | New findings, closed findings, reopened findings, net change, direction/improving/worsening                                                                                    |
| 5\. Risk Posture                 | Severity distribution, CAT distribution, status distribution                                                                                                                   |
| 6\. SLA Health                   | OVERDUE, Due Soon, Near Due, On Track, No Due Date                                                                                                                             |
| 7\. Trends                       | Open findings and OVERDUE trend by RunID; trend must plot only FindingRows and OVERDUE                                                                                         |
| 8\. Platform Risk Ranking        | Windows, RHEL, Database, Application, Cloud, Network ranked by critical/CAT I/overdue                                                                                          |
| 9\. Ownership Dashboard          | Open, overdue, pending validation, and unassigned by Assigned To                                                                                                               |
| 10\. Aging Analysis              | 0-30, 31-60, 61-90, 91-180, 180+ buckets from earliest current-cycle FirstObserved                                                                                             |
| 11\. Top Findings                | Top Plugin IDs, CVEs, Rule IDs, STIG IDs, and high-impact findings by host count / overdue days                                                                                |
| 12\. STIG Completion             | Completion % per Benchmark/Audit Name + Version                                                                                                                                |
| 13\. Compliance Decision Summary | Remediated, Accepted Risk, False Positive, Not Applicable, Superseded, Technical Dependency                                                                                    |
| 14\. Data Integrity Summary      | Formula errors, text dates, duplicate keys, missing dropdowns, needs review, validation status                                                                                 |
| 15\. Run Governance              | RunID, scope, files, rows imported/quarantined/opened/closed, net change, run status; placed at bottom                                                                         |

| **Required chart**          | **Source rule**                                          |
|-----------------------------|----------------------------------------------------------|
| Severity Distribution       | Vulnerability current findings by Severity               |
| Compliance CAT Distribution | Compliance current/baseline findings by CAT              |
| Status Distribution         | Current findings by Status                               |
| SLA Health                  | Current findings by SLAStatus                            |
| Overdue by Platform         | Platform + OverdueCount only; one value series           |
| Aging Buckets               | Age bucket counts from earliest FirstObserved            |
| Top Findings                | Top N by distinct host count or overdue count            |
| Trend                       | RunID on x-axis; FindingRows and OVERDUE only            |
| Ownership                   | Assigned To vs open/overdue counts                       |
| STIG Completion             | Benchmark/Audit + Version vs Completion %                |
| Compliance Decision Summary | Justification counts from Compliance Baseline Repository |

# 16. Assurance Dashboard

Assurance Dashboard consolidates former separate validation, visual
validation, ingest manifest, import history, trend history, run ledger,
and color legend tabs. It must compute values from workbook data, not
self-attest PASS.

| **Assurance section** | **Contents**                                                                                                 |
|-----------------------|--------------------------------------------------------------------------------------------------------------|
| Validation Gates      | Computed PASS/FAIL table from Section 19                                                                     |
| Ingest Manifest       | Per-file rows in, grouped, passed, needs review, reconciled; TOTAL row must reconcile                        |
| Run Ledger            | RunID, run date, current scan date, input files, file hashes, scan scope, row counts, status                 |
| Import History        | Per-run file and row ingestion snapshots                                                                     |
| Trend History         | Per-run open, overdue, closed, NEW-Open, needs review, total rows                                            |
| Color Legend          | Option A palette used by all visible tabs                                                                    |
| Health Checks         | Collisions, recurrence, duplicate file hash detection, closure-scope confirmations, missing required columns |

# 17. Visual Standards and Conditional Formatting

Generated workbook values should receive direct fills where possible.
Conditional formatting must also exist for future manual edits.
Formatting must apply to cell fills, not only font colors. Alternating
row banding must not override risk/status cells.

| **Group**     | **Value**            | **Fill** | **Font** |
|---------------|----------------------|----------|----------|
| Severity      | Critical             | 800000   | FFFFFF   |
| Severity      | High                 | FF0000   | FFFFFF   |
| Severity      | Medium               | FFC000   | 000000   |
| Severity      | Low                  | 00B050   | FFFFFF   |
| Severity      | Info                 | 808080   | FFFFFF   |
| CAT           | CAT I                | FF0000   | FFFFFF   |
| CAT           | CAT II               | FFC000   | 000000   |
| CAT           | CAT III              | 00B050   | FFFFFF   |
| CAT           | Unknown              | 808080   | FFFFFF   |
| SLAStatus     | OVERDUE              | FF0000   | FFFFFF   |
| SLAStatus     | Due Soon             | 800000   | FFFFFF   |
| SLAStatus     | Near Due             | FFC000   | 000000   |
| SLAStatus     | On Track             | 00B050   | FFFFFF   |
| SLAStatus     | No Due Date          | 808080   | FFFFFF   |
| Status        | NEW-Open             | FF0000   | FFFF00   |
| Status        | Open                 | FF0000   | FFFFFF   |
| Status        | In Progress          | 5B9BD5   | FFFFFF   |
| Status        | Pending Validation   | FFC000   | 000000   |
| Status        | Reopened             | C00000   | FFFFFF   |
| Status        | Needs Review         | ED7D31   | FFFFFF   |
| Status        | Closed               | 808080   | FFFFFF   |
| Justification | Accepted Risk        | 7030A0   | FFFFFF   |
| Justification | False Positive       | A64D79   | FFFFFF   |
| Justification | Not Applicable       | BFBFBF   | 000000   |
| Justification | Remediated           | 808080   | FFFFFF   |
| Justification | Superseded           | 808080   | FFFFFF   |
| Justification | Technical Dependency | FFC000   | 000000   |

# 18. Dropdown and Data Validation Matrix

| **Column**    | **Values**                                                                                         | **Applies to**                                                                  |
|---------------|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| Status        | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed                    | Vulnerability POAM, Compliance POAM, Pivot Source                               |
| Justification | Blank, Remediated, Accepted Risk, False Positive, Not Applicable, Superseded, Technical Dependency | Compliance POAM and Compliance Baseline Repository; required if Status = Closed |
| Severity      | Critical, High, Medium, Low, Info                                                                  | Vulnerability and compliance correction fields                                  |
| CAT           | CAT I, CAT II, CAT III, Unknown                                                                    | Compliance                                                                      |
| SLAStatus     | OVERDUE, Due Soon, Near Due, On Track, No Due Date                                                 | Formula/system but controlled values for validation                             |

# 19. Validation Gates and Acceptance Criteria

| **Gate**                      | **Required result**                        | **Rationale**                                                   |
|-------------------------------|--------------------------------------------|-----------------------------------------------------------------|
| FormulaErrorCount             | 0                                          | No \#REF!, \#DIV/0!, \#VALUE!, \#NAME?, \#N/A, \#NULL!, \#NUM!  |
| DuplicateFindingKeyCount      | 0 in active POAMs                          | Prevents grouping and carry-forward defects                     |
| DuplicateInstanceKeyCount     | 0 per RunID                                | Detects duplicate files or repeated row ingestion               |
| TextDateCount                 | 0                                          | All date fields must be true Excel dates                        |
| MissingDueDateCount           | 0 except approved Needs Review/Unknown CAT | SLA tracking must be reliable                                   |
| MissingSeverityCount          | 0 except Needs Review                      | Vulnerability risk must be classified                           |
| MissingCATCount               | 0 except Needs Review                      | Compliance priority must be classified                          |
| UntitledChartCount            | 0                                          | Every executive chart must be titled                            |
| EmptyChartSourceCount         | 0 for required populated charts            | No visually empty dashboard artifacts                           |
| DropdownMissingCount          | 0 for controlled columns                   | Prevents free text drift                                        |
| ConditionalFormatMissingCount | 0 for required columns                     | Visual standards must be sustained                              |
| TabColorMissingCount          | 0 for visible required tabs                | Workbook navigation quality                                     |
| ClosureScopeViolations        | 0                                          | No closures outside valid scan scope                            |
| JustificationMissingOnClosed  | 0                                          | Closed compliance decisions require audit rationale             |
| ManifestReconciliation        | PASS                                       | Rows in = grouped + baseline + passed + needs review as defined |

# 20. Error Handling and Overwrite Protection

| **Condition**                       | **Required behavior**                                                                                                        |
|-------------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| Missing input folder                | Abort with clear message; do not generate empty workbook                                                                     |
| Empty input folder                  | Abort unless dry-run or template-only operation                                                                              |
| Bad CSV                             | Route file/rows to Assurance error report; do not silently skip                                                              |
| Duplicate file                      | Detect by hash and report on Assurance Dashboard                                                                             |
| Missing required column             | Apply alias fallback; if unresolved, route affected rows to Needs Review                                                     |
| Workbook open/locked                | Abort without overwrite; preserve staging file                                                                               |
| Missing Python/openpyxl             | PowerShell/Python path must stop with clear message for Python toolkit; production Excel path unaffected                     |
| Power Query Formula.Firewall        | Use Excel Parameter for ScanFolder instead of referencing query table inside Folder.Files; document privacy setting recovery |
| Data Model accidentally selected    | Warn to close without saving if possible; otherwise follow recovery runbook                                                  |
| Deleted/renamed worksheet or header | Preflight schema gate fails with exact missing sheet/header name                                                             |

Correct staging flow:  
1. Read inputs and history.  
2. Normalize and validate into memory/staging objects.  
3. Write staging workbook to \_staging folder.  
4. Open/validate staging workbook structure and metrics.  
5. If validation passes, replace final workbook.  
6. If validation fails, preserve staging and abort.  
Never overwrite the only historical workbook directly.

# 21. Standalone Excel + Power Query Implementation Procedure

This is the primary production implementation. It must run in Excel
Desktop without Python, macros, internet, or admin rights. Use
parameters and connection-only queries where needed to avoid
Formula.Firewall and workbook corruption.

1.  Open the V22.2 standalone workbook template in Excel Desktop.

2.  Review ReadMe and confirm required visible tabs exist.

3.  Create or verify parameters: ScanFolder,
    HistoryWorkbook/ArchiveFolder if used, IncludePassed if implemented,
    CurrentRunID, and optional CurrentScopeOverride.

4.  Set ScanFolder to the current export folder such as C:\ACAS\Run01.
    Use a true Power Query parameter, not a query-table reference inside
    Folder.Files, to avoid Formula.Firewall.

5.  Open Power Query Editor and verify the required queries exist: raw
    ingestion, normalization, vulnerability grouping, compliance
    grouping, compliance baseline, finding history, pivot source,
    executive source, validation source, assurance source.

6.  Use Table.Combine across promoted CSV tables. Do not expand columns
    based only on the first file.

7.  Load operational query outputs as Table to existing worksheet
    locations. Do not check Add this data to the Data Model unless
    explicitly designing a Power Pivot model.

8.  Refresh All. Resolve any query errors before using the workbook for
    production review.

9.  Review Assurance Dashboard before distributing to AO/ISSM audiences.

## 21.1 Query Load Guardrails

| **Action**                      | **Required selection**                                                                                       |
|---------------------------------|--------------------------------------------------------------------------------------------------------------|
| Load to POAM tabs               | Table                                                                                                        |
| Destination                     | Existing worksheet at defined top-left cell/header row                                                       |
| Add this data to the Data Model | Unchecked for normal production workbook                                                                     |
| Create new worksheet            | Avoid unless creating hidden/source tabs intentionally                                                       |
| Possible Data Loss warning      | Do not disconnect query-backed tables unless intentionally converting to static values for distribution copy |

# 22. Python Local Validation / Build Implementation Procedure

Python is not the production authority for V22.2, but it is a critical
test and validation harness. It must create the same workbook structure,
schemas, dates, keys, statuses, baseline tables, and metrics as
Standalone Excel + Power Query.

powershell.exe -ExecutionPolicy Bypass -File
C:\ACAS\Tool\Run-ProcessScans_v22_2.ps1 \`  
-InputDir "C:\ACAS\Run01" \`  
-OutDir "C:\ACAS\Reports" \`  
-HistoryBook "C:\ACAS\Reports\ACAS_POAM_Master.xlsx" \`  
-RunID "RUN-V22-2-001" \`  
-OutputName "ACAS_POAM_Master.xlsx" \`  
-Yes

| **Parameter**                | **Purpose**                                                          |
|------------------------------|----------------------------------------------------------------------|
| -InputDir                    | Folder containing current ACAS/Nessus/SCAP CSV exports               |
| -OutDir                      | Output folder for generated workbook and staging files               |
| -HistoryBook                 | Prior workbook used to preserve manual fields and historical state   |
| -RunID                       | Unique run identifier                                                |
| -OutputName                  | Workbook output filename                                             |
| -DryRun                      | Validate without replacing output                                    |
| -NoClosure                   | Ingest without automatic closure for partial/uncertain scope         |
| -ClosureScope                | Explicit closure scope override when automatic scope is insufficient |
| -IgnoreRun / -RebuildHistory | Bad-run recovery operations                                          |

# 23. Optional VBA / Live Automation Appendix

VBA is optional and must never be required for the production path. If
enabled, it must not change authoritative business logic. Macro-driven
live row movement is discouraged because Power Query refresh can
re-inject rows and create duplicate open/closed states. Query-driven
routing is preferred.

| **Macro**                         | **Allowed purpose**                                           | **Constraint**                                                               |
|-----------------------------------|---------------------------------------------------------------|------------------------------------------------------------------------------|
| Btn_RefreshAndStamp               | Refresh queries, recalculate workbook, stamp refresh time     | Must not alter keys or source evidence                                       |
| Btn_ApplyFormatting               | Reapply V22.2 colors, conditional formatting, tab colors      | Uses exact palette                                                           |
| Btn_ValidateWorkbook              | Compute validation counts                                     | Must report actual counts, not hardcoded PASS                                |
| Btn_PrepareForAOReview            | Hide support sheets and protect formulas in distribution copy | Master workbook remains unmodified                                           |
| Worksheet_Change live teleporting | Optional immediate row movement if explicitly risk accepted   | Not recommended; may conflict with Power Query and corrupt structured tables |

# 24. Production Operating Procedure

10. Place scan exports in the configured scan folder or approved
    SharePoint/enterprise drop zone.

11. Open the V22.2 standalone workbook in Excel Desktop.

12. Confirm ScanFolder parameter points to the correct folder.

13. Run Data \> Refresh All.

14. Wait for all queries to complete with no errors.

15. Review Assurance Dashboard. All critical validation gates must pass
    before AO distribution.

16. Review Executive Summary for system/ownership, benchmark, scan,
    trend, STIG completion, and data integrity sections.

17. Use Vulnerability POAM and Compliance POAM for active work.

18. Use Current Findings Pivot for platform/scan-type views instead of
    separate platform tabs.

19. Use Compliance Baseline Repository for STIG baseline posture and
    audit decisions.

20. Save the master workbook. Create protected distribution copies for
    AO review as needed.

# 25. V22.2 Acceptance Test Plan

| **Test**                                                                                                   | **Expected result** |
|------------------------------------------------------------------------------------------------------------|---------------------|
| Workbook opens without repair prompt                                                                       | PASS                |
| Visible tabs exactly match V22.2 eight-tab architecture                                                    | PASS                |
| Headers are on row 1 for all operational/source tables unless an explicitly documented header block exists | PASS                |
| Vulnerability POAM schema matches specification                                                            | PASS                |
| Compliance POAM 19/20-column schema matches specification including Plugin Output and Remediation Steps    | PASS                |
| No New Milestone/Update or New Admin Comment/Evidence columns visible                                      | PASS                |
| FindingKey and InstanceKey exact after sanitization                                                        | PASS                |
| Multi-CVE rows explode into one record per CVE                                                             | PASS                |
| CAT parse handles CAT III before CAT II before CAT I                                                       | PASS                |
| Medium compliance maps to MANUAL and remains POA&M eligible                                                | PASS                |
| PASSED compliance excluded from Compliance POAM and included in Baseline Repository                        | PASS                |
| NEW-Open appears only for first-seen keys and promotes to Open next run                                    | PASS                |
| Closed compliance without Justification fails validation                                                   | PASS                |
| Different-scope run does not mass-close unrelated findings                                                 | PASS                |
| Closed vulnerabilities visible through Finding History and Current Findings Pivot filtered to Closed       | PASS                |
| STIG completion calculated by Benchmark/Audit Name + Version                                               | PASS                |
| Executive Summary charts titled and correctly sourced                                                      | PASS                |
| Assurance Dashboard computes validation and run metrics, not hardcoded PASS                                | PASS                |

# 26. Requirements Traceability Matrix

| **ID**        | **Requirement**                                                                | **Category**       | **Verification**           | **Acceptance**                     |
|---------------|--------------------------------------------------------------------------------|--------------------|----------------------------|------------------------------------|
| V22-ARCH-001  | Excel + Power Query is production authority                                    | Architecture       | Workbook and ReadMe        | Pass required for build acceptance |
| V22-ARCH-002  | Eight visible tabs only                                                        | Architecture       | Workbook tab audit         | Pass required for build acceptance |
| V22-PIVOT-001 | Current Findings Pivot replaces platform tabs                                  | Pivot              | Pivot view tests           | Pass required for build acceptance |
| V22-ASR-001   | Assurance absorbs Run Ledger/Validation/Manifest/Trend/Color                   | Assurance          | Assurance sections         | Pass required for build acceptance |
| V22-EXEC-001  | Executive Summary includes ownership, benchmark, scan, trends, STIG completion | Executive          | Visual and data audit      | Pass required for build acceptance |
| V22-KEY-001   | FindingKey parity across pathways                                              | Data model         | Key comparison tests       | Pass required for build acceptance |
| V22-KEY-002   | InstanceKey includes Platform\|Host\|IP\|FindingKey                            | Data model         | Instance duplicate tests   | Pass required for build acceptance |
| V22-KEY-003   | Mandatory CVE explosion                                                        | Data model         | Multi-CVE test file        | Pass required for build acceptance |
| V22-COMP-001  | Compliance POAM uses compact schema                                            | Compliance         | Schema audit               | Pass required for build acceptance |
| V22-COMP-002  | CAT standalone; Severity(Result) paired                                        | Compliance         | Column audit               | Pass required for build acceptance |
| V22-COMP-003  | Plugin Output and Remediation Steps present                                    | Compliance         | Column audit               | Pass required for build acceptance |
| V22-COMP-004  | PASSED preserved in Compliance Baseline Repository                             | Baseline           | Baseline audit             | Pass required for build acceptance |
| V22-STIG-001  | STIG completion by Benchmark + Version                                         | Baseline/Executive | Completion chart/source    | Pass required for build acceptance |
| V22-STAT-001  | NEW-Open lifecycle one-run only                                                | Status             | Two-run test               | Pass required for build acceptance |
| V22-STAT-002  | Closed compliance requires Justification                                       | Status             | Validation gate            | Pass required for build acceptance |
| V22-SLA-001   | DueDate true Excel date                                                        | SLA                | TextDateCount = 0          | Pass required for build acceptance |
| V22-SLA-002   | Reopened uses recurrence anchor                                                | SLA                | Reopen test                | Pass required for build acceptance |
| V22-CLSR-001  | Scope-aware closure                                                            | Closure            | Different-scope test       | Pass required for build acceptance |
| V22-MAN-001   | Milestones & Updates and Admin Comments & Evidence preserved                   | Manual             | History carry-forward test | Pass required for build acceptance |
| V22-VAL-001   | Validation gates computed                                                      | Assurance          | Validation source review   | Pass required for build acceptance |

# 27. Future Solution 2 v00 Roadmap

Solution 2 is not part of V22.2 production testing. V22.2 reserves
architecture for future baseline repositories sourced from ACAS, Nessus,
AWS exports, CloudTrail, AWS Config, SSM Inventory, Security Hub,
Inspector, ECR, firewall exports, CMDB, M365 exports, and other
authoritative technical evidence. Future modules must not change the
V22.2 key, SLA, closure, validation, or baseline decision rules.

| **Future module**            | **Consolidated tab concept**                                                                  | **Evidence sources**                                              |
|------------------------------|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| Asset Baseline Repository    | One tab combining observed asset data, approved baseline fields, delta status, and exceptions | ACAS host inventory, EC2 export, AWS Config, SSM, CMDB            |
| Software Baseline Repository | One tab combining observed software/packages, approved rules, version status, delta status    | ACAS/Nessus plugins, SSM inventory, Inspector, ECR, CMDB          |
| PPS Baseline Repository      | One tab combining ports, protocols, services, approved matrix, delta status                   | ACAS port scans, VPC Flow Logs, security groups, NACLs, firewalls |
| Cloud Baseline Repository    | One tab combining cloud resources, control evidence, approved values, deltas                  | AWS Config, CloudTrail, Security Hub, IAM/S3/EC2 exports          |

# Appendix A - Canonical Python Logic Snippets

def sla_days(severity=None, cat=None):  
if cat:  
return {'CAT I': 30, 'CAT II': 90, 'CAT III': 180}.get(cat)  
s = (severity or '').strip().lower()  
if s in ('critical', 'high'): return 21  
if s == 'medium': return 45  
if s in ('low', 'info'): return 180  
return None  
  
def sla_status(due_date, as_of):  
if not due_date: return 'No Due Date'  
days = (due_date - as_of).days  
if days \< 0: return 'OVERDUE'  
if days \<= 5: return 'Due Soon'  
if days \<= 15: return 'Near Due'  
return 'On Track'  
  
def promote_new_open(carried_manual):  
for fk, row in carried_manual.items():  
if row.get('Status') == 'NEW-Open':  
row\['Status'\] = 'Open'  
  
def completion_group(result, status, justification):  
if result == 'PASSED': return 'Complete - Passed'  
if status == 'Closed' and justification: return 'Complete - Closed with
Justification'  
if status == 'Needs Review' or result == 'UNKNOWN': return 'Open - Needs
Review'  
if result == 'MANUAL': return 'Open - Manual'  
if result == 'FAILED': return 'Open - Failed'  
return 'Open - Needs Review'

# Document Closure

This V22.2 Master Engineering Specification is the merged engineering
baseline. Implementations, workbook templates, Power Query packages, VBA
modules, Python test harnesses, and production procedures shall be
validated against this document. Any future change must update the
requirements traceability matrix and acceptance test plan before
implementation.
