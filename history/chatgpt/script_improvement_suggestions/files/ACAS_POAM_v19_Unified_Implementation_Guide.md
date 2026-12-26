ACAS POA&M v19 — Unified Implementation Guide

*One workbook, every pathway — Python, no-code Power Query, macros, and
Microsoft 365 — all producing the same operational workbook and all
carrying persistence (charts, trends, status, closed items, and manual
compliance notes) across re-runs.*

**Target output:
ACAS_POAM_v19_RC1_Python_Hybrid_Operational_Workbook.xlsx**

Companion code files: ACAS_POAM_PowerQuery_CORRECTED.m,
bake_powerquery_into_seed.py, ACAS_POAM_Persistence.bas.

Contents

1\. The canonical workbook (what every pathway must produce)

All pathways converge on one workbook with three layers: an executive
layer, an operational layer, and a persistence layer. The persistence
layer is what lets a brand-new batch of scans reuse prior charts,
trends, status, closed items, and manual notes — instead of overwriting
them.

1.1 Tab map

| **Layer**   | **Tabs**                                                                                | **Role**                                                          |
|-------------|-----------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| Executive   | Executive Summary (+ Source), Executive Summary Source                                  | KPIs, 8 charts, trend matrix; reads from Source tables only       |
| Operational | Vulnerability POAM, Compliance POAM, All Vulnerabilities, All Compliance, platform tabs | One row per FindingKey; grouped host/IP; SLA + colour             |
| Persistence | Finding History, Import History, Trend History, Manual Input Tables                     | Accumulates across runs; the source of charts/trends/closed/notes |
| Control     | Ingest Manifest, Needs Review, Validation, Visual Validation, Color Legend, ReadMe      | Reconciliation, quarantine, data-quality, palette reference       |

1.2 The four persistence stores

- Finding History (28 cols, keyed by RunID + InstanceKey + FindingKey):
  one row per host/IP observation per run. Instance-level evidence;
  closed/reopen detection and trend math derive from it.

- Import History and Trend History (per-run snapshot rows): one row per
  run with counts, OVERDUE, and an Overall Trend label (Baseline /
  Improving / Worsening / Flat). These rows are what the trend charts
  plot — in the sample they already hold two runs (RUN-V19-BASE →
  RUN-V19-RC1).

- Manual Input Tables (tblVulPOAMManual / tblCompPOAMManual, keyed by
  FindingKey): the carry-forward store for analyst-owned fields —
  Assigned To, Status, Milestones and Updates, Target/Actual Completion,
  Admin Comments/Evidence. This is the only place analysts edit.

- (Derived) Closed or Not Observed: FindingKeys present in a prior run
  but absent in the current run.

1.3 The universal contract (identical in every pathway)

**FindingKey —** VUL\|\<Platform\>\|\<PluginID\>\|\<CVE-or-PluginName\>
and COMP\|\<Platform\>\|\<STIG-ID\>\|\<Rule-ID\>\|\<CAT\>. Include
Platform; never key compliance on the whole Cross References blob. If
the key differs between pathways, history and notes will not reconcile.

**SLA —** Vuln Critical/High 21, Medium 45, Low/Info 180; Compliance CAT
I 30, CAT II 90, CAT III 180; Unknown CAT → no due date. DueDate =
earliest FirstObserved across the grouped FindingKey + SLA days. Bands:
\<0 OVERDUE, ≤5 Due Soon, ≤15 Near Due, ≥16 On Track.

**Colour (Option A) —** Critical 800000, High FF0000, Medium FFC000, Low
00B050, Info 808080; CAT I/II/III red/amber/green; OVERDUE/Due Soon/Near
Due/On Track red/maroon/amber/green; Status Open red, In Progress
5B9BD5, Pending amber, Technical Dependency 4472C4, Accepted Risk
7030A0, Closed gray, Reopened C00000, Needs Review ED7D31. Apply as
solid cell fills.

2\. The persistence model (how a re-run keeps history)

**The golden rule:** generated tabs are disposable views; analyst input
lives only in the persistence stores. A re-run rebuilds the views and
re-joins the stores, so nothing analyst-entered is lost.

| **Feature**                               | **Where it persists**                 | **How a re-run reuses it**                                                     |
|-------------------------------------------|---------------------------------------|--------------------------------------------------------------------------------|
| Charts / KPIs (current)                   | Executive Summary Source              | Source recomputed from current grouped findings; charts point at Source ranges |
| Trends across runs                        | Trend History / Import History        | Append one snapshot row per run; charts plot the running series                |
| Closed / Not Observed                     | Finding History                       | Diff current FindingKeys against the prior run’s keys                          |
| Status / Assigned / Milestones / Comments | Manual Input Tables (by FindingKey)   | Join by FindingKey when rebuilding the POA&M tabs; analyst edits win           |
| Manual compliance checks (MANUAL)         | Finding History + Manual Input Tables | MANUAL rows kept as POA&M-eligible; their notes carry forward like any finding |

3\. Pathway A — Python (primary writer)

The Python engine is the natural home for persistence: it reads the
prior workbook, accumulates Finding History, appends a trend snapshot,
carries manual fields forward by FindingKey, detects closed items,
recomputes DueDate/SLA, and rewrites every tab. The persistence-critical
logic is below; the extraction/classification (CAT via the 'CAT \#'
token, CCI/STIG-ID/Rule-ID/Vuln-ID, Result, platform) is identical to
the corrected M in section 4.

3.1 Persistence-critical code (drop-in)

from datetime import timedelta

\# ---- Universal keys (MUST be byte-identical in Python and Power
Query) ----

VULN_SLA = {'Critical':21,'High':21,'Medium':45,'Low':180,'Info':180}

COMP_SLA = {'CAT I':30,'CAT II':90,'CAT III':180}

def finding_key(r):

p = r\['Platform'\]

if r\['SourceType'\] == 'Vulnerability':

return f"VUL\|{p}\|{r\['PluginID'\]}\|{r\['CVE'\] or r\['PluginName'\]}"

return f"COMP\|{p}\|{r\['STIGID'\]}\|{r\['RuleID'\]}\|{r\['CAT'\]}"

def instance_key(r):

p = r\['Platform'\]

if r\['SourceType'\] == 'Vulnerability':

return
f"{p}\|{r\['Host'\]}\|{r\['IP'\]}\|{r\['PluginID'\]}\|{r\['CVE'\]}"

return
f"{p}\|{r\['Host'\]}\|{r\['IP'\]}\|{r\['STIGID'\]}\|{r\['RuleID'\]}\|{r\['CAT'\]}"

def sla_days(severity, cat):

return COMP_SLA.get(cat) if cat else VULN_SLA.get(severity)

def due_date(earliest_first_observed, severity, cat):

d = sla_days(severity, cat)

if d is None or earliest_first_observed is None: return None

return earliest_first_observed + timedelta(days=d) \# store as a real
date

def sla_status(due, as_of):

if not due: return 'No Due Date'

r = (due - as_of).days

return ('OVERDUE' if r \< 0 else 'Due Soon' if r \<= 5

else 'Near Due' if r \<= 15 else 'On Track')

\# ---- PERSISTENCE 1: carry manual fields forward by FindingKey
-------------

MANUAL_FIELDS = \['Assigned To','Status','Milestones and Updates',

'Target Completion','Actual Completion Date','Admin Comments/Evidence'\]

def load_manual(prior_workbook):

"""Read tblVulPOAMManual / tblCompPOAMManual -\> {FindingKey: {field:
value}}."""

manual = {}

if not prior_workbook or not os.path.exists(prior_workbook): return
manual

wb = load_workbook(prior_workbook, data_only=True)

ws = wb\['Manual Input Tables'\]

hr = header_row(ws, 'FindingKey')

cols = {ws.cell(hr,c).value: c for c in range(1, ws.max_column+1)}

for row in range(hr+1, ws.max_row+1):

fk = ws.cell(row, cols\['FindingKey'\]).value

if fk and not str(fk).startswith('\<'): \# skip the template placeholder

manual\[fk\] = {k: ws.cell(row, cols\[k\]).value for k in cols if k !=
'FindingKey'}

return manual

def apply_manual(poam_row, manual):

m = manual.get(poam_row\['FindingKey'\], {})

for k, v in m.items():

if v not in (None, ''): poam_row\[k\] = v \# analyst edits win, survive
re-run

poam_row.setdefault('Status', 'Open')

return poam_row

\# ---- PERSISTENCE 2: accumulate instances in Finding History by RunID
------

def append_finding_history(prior_history, current_instances, run_id):

rows = list(prior_history) \# keep ALL prior runs

for inst in current_instances:

rec = dict(inst); rec\['RunID'\] = run_id; rows.append(rec)

return rows

\# ---- PERSISTENCE 3: closed / not-observed (key seen before, absent
now) ---

def closed_findings(finding_history, current_keys, latest_prior_run):

prior_keys = {r\['FindingKey'\] for r in finding_history if r\['RunID'\]
== latest_prior_run}

return sorted(prior_keys - set(current_keys))

\# ---- PERSISTENCE 4: per-run trend snapshot + Overall Trend
----------------

def trend_snapshot(prior_trend, run_id, n_vuln, n_comp, sev, cat,
overdue):

finding_rows = n_vuln + n_comp

trend = 'Baseline'

if prior_trend:

prev = prior_trend\[-1\]

if finding_rows \< prev\['FindingRows'\] and overdue \<=
prev\['OVERDUE'\]: trend = 'Improving'

elif finding_rows \> prev\['FindingRows'\] or overdue \>
prev\['OVERDUE'\]: trend = 'Worsening'

else: trend = 'Flat'

return {'RunID':run_id,'Status':'Active','FindingRows':finding_rows,

'VulnerabilityRows':n_vuln,'CompliancePOAMRows':n_comp,

'Critical':sev.get('Critical',0),'High':sev.get('High',0),'Medium':sev.get('Medium',0),

'CAT I':cat.get('CAT I',0),'CAT II':cat.get('CAT II',0),'CAT
III':cat.get('CAT III',0),

'OVERDUE':overdue,'Overall Trend':trend}

3.2 Run sequence each cycle

1.  Read prior workbook → load Finding History, Trend History, and
    Manual Input Tables.

2.  Ingest new CSVs → classify, extract, build per-instance records with
    FindingKey/InstanceKey.

3.  append_finding_history(prior, current_instances, run_id).

4.  Group to one row per FindingKey; due_date()/sla_status();
    apply_manual() to carry analyst fields.

5.  closed_findings(...) for the Closed/Not Observed tab;
    trend_snapshot(...) appended to Trend/Import History.

6.  Rebuild Source tables, charts, platform tabs; write workbook. Store
    DueDate as a real date (number_format yyyy-mm-dd), not text.

4\. Pathway B — No-code Power Query (with persistence)

Power Query refreshes one-way from its sources and cannot write back.
Persistence is therefore achieved from sources that accumulate, joined
on FindingKey:

- History & trends without write-back — the scan-archive folder pattern:
  never delete a run’s CSVs; drop each batch into a dated subfolder
  under C:\ACAS\Archive\\ Point qry_RawScans at the archive root
  (Folder.Files recurses). History = all runs; per-run trend rows =
  group by run/date; Closed = FindingKeys in an older run absent from
  the newest.

- Manual notes & status carry-forward — a persistent Manual Input Table
  (tblVulPOAMManual / tblCompPOAMManual) that the query LEFT-JOINs by
  FindingKey. It survives every refresh because the query reads it and
  never writes it. Analysts edit only this table.

4.1 Corrected consolidated M (the no-code engine)

Create the queries below (or pre-bake them — Appendix A). They fix the
defects in the earlier inline queries: schema-safe union across mixed
files, real CAT/CCI/STIG/Rule/Vuln-ID extraction, Python-identical
FindingKeys with Platform, the FAILED/MANUAL POA&M filter, and in-query
DueDate + SLA. Add a left-join to the manual table on FindingKey before
loading to the POA&M tabs.

//
============================================================================

// ACAS POA&M - CORRECTED consolidated Power Query (M) - v17.1

// One-paste install: Data \> Get Data \> Blank Query \> Advanced Editor
is per-query;

// to load ALL at once use Home \> Advanced Editor on a query named
"Section1"

// is NOT how Excel works - instead create the 6 queries below (names
matter) OR

// use the seed-and-swap baker to embed this whole script.

//

// WHAT THIS FIXES vs the shipped .pq set:

// \* qry_RawScans took columns from the FIRST file only -\> here
Table.Combine

// unions all per-file schemas (mixed vuln/compliance folders no longer
break).

// \* qry_NormalizedFindings only added SourceType -\> here it ALSO
extracts

// CAT (via "CAT \#"), CCI, STIG-ID, Rule-ID, Vuln-ID, Result, Platform,
Host,

// IP, FirstObserved, Severity, and builds the FindingKey.

// \* FindingKey now MATCHES the Python exactly:

// VUL\|\<Platform\>\|\<Plugin\>\|\<CVE or PluginName\>

// COMP\|\<Platform\>\|\<STIG-ID\>\|\<Rule-ID\>\|\<CAT\>

// (shipped M used no platform for vuln, and the ENTIRE Cross References
blob

// for compliance -\> unstable keys that never reconcile with Python.)

// \* Compliance POA&M inclusion filter added (keep FAILED/MANUAL only),
matching

// the Python and the DoD rule. Shipped qry_AllCompliance kept PASSED
too.

// \* DueDate = earliest FirstObserved + SLA, and SLAStatus bands,
computed in M

// (shipped M computed neither).

//
============================================================================

section Section1;

// ---- helpers
-------------------------------------------------------------

shared fnSlaDays = (severity as nullable text, cat as nullable text) as
nullable number =\>

if cat \<\> null and cat \<\> "" then

(if cat = "CAT I" then 30 else if cat = "CAT II" then 90 else if cat =
"CAT III" then 180 else null)

else

(let s = Text.Proper(severity ?? "") in

if s = "Critical" or s = "High" then 21 else if s = "Medium" then 45

else if s = "Low" or s = "Info" then 180 else null);

shared fnPlatform = (fileName as nullable text) as text =\>

let n = Text.Lower(fileName ?? "") in

if Text.Contains(n,"rhel") or Text.Contains(n,"linux") then "RHEL"

else if Text.Contains(n,"win") then "Windows"

else if Text.Contains(n,"db") or Text.Contains(n,"database") or
Text.Contains(n,"sql") or Text.Contains(n,"oracle") then "Database"

else if Text.Contains(n,"container") or Text.Contains(n,"registry") then
"Container"

else if Text.Contains(n,"app") then "Application"

else if Text.Contains(n,"network") or Text.Contains(n,"cisco") then
"Network"

else "Other";

shared fnToken = (crBlob as nullable text, marker as text) as text =\>

// robust token extraction from the Cross References blob, e.g. "STIG-ID
\#WN22-00-000070,"

let cr = (crBlob ?? "") & ",",

raw = Text.BetweenDelimiters(cr, marker, ",")

in Text.Trim(raw);

shared fnDate = (v as any) as nullable date =\>

let s = Text.From(v) in

if s = "" then null else

try Date.From(s) otherwise (try Date.FromText(s) otherwise (try
DateTime.Date(DateTime.FromText(s)) otherwise null));

// ---- 1. configuration
----------------------------------------------------

shared qry_Config = let

Source =
Excel.CurrentWorkbook(){\[Name="tblConfiguration"\]}\[Content\],

Typed = Table.TransformColumnTypes(Source,{{"Setting", type
text},{"Value", type text}})

in Typed;

// ---- 2. raw scans (schema-safe union across all CSVs)
--------------------

shared qry_RawScans = let

ScanFolder = qry_Config{\[Setting="ScanFolder"\]}\[Value\],

Files = Table.SelectRows(Folder.Files(ScanFolder), each
Text.Lower(\[Extension\]) = ".csv"),

WithTables = Table.AddColumn(Files, "T", each

let promoted = Table.PromoteHeaders(

Csv.Document(\[Content\],\[Delimiter=",", Encoding=65001,
QuoteStyle=QuoteStyle.Csv\]),

\[PromoteAllScalars=true\]),

named = \[FileName = \[Name\]\]

in Table.AddColumn(promoted, "SourceFile", each named\[FileName\], type
text)),

Combined = Table.Combine(WithTables\[T\]) // unions differing columns
-\> nulls

in Combined;

// ---- 3. normalize + classify + extract + key
-----------------------------

shared qry_NormalizedFindings = let

Source = qry_RawScans,

Add = Table.AddColumn(Source, "N", each

let

cr = Text.From(Record.FieldOrDefault(\_, "Cross References", "")),

typ = Text.Lower(Text.From(Record.FieldOrDefault(\_, "Type", ""))),

cve = Text.Upper(Text.From(Record.FieldOrDefault(\_, "CVE",
Record.FieldOrDefault(\_, "CVEs","")))),

pout = Text.From(Record.FieldOrDefault(\_, "Plugin Output",
Record.FieldOrDefault(\_,"Output",""))),

sev0 = Text.From(Record.FieldOrDefault(\_, "Severity",
Record.FieldOrDefault(\_,"Risk",""))),

plugin = Text.From(Record.FieldOrDefault(\_, "Plugin",
Record.FieldOrDefault(\_,"Plugin ID",""))),

pname = Text.From(Record.FieldOrDefault(\_, "Plugin Name",
Record.FieldOrDefault(\_,"Name",""))),

host = Text.From(Record.FieldOrDefault(\_, "Host",
Record.FieldOrDefault(\_,"Host ID",Record.FieldOrDefault(\_,"NetBIOS
Name","")))),

ip = Text.From(Record.FieldOrDefault(\_, "IP Address",
Record.FieldOrDefault(\_,"IP",""))),

plat = fnPlatform(Record.FieldOrDefault(\_, "SourceFile","")),

first = fnDate(Record.FieldOrDefault(\_, "First Discovered",
Record.FieldOrDefault(\_,"First Seen",""))),

isComp = Text.Contains(cr,"CAT \#") or Text.Contains(cr,"STIG-ID") or
Text.Contains(cr,"Rule-ID") or Text.Contains(cr,"Vuln-ID") or typ =
"compliance",

isVuln = (not isComp) and (Text.Contains(cve,"CVE-") or typ = "active"
or typ = "passive" or typ = "agent"),

srcType = if isComp then "Compliance" else if isVuln then
"Vulnerability" else "Needs Review",

catTok = fnToken(cr,"CAT \#"),

cat = if catTok \<\> "" then "CAT " & catTok else "",

stig = fnToken(cr,"STIG-ID \#"),

rule = fnToken(cr,"Rule-ID \#"),

vid = fnToken(cr,"Vuln-ID \#"),

cci = fnToken(cr,"CCI \#"),

result = if Text.Contains(Text.Upper(pout),"RESULT: FAILED") then
"FAILED"

else if Text.Contains(Text.Upper(pout),"RESULT: WARNING") then "MANUAL"

else if Text.Contains(Text.Upper(pout),"RESULT: PASSED") then "PASSED"

else if Text.Lower(sev0)="high" then "FAILED"

else if Text.Lower(sev0)="medium" then "MANUAL"

else if Text.Lower(sev0)="low" then "PASSED" else "UNKNOWN",

fk = if srcType="Compliance" then "COMP\|" & plat & "\|" & stig & "\|" &
rule & "\|" & cat

else if srcType="Vulnerability" then "VUL\|" & plat & "\|" & plugin &
"\|" & (if cve\<\>"" then cve else pname)

else ""

in \[SourceType=srcType, Platform=plat, Plugin=plugin, PluginName=pname,
CVE=cve,

Severity=(if sev0="" then "Info" else sev0), CAT=cat, STIGID=stig,
RuleID=rule, VulnID=vid, CCI=cci,

Result=result, Host=host, IP=ip, FirstObserved=first, FindingKey=fk\]),

Expanded = Table.ExpandRecordColumn(Add, "N",

{"SourceType","Platform","Plugin","PluginName","CVE","Severity","CAT","STIGID","RuleID","VulnID","CCI","Result","Host","IP","FirstObserved","FindingKey"})

in Expanded;

// ---- 4. grouped vulnerabilities (one row per FindingKey)
-----------------

shared qry_AllVulnerabilities = let

Source = Table.SelectRows(qry_NormalizedFindings, each
\[SourceType\]="Vulnerability"),

Grouped = Table.Group(Source, {"FindingKey"}, {

{"Platform", each List.First(\[Platform\]), type text},

{"Plugin ID", each List.First(\[Plugin\]), type text},

{"CVE", each List.First(\[CVE\]), type text},

{"Synopsis", each List.First(\[PluginName\]), type text},

{"Severity", each List.First(\[Severity\]), type text},

{"Distinct Host Count", each
List.Count(List.Distinct(List.RemoveItems(\[Host\],{""}))), Int64.Type},

{"Distinct IP Count", each
List.Count(List.Distinct(List.RemoveItems(\[IP\],{""}))), Int64.Type},

{"Hosts", each
Text.Combine(List.Distinct(List.RemoveItems(\[Host\],{""})), ", "), type
text},

{"IPs", each Text.Combine(List.Distinct(List.RemoveItems(\[IP\],{""})),
", "), type text},

{"EarliestFirstObserved", each
List.Min(List.RemoveNulls(\[FirstObserved\])), type date}

}),

WithDue = Table.AddColumn(Grouped, "DueDate", each

let d = fnSlaDays(\[Severity\], null) in if d=null or
\[EarliestFirstObserved\]=null then null else
Date.AddDays(\[EarliestFirstObserved\], d), type date),

WithSla = Table.AddColumn(WithDue, "SLAStatus", each

if \[DueDate\]=null then "No Due Date"

else let r = Duration.Days(\[DueDate\] - Date.From(DateTime.LocalNow()))
in

if r\<0 then "OVERDUE" else if r\<=5 then "Due Soon" else if r\<=15 then
"Near Due" else "On Track", type text)

in WithSla;

// ---- 5. grouped compliance (POA&M inclusion: FAILED/MANUAL only)
---------

shared qry_AllCompliance = let

Source = Table.SelectRows(qry_NormalizedFindings, each
\[SourceType\]="Compliance" and (\[Result\]="FAILED" or
\[Result\]="MANUAL")),

Grouped = Table.Group(Source, {"FindingKey"}, {

{"Platform", each List.First(\[Platform\]), type text},

{"Plugin ID", each List.First(\[Plugin\]), type text},

{"STIGID", each List.First(\[STIGID\]), type text},

{"RuleID", each List.First(\[RuleID\]), type text},

{"CCI", each List.First(\[CCI\]), type text},

{"CAT", each List.First(\[CAT\]), type text},

{"Synopsis", each List.First(\[PluginName\]), type text},

{"Severity", each List.First(\[Severity\]), type text},

{"Distinct Host Count", each
List.Count(List.Distinct(List.RemoveItems(\[Host\],{""}))), Int64.Type},

{"Distinct IP Count", each
List.Count(List.Distinct(List.RemoveItems(\[IP\],{""}))), Int64.Type},

{"Hosts", each
Text.Combine(List.Distinct(List.RemoveItems(\[Host\],{""})), ", "), type
text},

{"IPs", each Text.Combine(List.Distinct(List.RemoveItems(\[IP\],{""})),
", "), type text},

{"EarliestFirstObserved", each
List.Min(List.RemoveNulls(\[FirstObserved\])), type date}

}),

WithDue = Table.AddColumn(Grouped, "DueDate", each

let d = fnSlaDays(null, \[CAT\]) in if d=null or
\[EarliestFirstObserved\]=null then null else
Date.AddDays(\[EarliestFirstObserved\], d), type date),

WithSla = Table.AddColumn(WithDue, "SLAStatus", each

if \[DueDate\]=null then "No Due Date"

else let r = Duration.Days(\[DueDate\] - Date.From(DateTime.LocalNow()))
in

if r\<0 then "OVERDUE" else if r\<=5 then "Due Soon" else if r\<=15 then
"Near Due" else "On Track", type text)

in WithSla;

// ---- 6. executive summary metrics
----------------------------------------

shared qry_ExecutiveSummary = let

V = qry_AllVulnerabilities, C = qry_AllCompliance,

Overdue = Table.RowCount(Table.SelectRows(V, each
\[SLAStatus\]="OVERDUE")) + Table.RowCount(Table.SelectRows(C, each
\[SLAStatus\]="OVERDUE")),

Output = \#table({"Metric","Value"},{

{"Vulnerability POAM Rows", Table.RowCount(V)},

{"Compliance POAM Rows", Table.RowCount(C)},

{"Total POAM Work Items", Table.RowCount(V)+Table.RowCount(C)},

{"OVERDUE Work Items", Overdue}

})

in Output;

4.2 The carry-forward join (add to qry_AllVulnerabilities /
qry_AllCompliance)

// After grouping to one row per FindingKey, merge the persistent manual
table:

Merged = Table.NestedJoin(WithSla, {"FindingKey"},

Excel.CurrentWorkbook(){\[Name="tblVulPOAMManual"\]}\[Content\],
{"FindingKey"},

"M", JoinKind.LeftOuter),

Expanded = Table.ExpandTableColumn(Merged, "M",

{"AssignedTo","Status","Milestones and Updates","Target Completion",

"Actual Completion Date","Admin Comments/Evidence"}),

// Default Status to "Open" when no manual row exists yet:

Defaulted = Table.ReplaceValue(Expanded, null, "Open",

Replacer.ReplaceValue, {"Status"})

Load each query to its worksheet table (Existing worksheet, NOT the Data
Model). On the next batch, Refresh All re-reads the archive and re-joins
the manual table; trends extend, closed items appear, and every analyst
note is retained.

Appendix A — Pre-baked Power Query template (zero-paste)

To skip the manual Advanced-Editor paste, embed the queries with the
seed-and-swap method. The M lives in Excel’s binary DataMashup part,
whose load metadata and connection wiring are Excel-authored; building
it from scratch with no Excel risks a repair prompt, so the reliable
route is to create the container once in Excel, then inject the finished
M.

7.  In Excel build a seed: a tblConfiguration table plus one
    connection-only Blank Query per query name (qry_Config,
    qry_RawScans, qry_NormalizedFindings, qry_AllVulnerabilities,
    qry_AllCompliance, qry_ExecutiveSummary). Save as Seed.xlsx.

8.  Run the injector:

python bake_powerquery_into_seed.py --seed Seed.xlsx \\

--m ACAS_POAM_PowerQuery_CORRECTED.m --out ACAS_POAM_PreBaked.xlsx

9.  Open the result, Data \> Refresh All. The injector’s --selftest
    proves the byte-surgery round-trips; verify once in Excel, and if it
    ever offers to repair, fall back to building the queries by hand
    from section 4.

Appendix B — VBA macros (Excel-only parity with Python)

Power Query cannot write back; VBA can. These macros give a
macro-enabled (.xlsm) workbook the write-back that Python provides:
append a per-run snapshot to Trend History, commit New Milestone/Comment
entries and upsert the Manual Input Tables by FindingKey, re-apply the
Option A colour rules, and refresh+stamp. Import
ACAS_POAM_Persistence.bas (Alt+F11 \> File \> Import File) or paste the
code below. Macro-enabled environments only; keep a macro-free copy for
locked domains and sign the project per local policy.

B.1 Module source

Attribute VB_Name = "ACAS_POAM_Persistence"

Option Explicit

'
============================================================================

' ACAS POA&M - Persistence & operations macros (macro-enabled
environments only)

' Gives a no-Python (Excel/Power Query) workbook the SAME persistence
the Python

' path has: trend snapshots across runs, manual-note carry-forward by
FindingKey,

' Option A colour rules, and one-click refresh. Import as a module
(Alt+F11 \>

' File \> Import File) into the .xlsm, or paste into a new module.

'

' Assumes the v19 tab/table layout:

' "Trend History" tblTrendHistory (RunID..Overall Trend)

' "Manual Input Tables" tblVulPOAMManual / tblCompPOAMManual

' (FindingKey\|AssignedTo\|Status\|Milestones and Updates\|

' TargetCompletion\|LastModified\|ActualCompletionDate\|

' Admin Comments/Evidence)

' "Vulnerability POAM" / "Compliance POAM" with the 21/22-col schema.

'
============================================================================

' ---- (1) Refresh all queries, recalc, stamp a Last Refreshed time
-----------

Public Sub Btn_RefreshAndStamp()

Application.ScreenUpdating = False

On Error Resume Next

ThisWorkbook.RefreshAll

Application.CalculateUntilAsyncQueriesDone

Application.CalculateFull

ThisWorkbook.Worksheets("Executive Summary").Range("A2").Value = \_

"Last Refreshed: " & Format(Now, "yyyy-mm-dd hh:mm")

On Error GoTo 0

Application.ScreenUpdating = True

MsgBox "Refresh complete.", vbInformation

End Sub

' ---- (2) Append a per-run snapshot to Trend History (drives trend
charts) ----

' Run AFTER a refresh that has loaded the new batch. Pass a RunID (e.g.
RUN-2026-07).

Public Sub Btn_AppendTrendSnapshot()

Dim runId As String

runId = InputBox("RunID for this snapshot (e.g. RUN-2026-07):", "Append
Trend Snapshot", \_

"RUN-" & Format(Now, "yyyy-mm"))

If Len(runId) = 0 Then Exit Sub

Dim vLo As ListObject, cLo As ListObject, tLo As ListObject

Set vLo = LoOn("Vulnerability POAM")

Set cLo = LoOn("Compliance POAM")

Set tLo = LoOn("Trend History")

If tLo Is Nothing Then MsgBox "Trend History table not found.",
vbExclamation: Exit Sub

Dim vRows As Long, cRows As Long

vRows = RowCount(vLo): cRows = RowCount(cLo)

Dim crit As Long, hi As Long, med As Long

crit = CountVal(vLo, "Severity", "Critical")

hi = CountVal(vLo, "Severity", "High")

med = CountVal(vLo, "Severity", "Medium")

Dim c1 As Long, c2 As Long, c3 As Long

c1 = CountVal(cLo, "CAT", "CAT I")

c2 = CountVal(cLo, "CAT", "CAT II")

c3 = CountVal(cLo, "CAT", "CAT III")

Dim overdue As Long

overdue = CountVal(vLo, "SLAStatus", "OVERDUE") + CountVal(cLo,
"SLAStatus", "OVERDUE")

Dim findingRows As Long: findingRows = vRows + cRows

' Overall Trend vs the previous snapshot row

Dim trendTxt As String: trendTxt = "Baseline"

If tLo.ListRows.Count \>= 1 Then

Dim prevFind As Long, prevOver As Long

prevFind = CLngSafe(LastVal(tLo, "FindingRows"))

prevOver = CLngSafe(LastVal(tLo, "OVERDUE"))

If findingRows \< prevFind And overdue \<= prevOver Then

trendTxt = "Improving"

ElseIf findingRows \> prevFind Or overdue \> prevOver Then

trendTxt = "Worsening"

Else

trendTxt = "Flat"

End If

End If

With tLo.ListRows.Add

SetCol tLo, .Index, "RunID", runId

SetCol tLo, .Index, "Status", "Active"

SetCol tLo, .Index, "FindingRows", findingRows

SetCol tLo, .Index, "VulnerabilityRows", vRows

SetCol tLo, .Index, "CompliancePOAMRows", cRows

SetCol tLo, .Index, "Critical", crit

SetCol tLo, .Index, "High", hi

SetCol tLo, .Index, "Medium", med

SetCol tLo, .Index, "CAT I", c1

SetCol tLo, .Index, "CAT II", c2

SetCol tLo, .Index, "CAT III", c3

SetCol tLo, .Index, "OVERDUE", overdue

SetCol tLo, .Index, "Overall Trend", trendTxt

End With

MsgBox "Snapshot appended to Trend History (" & runId & ", " & trendTxt
& ").", vbInformation

End Sub

' ---- (3) Commit manual entries to history + upsert the carry-forward
store ----

Public Sub Btn_CommitManualNotes()

CommitOneSheet "Vulnerability POAM", "tblVulPOAMManual"

CommitOneSheet "Compliance POAM", "tblCompPOAMManual"

MsgBox "Manual notes committed and carried into Manual Input Tables.",
vbInformation

End Sub

Private Sub CommitOneSheet(poamSheet As String, manualTable As String)

Dim lo As ListObject, mlo As ListObject, r As ListRow

Set lo = LoOn(poamSheet)

Set mlo = LoByName(manualTable)

If lo Is Nothing Or mlo Is Nothing Then Exit Sub

Dim who As String: who = Environ\$("USERNAME")

Dim fk As String, stat As String, asg As String, mile As String, adm As
String

For Each r In lo.ListRows

fk = CStr(GetCol(lo, r.Index, "FindingKey"))

If Len(fk) \> 0 Then

stat = CStr(GetCol(lo, r.Index, "Status"))

asg = CStr(GetCol(lo, r.Index, "Assigned To"))

mile = CStr(GetCol(lo, r.Index, "Milestones and Updates"))

adm = CStr(GetCol(lo, r.Index, "Admin Comments/Evidence"))

' fold any "New ..." entries into the running text with a date stamp

Dim newM As String, newA As String

newM = Trim(CStr(GetCol(lo, r.Index, "New Milestone/Update")))

newA = Trim(CStr(GetCol(lo, r.Index, "New Admin Comment/Evidence")))

If Len(newM) \> 0 Then mile = AppendStamped(mile, newM, who)

If Len(newA) \> 0 Then adm = AppendStamped(adm, newA, who)

UpsertManual mlo, fk, asg, stat, mile, adm

If Len(newM) \> 0 Then SetCol lo, r.Index, "New Milestone/Update", ""

If Len(newA) \> 0 Then SetCol lo, r.Index, "New Admin Comment/Evidence",
""

End If

Next r

End Sub

Private Sub UpsertManual(mlo As ListObject, fk As String, asg As String,
\_

stat As String, mile As String, adm As String)

Dim r As ListRow, found As ListRow

For Each r In mlo.ListRows

If CStr(GetCol(mlo, r.Index, "FindingKey")) = fk Then Set found = r:
Exit For

Next r

If found Is Nothing Then Set found = mlo.ListRows.Add

SetCol mlo, found.Index, "FindingKey", fk

SetCol mlo, found.Index, "AssignedTo", asg

SetCol mlo, found.Index, "Status", stat

SetCol mlo, found.Index, "Milestones and Updates", mile

SetCol mlo, found.Index, "LastModified", Format(Now, "yyyy-mm-dd hh:mm")

SetCol mlo, found.Index, "Admin Comments/Evidence", adm

End Sub

Private Function AppendStamped(existing As String, addition As String,
who As String) As String

Dim stamp As String: stamp = "\[" & Format(Now, "yyyy-mm-dd") & " " &
who & "\] "

If Len(Trim(existing)) = 0 Then

AppendStamped = stamp & addition

Else

AppendStamped = existing & Chr(10) & stamp & addition

End If

End Function

' ---- (4) Re-apply Option A colour rules to the POA&M sheets
------------------

Public Sub Btn_ApplyFormatting()

ApplyRules "Vulnerability POAM"

ApplyRules "Compliance POAM"

MsgBox "Option A conditional formatting re-applied.", vbInformation

End Sub

Private Sub ApplyRules(sheetName As String)

Dim lo As ListObject: Set lo = LoOn(sheetName)

If lo Is Nothing Then Exit Sub

ColorCol lo, "SLAStatus", Array(Array("OVERDUE", RGB(255, 0, 0),
vbWhite), \_

Array("Due Soon", RGB(128, 0, 0), vbWhite), Array("Near Due", RGB(255,
192, 0), vbBlack), \_

Array("On Track", RGB(0, 176, 80), vbWhite), Array("No Due Date",
RGB(128, 128, 128), vbWhite))

ColorCol lo, "Severity", Array(Array("Critical", RGB(128, 0, 0),
vbWhite), \_

Array("High", RGB(255, 0, 0), vbWhite), Array("Medium", RGB(255, 192,
0), vbBlack), \_

Array("Low", RGB(0, 176, 80), vbWhite), Array("Info", RGB(128, 128,
128), vbWhite))

ColorCol lo, "CAT", Array(Array("CAT I", RGB(255, 0, 0), vbWhite), \_

Array("CAT II", RGB(255, 192, 0), vbBlack), Array("CAT III", RGB(0, 176,
80), vbWhite))

ColorCol lo, "Status", Array(Array("Open", RGB(255, 0, 0), vbWhite), \_

Array("In Progress", RGB(91, 155, 213), vbWhite), Array("Pending
Validation", RGB(255, 192, 0), vbBlack), \_

Array("Technical Dependency", RGB(68, 114, 196), vbWhite),
Array("Accepted Risk", RGB(112, 48, 160), vbWhite), \_

Array("Closed", RGB(128, 128, 128), vbWhite), Array("Reopened", RGB(192,
0, 0), vbWhite), \_

Array("Needs Review", RGB(237, 125, 49), vbWhite))

End Sub

' ============================ helpers
========================================

Private Function LoOn(sheetName As String) As ListObject

On Error Resume Next

Set LoOn = ThisWorkbook.Worksheets(sheetName).ListObjects(1)

On Error GoTo 0

End Function

Private Function LoByName(tblName As String) As ListObject

Dim ws As Worksheet, lo As ListObject

For Each ws In ThisWorkbook.Worksheets

For Each lo In ws.ListObjects

If lo.Name = tblName Then Set LoByName = lo: Exit Function

Next lo

Next ws

End Function

Private Function ColIdx(lo As ListObject, colName As String) As Long

On Error Resume Next

ColIdx = lo.ListColumns(colName).Index

On Error GoTo 0

End Function

Private Function GetCol(lo As ListObject, rowIdx As Long, colName As
String) As Variant

Dim i As Long: i = ColIdx(lo, colName)

If i \> 0 Then GetCol = lo.ListRows(rowIdx).Range.Cells(1, i).Value Else
GetCol = ""

End Function

Private Sub SetCol(lo As ListObject, rowIdx As Long, colName As String,
v As Variant)

Dim i As Long: i = ColIdx(lo, colName)

If i \> 0 Then lo.ListRows(rowIdx).Range.Cells(1, i).Value = v

End Sub

Private Function RowCount(lo As ListObject) As Long

If lo Is Nothing Then Exit Function

If Not lo.DataBodyRange Is Nothing Then RowCount = lo.ListRows.Count

End Function

Private Function CountVal(lo As ListObject, colName As String, val As
String) As Long

Dim i As Long, r As ListRow: i = ColIdx(lo, colName)

If lo Is Nothing Or i = 0 Then Exit Function

For Each r In lo.ListRows

If CStr(r.Range.Cells(1, i).Value) = val Then CountVal = CountVal + 1

Next r

End Function

Private Function LastVal(lo As ListObject, colName As String) As Variant

Dim i As Long: i = ColIdx(lo, colName)

If i \> 0 And lo.ListRows.Count \>= 1 Then LastVal =
lo.ListRows(lo.ListRows.Count).Range.Cells(1, i).Value

End Function

Private Function CLngSafe(v As Variant) As Long

If IsNumeric(v) Then CLngSafe = CLng(v)

End Function

Private Sub ColorCol(lo As ListObject, colName As String, rules As
Variant)

Dim i As Long, rng As Range, k As Long, fc As FormatCondition

i = ColIdx(lo, colName)

If i = 0 Then Exit Sub

Set rng = lo.ListColumns(i).DataBodyRange

If rng Is Nothing Then Exit Sub

rng.FormatConditions.Delete

For k = LBound(rules) To UBound(rules)

Set fc = rng.FormatConditions.Add(Type:=xlCellValue, Operator:=xlEqual,
\_

Formula1:="=""" & rules(k)(0) & """")

fc.Interior.Color = rules(k)(1)

fc.Font.Color = rules(k)(2)

Next k

End Sub

Appendix C — Microsoft 365 alternative (cloud persistence)

For multi-user, cloud-native persistence the accumulating store moves
from a local workbook to a SharePoint List or Dataverse table; the same
FindingKey contract and SLA logic apply.

- Persistent store: a SharePoint List “POAM_Items” keyed by FindingKey,
  with columns for the manual fields (Assigned To, Status, Milestones,
  Comments, Target/Actual Completion). List items persist across runs by
  design — this is the cloud equivalent of Manual Input Tables.

- History/trends: a second list “POAM_TrendHistory”; a scheduled Power
  Automate “Recurrence” flow computes the per-run counts and adds one
  item per run (the cloud equivalent of appending to Trend History).

- Ingestion: scans land in a SharePoint document library
  (ACAS-Scan-Drop) via scheduled SFTP export; a flow triggers “When a
  file is created”, parses rows, and upserts POAM_Items by FindingKey
  (carry-forward = update existing item, keep its manual columns).

- Closed detection: a flow step flags items whose FindingKey was not
  seen in the latest batch (Status → “Closed - Not Observed”).

- Reporting: Excel (Data \> From SharePoint List) or Power BI reads the
  lists; the workbook’s charts/trends read the same persisted data. No
  local drive dependency.

Appendix D — Persistence feature-parity matrix

| **Feature**                      | **Python**          | **Power Query (no code)** | **Power Query + VBA** | **M365 (List/Automate)** |
|----------------------------------|---------------------|---------------------------|-----------------------|--------------------------|
| Grouped POA&M (1 row/FindingKey) | Full                | Full                      | Full                  | Full                     |
| Current charts / KPIs            | Full                | Full (Source tables)      | Full                  | Full (Excel/Power BI)    |
| Trend history across runs        | Full (appends)      | Derived (scan-archive)    | Full (VBA appends)    | Full (flow appends)      |
| Closed / Not Observed            | Full                | Derived (archive diff)    | Full                  | Full (flow)              |
| Status/notes carry-forward       | Full (merge by key) | Full (left-join by key)   | Full (+ upsert)       | Full (list persists)     |
| Manual compliance retained       | Full                | Full                      | Full                  | Full                     |
| Instance-level Finding History   | Full (accumulates)  | Partial (raw CSVs)        | Full                  | Full (list)              |
| Write-back w/o re-reading source | Full                | None (read-only)          | Full                  | Full                     |

Bottom line: pure no-code Power Query reaches full parity on the
operational views and on note carry-forward, and reaches history/trends
via the scan-archive folder. Add the VBA module (or M365) when you need
true write-back — per-run snapshots and instance accumulation without
retaining every CSV.
