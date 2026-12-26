ACAS POA&M V22.2

**Merged Authoritative Rulebook & Engineering Implementation Guide**

*Supersedes and consolidates V21, V22.1, and V22.2. Where versions
conflict, V22.2 (Frozen Architecture) governs. V21 supplies the detailed
engine steps; V22.1 supplies the schema/lifecycle evolution; both are
retained beneath the V22.2 architecture.*

**Production Authority:** Standalone Excel + Power Query. Python is used
for local validation, build, migration, and regression only. The
rulebook is authoritative; every pathway must produce identical outputs.

**Companion code (shipped alongside):**
ACAS_POAM_PowerQuery_CORRECTED.m, bake_powerquery_into_seed.py,
ACAS_POAM_Persistence.bas.

Contents

0\. Version Reconciliation & Changelog (what V22.2 changes)

This section is the authoritative conflict-resolution record. Each row
states the prior position, the V22.2 decision, and the merged
resolution. All later sections follow these resolutions.

| **Topic**                             | **V21**                                                              | **V22.1 / V22.2 (governs)**                                                 | **Merged resolution**                                                                                                  |
|---------------------------------------|----------------------------------------------------------------------|-----------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------|
| **Production authority**              | Python-first primary                                                 | Excel + Power Query primary; Python = validation/build/migration/regression | Excel + PQ is authoritative; the Python harness must reproduce identical assets                                        |
| **Visible tabs**                      | 12 (incl. Vuln Baseline Repo, Closed Findings, Run Ledger, Explorer) | 8 (V22.2)                                                                   | Use the 8 V22.2 tabs; older tabs are removed or absorbed                                                               |
| **Vulnerability Baseline Repository** | Exists as a tab                                                      | Removed — none in Solution 1                                                | REMOVED. Closed/removed vuln evidence lives in Finding History, trends, and the Run Ledger                             |
| **Run Ledger**                        | Separate/hidden tab                                                  | Absorbed into Assurance Dashboard                                           | Run Ledger is a section of the Assurance Dashboard, not a standalone tab                                               |
| **Explorer tab name**                 | Current Findings Explorer                                            | Current Findings Pivot                                                      | Use “Current Findings Pivot”                                                                                           |
| **Status model**                      | Status + Workflow + Disposition (3 fields)                           | Single Status + Justification                                               | Single Status set + Justification (compliance closures). Workflow values fold into Status; Disposition → Justification |
| **Multi-CVE**                         | Optional (row-per-CVE or list)                                       | Mandatory CVE explosion                                                     | Mandatory: one normalized record per CVE                                                                               |
| **Key sanitization**                  | Not specified                                                        | Mandatory                                                                   | Sanitize every key component (pipe→hyphen, CR/LF/TAB→space, trim, collapse) before keying                              |
| **NEW-Open lifecycle**                | Absent                                                               | NEW-Open → Open next run                                                    | Defined transition step (§9.2)                                                                                         |
| **Reopened SLA**                      | Reopen sets Open/Reopened                                            | RecurrenceStartDate anchor                                                  | DueDate anchor = RecurrenceStartDate when Reopened, else earliest current-cycle FirstObserved                          |
| **Compliance schema**                 | Separate STIG/Rule/CCI columns                                       | Control Reference stacked; Severity (Result) paired; Justification          | Use the V22.2 19-column compliance schema                                                                              |
| **Closure reason field**              | “Disposition”                                                        | “Justification”                                                             | Use “Justification” (same value set + Superseded)                                                                      |
| **Needs Review**                      | Workflow state, no tab                                               | Status value, no tab                                                        | Status = Needs Review, orange row, no separate tab                                                                     |

Carried forward unchanged from V21 because V22.x does not contradict
them: scope-aware closure (instance and finding level), closed-finding
persistence across runs, exclusive Needs Review routing, true Excel
dates, comment stacking newest-on-top, PASSED preserved in the
Compliance Baseline Repository, Medium compliance = MANUAL,
Database-wins platform classification, and the safe
staging→validate→replace write sequence.

0A. Analysis of the source documents

What is missing in detailed steps

V22.2 is a one-page outline and V22.1 is mid-depth; relative to V21 they
omit the operational procedures below. This merged guide restores each
(updated to the V22.2 architecture):

- SLA / Due Date engine — grouped DueDate = MIN(FirstObserved)+SLA,
  date-typing rules, recurrence anchor — thin in V22.1, absent in V22.2.

- Closure / Reopen mechanics — scope-aware scenarios,
  instance-vs-finding closure, reopen precedence — named as a test in
  V22.1, no procedure.

- Status lifecycle — NEW-Open auto-transition timing and a transition
  matrix for the new status set.

- Run Ledger / rollback — bad-run ignore/restore/rollback/rebuild
  operations — V22.2 absorbs the ledger but defines no operations.

- Assurance Dashboard layout — what the absorbed Validation / Manifest /
  Run Ledger / Trend / Color Legend sections actually contain.

- Validation gates — the enumerated gate list and pass criteria.

- Error handling — input/lock/bad-CSV handling and the
  staging→validate→replace sequence.

- Needs Review conditions — the explicit condition→routing table and
  exclusive-routing rule.

- Platform classification — priority order and conflict (Database-wins)
  rules.

- Manual preservation — edit-surface definition and the comment-stacking
  procedure.

- Current Findings Pivot — column set and whether it is a PivotTable or
  filtered table.

What is missing in code

All three documents provide only concept snippets. None ships a complete
implementation. Missing concrete code, now supplied or referenced in the
appendices: full platform classifier; full CAT parser; Result resolver;
group-by-FindingKey aggregation; carry-forward + comment stacking;
scope-aware closure (instance/finding); NEW-Open transition;
CVE-explosion integrated into the pipeline; Completion-Group
computation; validation-gate computation; staging write; the complete
Power Query M; the VBA module; and the PowerShell wrapper. The Python
engine, the consolidated M, and the VBA module are referenced as shipped
companion files.

Gaps and errors (cross-version)

- Vulnerability Baseline Repository contradiction — V21 mandates it;
  V22.1 forbids it. Resolved: removed (V22.2).

- Status-model contradiction — V21’s 3-field model vs V22.x single
  Status + Justification. Resolved to single Status + Justification;
  “Technical Dependency” is a Justification, not a Status.

- Filename version drift — V21 references \*\_v21\*; V22.1 references
  Run-ProcessScans_v22_1.ps1. Resolved: standardize on \_v22_2.

- Closed-vuln visibility gap — With no Vuln Baseline Repo, V22.x never
  states where closed vulnerabilities are seen. Resolved: Finding
  History + Current Findings Pivot filtered to Status=Closed.

- NEW-Open mechanism gap — “auto-transitions next run” is asserted but
  not specified. Resolved: explicit pre-pass (§9.2).

- Scope-aware closure in PQ — PQ cannot easily do scope-aware closure
  without scope metadata. Resolved: scan-archive + ScanScope tags (§11).

- CAT delimiter coverage — V21 lists the colon form only for CAT I.
  Resolved: all delimiters (#, \|, :, space) for all three, tested
  III→II→I.

Improvements applied

Ship complete code (not concepts); define the Assurance Dashboard layout
concretely; define the NEW-Open pre-pass; specify closed-vuln
visibility; update the state-transition matrix to the V22.x status set;
specify ScanScope derivation for scope-aware closure across pathways;
specify Control Reference stacking and Severity (Result) pairing
formats; compute the Compliance Completion Group; and keep a changelog
(this Part 0).

1\. Frozen Architecture & Production Authority

V22.2 freezes the architecture. The Standalone Excel + Power Query
workbook is the production system of record. Python performs local
validation, build, migration, and regression testing and must generate
identical assets, tables, schemas, keys, statuses, baseline structures,
and metrics. VBA and Apps Script are optional, risk-accepted
enhancements and must never be required. The rulebook — not any single
implementation — is authoritative.

| **Pathway**                        | **Production role**                         | **Requirement**                                                             |
|------------------------------------|---------------------------------------------|-----------------------------------------------------------------------------|
| **Standalone Excel + Power Query** | Primary production                          | Implements all rules; generates the operational workbook and baseline views |
| **Python toolkit**                 | Validation / build / migration / regression | Reproduces identical assets; validates before production testing            |
| **VBA macros**                     | Optional enhancement                        | Refresh/stacking/snapshots/formatting; not required; risk-accepted          |
| **Apps Script**                    | Optional convenience                        | Google Sheets smoke tests only; not authoritative                           |
| **M365 / Database / AWS**          | Future (Solution 2)                         | Same keys/SLA/closure/baseline/ledger rules apply                           |

Engineering objectives (invariant across versions): no silent file drops
or row loss; no analyst-entered data loss on refresh/rerun; one
FindingKey/InstanceKey contract across pathways; all dates stored as
true dates; scope-aware closure; PASSED compliance preserved in the
baseline; closed findings persist across runs; Run Ledger supports
bad-run ignore, rollback, and rebuild; and the layout is optimized for
ISSM/AO review.

2\. Workbook Architecture (8 visible tabs)

| **Tab**                            | **Role**                                                                            | **Notes**                                                    |
|------------------------------------|-------------------------------------------------------------------------------------|--------------------------------------------------------------|
| **Executive Summary**              | Leadership KPIs, charts, trends, ownership, completion                              | Sources live tables/computed ranges only; never hardcoded    |
| **Vulnerability POAM**             | Active vulnerability work items (Status ≠ Closed)                                   | Lean tracker; no vuln baseline repo                          |
| **Compliance POAM**                | Active FAILED/MANUAL compliance items (Status ≠ Closed)                             | 19-column V22.2 schema; PASSED excluded                      |
| **Current Findings Pivot**         | Filterable/sortable cross-cut of current findings                                   | Replaces all platform-specific tabs                          |
| **Compliance Baseline Repository** | PASSED/FAILED/MANUAL + closed decisions + STIG audit completion                     | Environment baseline; Status=Closed/PASSED routed here       |
| **Finding History**                | One row per host/IP/finding instance per run                                        | Evidence layer; closed-vuln visibility; trend/closure source |
| **Assurance Dashboard**            | Validation, Ingest Manifest, Run Ledger, Import/Trend History, Color Legend, health | Absorbs the former separate governance tabs                  |
| **ReadMe**                         | Usage guidance and rule summary                                                     | States edit surface and key rules                            |

**Removed vs V21:** Vulnerability Baseline Repository, separate Closed
Findings tab, separate Run Ledger tab, and per-platform tabs. Closed
vulnerabilities are seen in Finding History and the Current Findings
Pivot filtered to Status = Closed. Closed compliance controls remain in
the Compliance Baseline Repository.

3\. Authoritative Data Model

| **Layer**               | **Granularity**                                | **Key**                  | **Location**                    | **Retention**                                        |
|-------------------------|------------------------------------------------|--------------------------|---------------------------------|------------------------------------------------------|
| **Finding History**     | One host/IP/finding instance per run           | RunID + InstanceKey      | Finding History                 | Never delete; bad runs marked Ignored via Run Ledger |
| **Active POAM**         | One actionable FindingKey                      | FindingKey               | Vulnerability / Compliance POAM | Active/open items only (filtered Status ≠ Closed)    |
| **Compliance Baseline** | One control observation (incl. PASSED, closed) | FindingKey / InstanceKey | Compliance Baseline Repository  | Never delete except retention policy                 |
| **Run Ledger**          | One processing run                             | RunID                    | Assurance Dashboard section     | Never delete; status controls inclusion              |

Relationship: Run Ledger (RunID) → Finding History (RunID + InstanceKey)
→ {Current Findings Pivot (view), Vulnerability POAM (active VUL keys),
Compliance POAM (active COMP keys), Compliance Baseline Repository
(FAILED/MANUAL/PASSED)}.

4\. Keys, Sanitization & CVE Explosion

FindingKey and InstanceKey are immutable processing contracts. If any
pathway produces different keys, carry-forward, closure, history, and
baseline reporting break. Every component is sanitized before keying.

| **Object**                      | **Formula**                         | **Example**                                                   |
|---------------------------------|-------------------------------------|---------------------------------------------------------------|
| **Vulnerability FindingKey**    | VUL\|Platform\|PluginID\|CVE        | VUL\|Windows\|26917\|CVE-2020-26917                           |
| **Vuln FindingKey (CVE blank)** | VUL\|Platform\|PluginID\|PluginName | VUL\|RHEL\|12345\|Unsupported Package Detected                |
| **Compliance FindingKey**       | COMP\|Platform\|STIGID\|RuleID\|CAT | COMP\|Database\|SQL6-D0-004500\|SV-213902_rule\|CAT II        |
| **InstanceKey**                 | Platform\|Host\|IP\|FindingKey      | Windows\|WIN01\|10.0.0.1\|VUL\|Windows\|26917\|CVE-2020-26917 |

**Mandatory CVE explosion:** one scanner row listing multiple CVEs is
exploded into one normalized record per CVE before keying, enabling
granular closure and reporting. After explosion, de-duplicate identical
InstanceKeys.

**Collision & host/IP handling (from V21):** conflicting
PluginName/STIGID/RuleID/CAT/platform under one FindingKey is flagged on
the Assurance Dashboard (and, when severe, Status = Needs Review) —
never silently merged. InstanceKey includes both Host and IP so one
host’s remediation never closes another; renames/IP changes are new
instances unless a CMDB identity map is added.

Code — sanitization & CVE explosion (Python; M equivalent in Appendix B)

def clean_key_component(value):

s = str(value or '').replace('\|','-').replace('\r',' ').replace('\n','
').replace('\t',' ')

return re.sub(r'\s+',' ', s).strip()

def split_cves(raw):

cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(raw or '').upper())

return cves or \[''\] \# one record per CVE; \[''\] keeps the row when
no CVE

5\. Platform Classification

Classification inspects multiple fields in priority order. Database is
first-class and must not be overridden by Windows-looking hostnames
(e.g., WIN-SQL01) when plugin family, STIGID, or rule evidence indicates
Database.

| **Priority** | **Evidence**                | **Reason**                                                        |
|--------------|-----------------------------|-------------------------------------------------------------------|
| **1**        | Plugin Family               | Most reliable (Databases, Windows, Red Hat Local Security Checks) |
| **2**        | STIGID / RuleID             | SQL6, O19C, RHEL, WN22 patterns indicate platform                 |
| **3**        | Plugin Name / Synopsis      | Oracle, SQL Server, RHEL, Windows, Apache, Cisco, etc.            |
| **4**        | Description / Plugin Output | Fallback                                                          |
| **5**        | Source filename             | ACAS_Database_Compliance, RHEL_Vulnerability, etc.                |
| **6**        | Hostname / DNS              | Lowest — hostnames can mislead                                    |

Platforms and indicators: Database (Plugin Family=Databases;
SQL/Oracle/MySQL/PostgreSQL/DB2; SQL6/O19C STIG IDs) — wins over Windows
on conflict; Windows (WN STIG IDs, Windows family/name); RHEL (RHEL/Red
Hat/Linux/RHSA/yum/dnf); Container/Registry (Docker, Kubernetes, image
digest, ECR); Application (Apache, Tomcat, middleware); Cloud (AWS,
Azure, GCP, IAM, S3, EC2); Network (Cisco, switch, router, firewall).

6\. Vulnerability Processing

The Vulnerability POAM is a lean active tracker. No Vulnerability
Baseline Repository exists; closed/removed vulnerability evidence is
retained in Finding History, trends, and the Run Ledger. Input aliases
are mapped (Plugin/Plugin ID→PluginID; Plugin
Name/Name/Synopsis→PluginName; Severity/Risk→Severity; CVE/CVEs→CVE;
Host/Host ID/DNS Name/NetBIOS→Host; IP Address/IP→IP; First
Discovered/First Observed/First Seen→FirstObserved; Last Observed/Last
Seen→LastObserved; Plugin Output/Output→PluginOutput; Solution/Steps to
Remediate/Fix→RemediationSteps).

Inclusion: rows with a CVE or a vulnerability plugin type are
candidates; rows missing Host, IP, PluginID, Severity, or FirstObserved
route exclusively to Needs Review; valid rows enter Finding History;
active (Status ≠ Closed) rows appear in the Vulnerability POAM.
Recurrence: a finding that disappears and later reappears sets Status =
Open with the Reopened indicator unless the analyst already reopened it;
recurrence count and prior closure dates are retained and surfaced on
the Assurance Dashboard.

7\. Compliance / SCAP / STIG Processing

7.1 Cross Reference parsing (CAT order mandatory)

CAT and identifiers are parsed from Cross References and Plugin Output.
CAT parse order is mandatory CAT III → CAT II → CAT I (because “CAT I”
is a substring of the others). All delimiters are supported: “CAT \#II”,
“CAT\|II”, “CAT:II”, “CAT II”.

| **Element** | **Accepted patterns**                                     | **Output**                         |
|-------------|-----------------------------------------------------------|------------------------------------|
| **CAT**     | CAT \#I/II/III, CAT\|I/II/III, CAT:I/II/III, CAT I/II/III | CAT I / CAT II / CAT III / Unknown |
| **CCI**     | CCI \#CCI-000366, CCI: CCI-000366, CCI\|CCI-000366        | CCI-000366                         |
| **STIGID**  | STIG-ID \#WN22-SO-000005, STIG-ID: SQL6-D0-004500         | WN22-SO-000005                     |
| **RuleID**  | Rule-ID \#SV-254300_rule                                  | SV-254300_rule                     |
| **VulnID**  | Vuln-ID \#V-254300                                        | V-254300                           |

7.2 Result logic

| **Signal**                                             | **Result** | **Compliance POAM?** | **Baseline?**               |
|--------------------------------------------------------|------------|----------------------|-----------------------------|
| **Plugin Output “Result: FAILED” or Severity High**    | FAILED     | Yes                  | Yes                         |
| **Plugin Output “Result: WARNING” or Severity Medium** | MANUAL     | Yes                  | Yes                         |
| **Plugin Output “Result: PASSED” or Severity Low**     | PASSED     | No                   | Yes                         |
| **Unknown**                                            | UNKNOWN    | Needs Review         | Needs Review until resolved |

Medium compliance rows are manual checks/warnings: POA&M-eligible as
MANUAL, carry analyst notes forward by FindingKey, and must never be
discarded or treated as PASSED.

7.3 Compliance Baseline Repository

Not a POA&M tab — the authoritative environment baseline. It contains
every control observation (PASSED, FAILED, MANUAL, Accepted Risk, False
Positive, Not Applicable, Remediated) and supports STIG audit completion
per Benchmark/Audit Name and Version. Required fields: Benchmark/Audit
Name, Benchmark Version, ACAS Policy Name, Scan Type/Policy, Audit File,
Audit Date (true date), Platform, Host (IP), Plugin ID, Synopsis,
Control Reference (STIG/Rule/CCI stacked), CAT (standalone), Severity
(Result) paired, Status, Justification, Completion Group, FindingKey
(hidden).

**Completion Group values:** Complete - Passed; Complete - Closed with
Justification; Open - Failed; Open - Manual; Open - Needs Review.
Completion % per Benchmark/Version feeds the Executive Summary STIG
Completion section.

8\. SLA, Due Date & Recurrence Engine

| **Type**             | **SLA days**                                          |
|----------------------|-------------------------------------------------------|
| Vuln Critical / High | 21                                                    |
| Vuln Medium          | 45                                                    |
| Vuln Low / Info      | 180                                                   |
| Compliance CAT I     | 30                                                    |
| Compliance CAT II    | 90                                                    |
| Compliance CAT III   | 180                                                   |
| Unknown CAT          | No Due Date — route to Needs Review (no CAT fallback) |

DueDate is computed at the grouped FindingKey level from the earliest
FirstObserved among active instances in the current recurrence cycle,
plus SLA days. Do not use LastObserved, scan date, workbook creation
date, or the latest host's FirstObserved. A newly reopened finding must
not be instantly overdue: when Status = Reopened, the anchor is
RecurrenceStartDate (the first observed date after the prior Closed
state).

Date typing (all true Excel dates, yyyy-mm-dd): Due Date, Target
Completion, Actual Completion (required for closed), Last Modified
(date/time), FirstObserved, LastObserved. No text dates anywhere.

Code — due date with recurrence anchor; Excel formula equivalents

def due_date(first_observed, recurrence_start, status, sla_days):

anchor = recurrence_start if status == 'Reopened' and recurrence_start
else first_observed

return anchor + timedelta(days=sla_days) if anchor and sla_days else
None

\# Excel structured-table equivalents:

\# Due Date =IF(OR(\[@\[Earliest
FirstObserved\]\]="",\[@SLADays\]=""),"",\[@\[Earliest
FirstObserved\]\]+\[@SLADays\])

\# SLAStatus =IF(\[@\[Due Date\]\]="","No Due Date",IF(\[@\[Due
Date\]\]\<TODAY(),"OVERDUE",

\# IF(\[@\[Due Date\]\]-TODAY()\<=5,"Due Soon",IF(\[@\[Due
Date\]\]-TODAY()\<=15,"Near Due","On Track"))))

9\. Status Lifecycle, Justification & Transitions

V22.x uses a single Status field plus a Justification field for
compliance closures (replacing V21’s Status/Workflow/Disposition split).

| **Status**             | **Meaning**                                                                            | **Formatting**                                    |
|------------------------|----------------------------------------------------------------------------------------|---------------------------------------------------|
| **NEW-Open**           | FindingKey never previously observed; auto-transitions to Open next run unless changed | Open fill; yellow font                            |
| **Open**               | Known active deficiency                                                                | Open fill/font (red)                              |
| **In Progress**        | Remediation/review underway                                                            | Blue (5B9BD5)                                     |
| **Pending Validation** | Believed addressed, awaiting validation                                                | Amber (FFC000)                                    |
| **Reopened**           | Previously closed/absent finding returned                                              | Dark red (C00000)                                 |
| **Needs Review**       | Data/logic/classification issue                                                        | Entire row orange (ED7D31) except dedicated cells |
| **Closed**             | No longer active; compliance requires Justification                                    | Gray (808080)                                     |

**Justification (required when Status = Closed for compliance):**
Remediated, Accepted Risk, False Positive, Not Applicable, Superseded,
Technical Dependency.

9.1 State transition matrix

| **From**               | **To**                             | **Allowed?** | **Required action**                                                  |
|------------------------|------------------------------------|--------------|----------------------------------------------------------------------|
| **NEW-Open**           | Open                               | Yes (auto)   | Engine pre-pass on next run (§9.2)                                   |
| **Open**               | In Progress                        | Yes          | Analyst begins remediation                                           |
| **In Progress**        | Pending Validation                 | Yes          | Believed complete                                                    |
| **Pending Validation** | Closed                             | Yes          | Validated absent or confirmed; set Justification + Actual Completion |
| **Closed**             | Reopened                           | Yes          | Finding reappears or analyst reopens                                 |
| **Needs Review**       | Open / In Progress                 | Yes          | Analyst resolves data issue                                          |
| **Closed**             | Open / Pending Validation directly | No           | Must go through Reopened first                                       |

9.2 NEW-Open transition pre-pass (the mechanism V22.x asserts but did
not define)

At the start of each run, before assigning NEW-Open to genuinely new
keys, the engine promotes any carried row whose Status is NEW-Open to
Open (unless the analyst manually changed it). Then a FindingKey absent
from all prior runs and prior manual state is assigned NEW-Open. This
guarantees NEW-Open marks exactly one run.

def promote_new_open(carried_manual): \# run FIRST, on prior state

for fk, m in carried_manual.items():

if (m.get('Status') or '') == 'NEW-Open':

m\['Status'\] = 'Open'

def assign_new_open(finding_key, ever_seen_keys, carried_manual):

if finding_key not in ever_seen_keys and finding_key not in
carried_manual:

return 'NEW-Open'

return None

10\. Active POAM Schemas

10.1 Vulnerability POAM

Columns: POAM ID, Plugin ID, Plugin Name, CVE (exploded), Severity,
Plugin Output, Remediation Steps, Host (IP) stacked, Status, Assigned
To, Due Date, SLA Status, Target Completion, Actual Completion, Last
Modified, Milestones & Updates (newest on top), Admin Comments &
Evidence, FindingKey (hidden). Distinct host counts belong in the
Pivot/Dashboard, not the POAM.

10.2 Compliance POAM (V22.2 19-column schema)

| **Column**                                            | **Purpose**                                                                     |
|-------------------------------------------------------|---------------------------------------------------------------------------------|
| POAM ID                                               | Generated identifier                                                            |
| Plugin ID                                             | ACAS/Nessus traceability                                                        |
| Synopsis                                              | Human-readable control/plugin title                                             |
| Control Reference                                     | STIG ID, Rule ID, CCI stacked (multiline)                                       |
| CAT                                                   | CAT I / II / III / Unknown (standalone)                                         |
| Severity (Result)                                     | Paired, e.g. High (FAILED), Medium (MANUAL), Low (PASSED)                       |
| Plugin Output                                         | Raw scanner evidence (not the Result)                                           |
| Remediation Steps                                     | Fix text                                                                        |
| Host (IP)                                             | Stacked host/IP evidence                                                        |
| Status                                                | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed |
| Justification                                         | Required when Status = Closed                                                   |
| Assigned To                                           | Owner                                                                           |
| Due Date                                              | True Excel date                                                                 |
| SLA Status                                            | Due posture                                                                     |
| Target Completion / Actual Completion / Last Modified | True dates                                                                      |
| Milestones & Updates / Admin Comments & Evidence      | Manual history; newest on top                                                   |
| FindingKey                                            | Hidden support key                                                              |

Default active-POAM sort: Status (Open first) → lifecycle (Needs Review,
Reopened, Pending Validation, In Progress) → Severity or CAT → SLAStatus
(OVERDUE, Due Soon, Near Due, On Track, No Due Date) → Due Date
ascending → Platform → FindingKey.

11\. Query-Driven Routing & Closure / Reopen Engine

Production Excel prefers query-driven routing, not physical row
movement. The Active Compliance POAM is a filtered view where Status ≠
Closed; the Compliance Baseline Repository is the view where Status =
Closed or PASSED baseline applies. VBA/Apps Script live teleporting is
optional and risk-accepted (it can conflict with Power Query refresh and
duplicate rows).

11.1 Scope-aware closure

Never close a finding merely because it is absent from a run that did
not include its platform, source type, audit-file family, or scan scope.
Closure is allowed only when the current run explicitly covers the same
scope.

| **Scenario**                                                         | **Close?** | **Reason**                             |
|----------------------------------------------------------------------|------------|----------------------------------------|
| **Current run Database only; prior Windows finding absent**          | No         | Windows not in scope                   |
| **Current run RHEL vuln scan; prior RHEL vuln absent**               | Yes        | Same platform + source type scanned    |
| **Current run Database compliance only; prior Database vuln absent** | No         | Same platform but not same source type |
| **Current run full environment; prior finding absent**               | Yes        | Full scope confirms absence            |

Instance-level: when an InstanceKey disappears from a valid current
scope it is a remediation candidate, but the FindingKey stays active if
other host/IP instances remain. Finding-level: a FindingKey closes only
when all its active instances are absent from a valid scope. Closed
findings persist across all future runs until retention purge. Reopen
precedence: a manual Reopened row stays in the active POAM even if not
observed this run. ScanScope is derived from the platforms/source
types/audit families present in the valid current evidence (and may be
overridden with -ClosureScope); the no-code path derives it from
scan-archive folder tags.

12\. Needs Review Engine

Needs Review is a Status value with whole-row orange formatting (except
dedicated cells), not a tab. Routing is exclusive: a malformed source
row routed to Needs Review is NOT also counted in Finding History or the
baseline until resolved.

| **Condition**                        | **Routing**           | **Fix**                                                 |
|--------------------------------------|-----------------------|---------------------------------------------------------|
| **Missing Host / IP / PluginID**     | Status = Needs Review | Correct source export or provide mapping                |
| **Missing FirstObserved / bad date** | Status = Needs Review | Fix date source or apply approved fallback              |
| **Compliance missing CAT**           | Status = Needs Review | Do NOT default to CAT II; parse or assign with evidence |
| **Compliance missing STIGID/RuleID** | Status = Needs Review | Correct Cross References or map control ID              |
| **Unknown SourceType**               | Status = Needs Review | Classify as Vulnerability or Compliance                 |

13\. Manual Data Preservation

The POAM tabs are the analyst edit surface. Hidden persistence tables
may exist for Power Query/VBA compatibility, but users are not
instructed to edit them directly. Carried-forward fields by FindingKey:
Assigned To, Status, Justification, Assigned To, Target/Actual
Completion (true dates), Milestones & Updates, Admin Comments &
Evidence, and Last Modified. “New Milestone/Update” and “New Admin
Comment/Evidence” are staging fields committed then cleared.

**Comment stacking (newest on top):** if New Admin Comment/Evidence is
not blank, set Admin Comments/Evidence = “\[YYYY-MM-DD USER\]” + new +
blank line + existing; clear the New field; set Last Modified = now.

def timestamp_stack(new_value, old_value, run_date, user):

new_value = (new_value or '').strip()

if not new_value: return old_value or ''

entry = f'\[{run_date.isoformat()} {user}\]\n{new_value}'

return entry + '\n\n' + old_value if (old_value or '').strip() else
entry

14\. Run Ledger, Bad-Run Recovery & Rollback (Assurance Dashboard
section)

Runs are never physically deleted; they carry a status and are
included/excluded via rebuild logic. Columns: RunID, RunDate,
CurrentRunScanDate (max LastObserved → filename date → file mtime →
execution date fallback), InputFiles, FileHashes, ScanScope,
RowsImported, RowsGrouped, RowsPassed, RowsNeedsReview, RowsClosed,
Status (Active / Ignored / Failed / Superseded / Rollback Point).

| **Operation**   | **Behavior**                                                              |
|-----------------|---------------------------------------------------------------------------|
| Dry Run         | Parse, validate, report; do not replace the final workbook                |
| No Closure      | Ingest without automatic closure (partial scans)                          |
| Ignore Run      | Mark a bad run Ignored and rebuild current state without it               |
| Restore Run     | Re-enable an ignored run and rebuild                                      |
| Rollback To Run | Build the workbook as of a selected RunID                                 |
| Rebuild History | Recompute current state from all non-ignored runs + preserved manual data |

15\. Executive Summary Requirements

The Executive Summary sources live tables/computed ranges only (never
hardcoded). Required sections (V22.2), with content (V22.1):

| **Section**                          | **Required content**                                                                                                                                             |
|--------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| System / Ownership Header            | System Name, Acronym, Package, Environment, Classification, Mission/System/Information Owner, ISSM, ISSO, AO, Reporting Period, Generated Date, Workbook Version |
| Benchmark & Scan Info                | Benchmark/Audit Name, Version, Audit Date, Assessment Type, ACAS Policy Name, Scan Type/Policy, Repository, Scan Window                                          |
| KPI Cards                            | Open Vulns, Open Compliance, NEW-Open, Overdue, Closed This Run, Needs Review                                                                                    |
| Run Delta                            | Net change vs prior run (opened/closed)                                                                                                                          |
| Risk Posture / SLA Health            | Vulnerability and compliance posture; due posture                                                                                                                |
| Trends                               | Open findings and overdue by run                                                                                                                                 |
| Platform Ranking / Ownership / Aging | Platform risk, owner workload, age from earliest FirstObserved                                                                                                   |
| STIG Completion                      | Completion % per Benchmark/Audit Name + Version                                                                                                                  |
| Compliance Decisions                 | Decision summary (Justifications)                                                                                                                                |
| Data Integrity / Run Governance      | Validation summary; RunID, rows imported/quarantined/opened/closed, net change, run status (bottom)                                                              |

Charts (all titled, correct single/typed sources): Severity, CAT,
Status, SLA Health, Platform Risk, Ownership, Aging, Top Findings,
Compliance Decision Summary, STIG Completion. Overdue-by-Platform is one
series (Platform + OverdueCount). Trend plots only FindingRows and
OVERDUE by RunID. PASSED appears in baseline charts only, never POAM
charts.

16\. Assurance Dashboard (absorbed governance)

The Assurance Dashboard consolidates what were separate tabs. It must
compute values from workbook tables — never display hardcoded PASS
values. Sections:

- Validation gates — the computed gate table of §19 with PASS/FAIL
  derived from counts.

- Ingest Manifest — per-file rows in / grouped / passed / needs-review /
  reconciled with a TOTAL row that must reconcile.

- Run Ledger — the table of §14 with run statuses.

- Import History & Trend History — per-run snapshot rows (RunID, counts,
  OVERDUE, Overall Trend) that drive the trend chart.

- Color Legend — the Option A palette of §18.

- Health checks — collisions, recurrence, duplicate-file detection,
  closure-scope confirmations.

17\. Current Findings Pivot

Replaces all platform-specific tabs with one filterable/sortable
surface. Implement as a native Excel PivotTable (or a structured
filtered table where PivotTables are unavailable) sourced from a flat
current-findings table derived from Finding History (latest active
state). Default columns: SourceType, Platform, Status, Justification,
Severity, CAT, SLAStatus, Due Date (sort ascending), FindingKey,
Hosts/IPs, Distinct Host Count. Filtering Platform reproduces the former
per-platform tabs; filtering Status = Closed surfaces closed
vulnerabilities (which have no dedicated repository).

18\. Visual Standards (Option A palette)

Apply solid cell fills for generated values and conditional formatting
for future manual edits. The entire row is orange when Status = Needs
Review, except cells with dedicated coloring.

| **Group**         | **Value → fill (font)**                                                                                                                                             | **—**       |
|-------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------|
| **Severity**      | Critical 800000(w), High FF0000(w), Medium FFC000(k), Low 00B050(w), Info 808080(w)                                                                                 | Vuln risk   |
| **CAT**           | CAT I FF0000(w), CAT II FFC000(k), CAT III 00B050(w), Unknown 808080(w)                                                                                             | Compliance  |
| **SLAStatus**     | OVERDUE FF0000(w), Due Soon 800000(w), Near Due FFC000(k), On Track 00B050(w), No Due Date 808080(w)                                                                | Due posture |
| **Status**        | Open FF0000(w), In Progress 5B9BD5(w), Pending Validation FFC000(k), Reopened C00000(w), Closed 808080(w), Needs Review ED7D31(w), NEW-Open=Open fill + yellow font | Lifecycle   |
| **Justification** | Accepted Risk 7030A0(w), False Positive A64D79(w), Not Applicable BFBFBF(k), Remediated 808080(w), Superseded/Technical Dependency per policy                       | Closure     |

19\. Validation Gates

| **Gate**                         | **Requirement**                              | **Rationale**                                |
|----------------------------------|----------------------------------------------|----------------------------------------------|
| **FormulaErrorCount**            | 0                                            | No \#REF!/#DIV-0/#VALUE!/#NAME?/#N/A         |
| **DuplicateFindingKeyCount**     | 0 in active POAMs                            | Grouping defect indicator                    |
| **DuplicateInstanceKeyCount**    | 0 per RunID                                  | Duplicate file ingestion indicator           |
| **TextDateCount**                | 0                                            | Date columns must be true dates              |
| **MissingDueDateCount**          | 0 except approved Unknown CAT / Needs Review | Unknown CAT must be Needs Review             |
| **UntitledChartCount**           | 0                                            | Every executive chart titled                 |
| **DropdownMissingCount**         | 0 required columns                           | Status/Justification/Severity/CAT/SLAStatus  |
| **TabColorMissingCount**         | 0 visible required tabs                      | Tabs colored by function                     |
| **ClosureScopeViolations**       | 0                                            | No closures outside current scan scope       |
| **JustificationMissingOnClosed** | 0                                            | Closed compliance must carry a Justification |

Acceptance tests (merged): workbook builds (headers row 1, no repair
prompt); compliance schema matches; Plugin Output + Remediation Steps
present in both POAMs; baseline shows PASSED/FAILED/MANUAL with
Completion Groups; STIG completion % per benchmark; NEW-Open lifecycle;
Justification enforcement; scope-aware closure (different-scope run does
not mass-close); InstanceKey exact after sanitization; all dates true
dates; charts titled and correctly sourced; second run preserves manual
edits and stacks comments newest-on-top; closed findings persist into a
third run; bad run can be ignored and history rebuilt.

20\. Error Handling & Overwrite Protection

| **Condition**        | **Behavior**                                                         |
|----------------------|----------------------------------------------------------------------|
| Missing input folder | Abort with a human-readable error; do not create an empty workbook   |
| Empty input folder   | Abort unless Dry Run                                                 |
| Bad CSV              | Route file/rows to the Assurance error report; do not crash silently |
| Duplicate files      | Detect by hash; mark on Run Ledger / Assurance Dashboard             |
| Locked workbook      | Abort; preserve staging; tell the user to close Excel                |
| Missing openpyxl     | PowerShell wrapper halts and instructs install                       |
| Schema drift         | Alias fallback; if required fields cannot map, route to Needs Review |
| Final overwrite      | Always save staging, verify, then replace the final file             |

Safe write sequence: (1) build in memory; (2) save
OutDir\\staging\\RunID\>.staging.xlsx; (3) reopen staging to verify
structure; (4) run validation gates; (5) on pass, replace the final
output; (6) on fail, preserve staging and abort with findings.

21\. Method-Agnostic Parity

| **Capability**          | **Excel+PQ (primary)**                 | **Python (harness)**  | **VBA (optional)** | **M365/AWS (future)** |
|-------------------------|----------------------------------------|-----------------------|--------------------|-----------------------|
| **Grouped POAM**        | Full                                   | Full                  | Full               | Full                  |
| **FindingKey parity**   | Authoritative                          | Must match            | Must not modify    | Must match            |
| **Compliance Baseline** | Query views                            | Full                  | Append/commit      | Native tables/lists   |
| **Manual persistence**  | Analyst edits POAM; join hidden stores | Reads/writes workbook | Commit macros      | Native persistence    |
| **Closure engine**      | Derived from archive + scope tags      | Full scope-aware      | Can assist         | Full workflow         |
| **Run rollback**        | Archive/ledger based                   | Run Ledger            | Macro support      | Native status flags   |

Appendix A — Python implementation (control flow + key engines)

The production engine may be organized differently but must preserve
this control flow, conservation rules, and error handling. The full
reference engine is shipped as a companion .py; the core flow and the
persistence/closure engines are below.

def process_run(args):

preflight(args) \# dirs, locks, openpyxl, options

prior = load_prior_workbook(args.history_book) \# finding history,
manual, baselines, ledger, closed

promote_new_open(prior.manual) \# NEW-Open -\> Open before assigning new

run = create_run_ledger_entry(args)

raw = read_inputs(args.input_dir) \# SourceFile, RowNumber, FileHash,
dup detect

valid, review = \[\], \[\]

for r in raw:

rec = normalize(r) \# alias map, classify, platform/CAT/IDs, CVE
explode, keys

if rec.needs_review_reason:

review.append(rec); continue \# EXCLUSIVE routing (not also counted)

valid.append(rec)

scope = derive_scan_scope(valid, args)

grouped = group_findings(valid) \# by FindingKey; earliest
FirstObserved; hosts/IPs

baselines = update_baselines(prior.baselines, valid, scope, run) \#
never delete prior rows

active = build_active_poam(grouped, prior.manual, baselines) \#
carry-forward + stacking

closed = closure_engine(prior, valid, scope, args) \# scope-aware
instance+finding

active = apply_reopen_precedence(active, prior.manual) \# manual reopen
wins

assurance = compute_validation(active, baselines, closed, review, run)
\# real counts

wb = render_workbook(active, baselines, closed, assurance, run) \#
tabs/charts/formatting/dropdowns

save_staging_validate_replace(wb, args.out_path) \# staging -\> gates
-\> replace/abort

Scope-aware closure with closed-row retention

def closure_engine(prior, valid, scope, args):

if args.no_closure: return list(prior.closed) \# carry prior closed
unchanged

current = {(v.finding_key, v.instance_key) for v in valid}

current_keys = {v.finding_key for v in valid}

closed = \[\]

for fk, insts in prior.active_instances.items(): \# only findings active
in prior

if not in_scope(insts, scope): continue \# do NOT close out-of-scope

if all((fk, ik) not in current for ik in insts): \# every instance
absent in-scope

m = prior.manual.get(fk, {})

if (m.get('Status') or '') in ('Accepted Risk','Not Applicable','False
Positive','Closed'): continue

closed.append(close_row(fk, m, run_date=args.run_date,

reason='Not Observed In Current Scope'))

\# RETAIN previously-closed findings still absent (do not drop after one
run)

seen = {x\['FindingKey'\] for x in closed}

for x in prior.closed:

if x\['FindingKey'\] not in current_keys and x\['FindingKey'\] not in
seen:

closed.append(x)

return closed

Required modules (behavior contract): preflight, read_inputs, normalize
(exclusive Needs Review routing), group_findings, update_baselines
(never delete; compute Completion Group), apply_manual (visible POAM
edits win), closure_engine (no out-of-scope closure), run_ledger_update,
rollback_engine (never physically delete), compute_validation (actual
counts), render_workbook / save_staging_validate_replace (preserve
staging on failure).

Appendix B — Power Query M (parity)

Power Query must match the Python logic exactly. Mandatory
functions/queries: fxField (alias-safe access), fxDate (text/date →
nullable date; invalid → Needs Review), fxClean (sanitize), fxCAT (CAT
III→II→I), fxPlatform (Database wins). qry_RawScans loads all CSVs with
Table.Combine (never first-file column expansion);
qry_NormalizedFindings builds identical keys after CVE explosion;
qry_ActiveCompliancePOAM = FAILED/MANUAL only; qry_ComplianceBaseline =
FAILED/MANUAL/PASSED; qry_AssuranceDashboard computes counts from
tables. The consolidated query set is shipped as
ACAS_POAM_PowerQuery_CORRECTED.m.

// sanitize before keying

fxClean = (v as any) as text =\>

Text.Trim(Text.Replace(Text.Replace(Text.Replace(Text.From(v ??
""),"\|","-"),"#(lf)"," "),"#(tab)"," "));

// keys after CVE explosion (one row per CVE)

VUL = "VUL\|" & \[Platform\] & "\|" & \[PluginID\] & "\|" & (if \[CVE\]
\<\> "" then \[CVE\] else \[PluginName\])

COMP = "COMP\|" & \[Platform\] & "\|" & \[STIGID\] & "\|" & \[RuleID\] &
"\|" & \[CAT\]

// raw ingest must be schema-safe

Combined = Table.Combine(WithTables\[T\]) // NOT
Table.ColumnNames(FirstFile)

// query-driven routing (no physical row movement)

ActiveCompliance = Table.SelectRows(Master, each \[Status\] \<\>
"Closed" and (\[Result\]="FAILED" or \[Result\]="MANUAL")),

ComplianceBaseline = Table.SelectRows(Master, each \[Result\]="PASSED"
or \[Result\]="FAILED" or \[Result\]="MANUAL" or \[Status\]="Closed")

Appendix C — VBA (optional, macro-enabled only)

VBA must not change FindingKey/InstanceKey logic; it only assists
persistence/formatting/refresh, and a macro-free workbook must remain
available for restricted domains. The module is shipped as
ACAS_POAM_Persistence.bas with: Btn_RefreshAndStamp,
Btn_AppendTrendSnapshot (RunID required), Btn_CommitManualNotes
(commit + stack newest-on-top; upsert hidden store by FindingKey),
Btn_ApplyFormatting (exact Option A palette), Btn_ValidateWorkbook
(actual counts), Btn_PrepareForAOReview (hide support sheets, protect
formulas in the distribution copy; master unchanged).

Appendix D — Pre-baked Power Query seed

1.  Build a one-time Excel seed with tblConfiguration (ScanFolder,
    HistoryWorkbook) and one connection-only blank query per required
    query name; save as Seed.xlsx in Excel Desktop.

2.  Inject the finished M into the DataMashup part:

python bake_powerquery_into_seed.py --seed Seed.xlsx \\

--m ACAS_POAM_PowerQuery_CORRECTED.m --out ACAS_POAM_V22_2_PreBaked.xlsx

python bake_powerquery_into_seed.py --selftest

3.  Open the result and Data \> Refresh All. If a repair prompt appears,
    build the queries by hand from Appendix B.

Appendix E — PowerShell wrapper (local test harness)

powershell.exe -ExecutionPolicy Bypass -File
.\Run-ProcessScans_v22_2.ps1 \`

-InputDir "C:\ACAS\Run01" \`

-OutDir "C:\ACAS\Reports" \`

-HistoryBook "C:\ACAS\Reports\ACAS_POAM_Master.xlsx" \`

-RunID "RUN-001" \`

-OutputName "ACAS_POAM_Master.xlsx" \`

-Yes

\# Flags: -DryRun (validate only), -NoClosure (partial scans),

\# -ClosureScope Platform\|FileSet, -IgnoreRun \<id\> -RebuildHistory

The wrapper preflights Python/openpyxl, halts with install guidance if
missing, then invokes the engine.

Appendix F — Dropdown lists

Status (Vulnerability & Compliance): NEW-Open, Open, In Progress,
Pending Validation, Reopened, Needs Review, Closed. Compliance
Justification: Remediated, Accepted Risk, False Positive, Not
Applicable, Superseded, Technical Dependency.

Appendix G — Solution 2 reserved architecture

Asset Baseline Repository, Software Baseline Repository, and PPS
Baseline Repository are reserved for Solution 2 v00. Potential inputs:
ACAS/Nessus, AWS Config, CloudTrail, Security Hub, Inspector, SSM
Inventory, CMDB exports, VPC Flow Logs, firewall exports. These are
explicitly future modules and shall not add complexity to Solution 1
V22.2.

Appendix H — Acceptance test plan

4.  Test 1: clean first run builds the workbook and all required tabs.

5.  Test 2: second run preserves manual edits and stacks comments
    newest-on-top.

6.  Test 3: removed finding closes only within the same scope and
    persists into a third run.

7.  Test 4: Database-only run does not close Windows/RHEL findings.

8.  Test 5: PASSED compliance controls populate the Compliance Baseline
    Repository.

9.  Test 6: Medium compliance rows enter the active Compliance POAM as
    MANUAL.

10. Test 7: missing CAT routes to Status = Needs Review with an orange
    row.

11. Test 8: NEW-Open transitions to Open on the next run unless changed.

12. Test 9: closed compliance with blank Justification is flagged.

13. Test 10: bad run can be ignored and history rebuilt.

14. Test 11: all dates are real dates (TextDateCount = 0).

15. Test 12: charts titled; Overdue one series; Trend two series.

Appendix I — Core data dictionary (updated to V22.2)

| **Field**                                                         | **Type**              | **Required** | **Definition**                                             |
|-------------------------------------------------------------------|-----------------------|--------------|------------------------------------------------------------|
| **RunID / RunDate / ScanScope**                                   | Text/DateTime/Text    | Yes          | Run identity, time, and closure scope                      |
| **SourceFile / FileHash / SourceRowNumber**                       | Text/Text/Number      | Yes          | Provenance + duplicate/tamper detection                    |
| **SourceType / Platform**                                         | Text                  | Yes          | Vulnerability/Compliance/Needs Review; classified platform |
| **FindingKey / InstanceKey**                                      | Text                  | Yes          | Grouped + instance identifiers (sanitized)                 |
| **PluginID / PluginName / CVE**                                   | Text                  | Vuln         | Plugin trace; exploded CVE                                 |
| **STIGID / RuleID / CCI / CAT**                                   | Text                  | Comp         | Parsed control identity; CAT I/II/III/Unknown              |
| **Result / Severity**                                             | Text                  | Yes          | FAILED/MANUAL/PASSED/UNKNOWN; Critical..Info               |
| **FirstObserved / LastObserved / SLADays / Due Date / SLAStatus** | Date/Number/Text      | Yes          | Recurrence + SLA (true dates)                              |
| **Status / Justification**                                        | Text                  | Yes          | Single status set; Justification for closed compliance     |
| **Assigned To / Target / Actual Completion / Last Modified**      | Text/Date             | Cond.        | Owner + true dates                                         |
| **Milestones & Updates / Admin Comments & Evidence**              | Long text             | Optional     | Stacked, newest on top                                     |
| **Recurrence Count / Audit File / Audit Date / Completion Group** | Number/Text/Date/Text | Baseline     | Baseline + STIG completion                                 |
